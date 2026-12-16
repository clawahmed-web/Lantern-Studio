"""Check that the blank APK template cannot pick up another author's project."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from android_template import FILES, PLAYER, TEMPLATE, stage_player, export_template
from check_cutout import editor
from check_templates import download


def isolation():
    with TemporaryDirectory(prefix='تجربة فانوس ') as folder:
        root = Path(folder).resolve()
        source = root/'template'
        shutil.copytree(TEMPLATE, source)
        trap = source/'app/src/main/assets/SECRET.json'
        trap.write_bytes(b'OTHER_PROJECT')
        (source/'local.properties').write_text('OTHER_PROJECT')
        with stage_player(source) as a, stage_player(source) as b:
            assert a != b
            for staged in (a,b):
                files = [p for p in staged.rglob('*') if p.is_file()]
                assert sorted(x.relative_to(staged).as_posix() for x in files)==sorted(FILES)
                assert all(b'OTHER_PROJECT' not in x.read_bytes() for x in files)
            (a/PLAYER).write_bytes(b'First only')
            assert (b/PLAYER).read_bytes()==(TEMPLATE/PLAYER).read_bytes()
        assert not a.exists() and not b.exists()
        page = source/PLAYER
        page.rename(root/'other.html')
        try:
            with stage_player(source):
                raise AssertionError('accepted incomplete template')
        except FileNotFoundError:
            pass
        try:
            page.symlink_to(root/'other.html')
        except OSError:
            print('PENDING OS permission for symlink test')
        else:
            try:
                with stage_player(source):
                    raise AssertionError('accepted external file')
            except ValueError:
                pass
        one, two = export_template(root), export_template(root)
        assert one!=two and one.is_file() and two.is_file()
        with ZipFile(one) as z:
            assert z.namelist()==['LanternPlayer/'+rel for rel in FILES]
            for name in FILES:
                assert z.read('LanternPlayer/'+name)==(TEMPLATE/name).read_bytes()
            manifest=ET.fromstring(z.read('LanternPlayer/app/src/main/AndroidManifest.xml'))
            assert not manifest.findall('uses-permission')
            raw=z.read('LanternPlayer/'+PLAYER)
            assert b'id="payload"' not in raw and b'LastChime' not in raw
            return raw


def check():
    raw = isolation()
    with editor() as (p,_):
        p.evaluate('openTab(4)')
        p.click('#buildTools summary')
        assert 'android_template.py' in p.inner_text('#buildTools')
        html=download(p,p,'exportStory()').decode()
        for source in [html,Path('Story.html').read_text()]:
            assert 'android_template.py' not in source
            p.goto('about:blank')
            p.set_content(source)
            assert p.evaluate('playing&&!!fixed')
            p.locator('#actions button').first.click()
            assert p.evaluate('idx===1 && total===2')
        p.goto('about:blank')
        p.set_content(raw.decode())
        for width,height in [(360,720),(720,360)]:
            p.set_viewport_size({'width':width,'height':height})
            assert 'استقبال القصة' in p.inner_text('h1')
            assert not p.locator('script,iframe').count()
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('PASS isolated player staging, template ZIP, no other project, mobile, editor and offline choices')


if __name__=='__main__':
    check()
