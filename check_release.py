"""Check the unzipped baseline, including an actual offline editor export."""
from pathlib import Path
import json,sys,tempfile,zipfile
from release import VERSION, INPUTS, TESTS, ROOT, snapshot, digest
from check_offline import reference
from playwright.sync_api import sync_playwright

def verify(package,folder):
    with zipfile.ZipFile(package) as archive:
        names=archive.namelist()
        if sorted(names)!=sorted((*INPUTS,'manifest.json')) or archive.testzip():
            raise ValueError('Unexpected or incomplete file list')
        manifest=json.loads(archive.read('manifest.json'))
        if manifest['version']!=VERSION or manifest['passed']!=list(TESTS):
            raise ValueError('Incomplete test manifest')
        if manifest['sha256']!=snapshot(ROOT):
            raise ValueError('Archive does not match source')
        for name in INPUTS:
            if digest(archive.read(name))!=manifest['sha256'][name]:
                raise ValueError('Incorrect digest for '+name)
        archive.extractall(folder)
    assert snapshot(folder)==manifest['sha256']
    for page in ('Studio.html','Story.html'):
        assert (folder/'stage/THREE-LICENSE.txt').read_text().strip() in (folder/page).read_text()
    assert (folder/'Tutorial.pdf').read_bytes().startswith(b'%PDF-')
    assert (folder/'Lantern.exe').read_bytes()[:2]==b'MZ'

def test_offline(folder):
    failures=[]
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        p=b.new_page()
        p.context.set_offline(True)
        p.on('pageerror',lambda error:failures.append(str(error)))
        p.on('request',lambda req:failures.append(req.url[:80]) if req.url.startswith(('https:', 'http:')) else None)
        p.set_default_timeout(12000)
        # Managed Chromium restricts file URLs. Load the extracted bytes in
        # an offline, blank tab without requesting any remote document.
        p.set_content((folder/'Studio.html').read_text())
        assert p.is_visible('#tutorialStart')
        reference(p)
        with p.expect_download() as d:
            p.evaluate('exportStory()')
        d.value.save_as(folder/'test.html')
        for page in ('Story.html','test.html'):
            p.goto('about:blank')
            p.set_content((folder/page).read_text())
            assert p.evaluate('!!fixed && playing && !navigator.onLine')
            reference(p)
        assert not failures,failures
        b.close()

def main(package):
    if not __debug__:
        raise RuntimeError('Re-enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        verify(package,folder)
        test_offline(folder)
        for missing in (*TESTS,'stage/THREE-LICENSE.txt'):
            file=folder/missing
            copy=file.with_suffix('.missing')
            file.rename(copy)
            try:
                snapshot(folder)
            except ValueError:
                pass
            else:
                raise AssertionError('Missing input accepted '+missing)
            copy.rename(file)
    print('PASS archive file list, hashes, missing inputs, offline extracted editor, export and packaged Story.html')

if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/f'Lantern-{VERSION}.zip')
