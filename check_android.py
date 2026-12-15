"""Exercise the actual APK assets offline alongside the editor and a new export."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile
from build_story import payload
from check_cutout import editor
from check_joints import player

HOME = 'https://lantern.invalid/'

def packaged(file):
    with ZipFile(file) as z:
        assert {'classes.dex', 'AndroidManifest.xml', 'resources.arsc'} <= set(z.namelist())
        assets = {n[7:]: z.read(n) for n in z.namelist() if n.startswith('assets/') and not n.endswith('/')}
    assert assets['Story.html'] == Path('Story.html').read_bytes()
    assert 'Studio.html' not in assets
    for path in Path('android/app/src/main/assets').iterdir():
        assert assets[path.name] == path.read_bytes()
    return assets

def run(apk):
    assets = packaged(apk)
    reference = json.loads(payload(assets['Story.html'].decode()))
    with editor() as (p, _):
        p.evaluate('openTab(4)')
        p.click('#phoneHelp summary')
        guide = p.evaluate('phoneGuide')
        assert guide[-1][1] in p.inner_text('#phoneHelp')
        assert p.evaluate('project.name') == reference['name']
        with p.expect_download() as d:
            p.evaluate("project.name='مسرح الاختبار';saveFile()")
        saved = Path(d.value.path()).read_bytes()
        html = player(p)
        assert 'phoneHelp' not in html
        p.locator('#actions button').first.click()
        assert p.evaluate('idx===1 && total===2')
        p.set_viewport_size({'width':360, 'height':720})
        def serve(route):
            url = route.request.url
            assert url.startswith(HOME), url
            path = url[len(HOME):]
            mime = {'html':'text/html', 'css':'text/css', 'js':'application/javascript'}[path.split('.')[-1]]
            route.fulfill(body=assets[path], content_type=mime+'; charset=utf-8')
        p.route('**/*', serve)
        p.goto(HOME + 'index.html')
        p.wait_for_function("!!book && !document.querySelector('#open').disabled")
        assert p.inner_text('#title') == reference['name']
        assert p.inner_text('#intro') == reference['scenes'][0]['text'][:240]
        assert p.evaluate("book.scenes.length===7 && document.body.scrollWidth<=innerWidth")
        assert p.evaluate('lessons') == guide
        p.click('#help summary')
        assert guide[-1][1] in p.inner_text('#guide')
        p.click('#help summary')
        def pick(name, data, expect='تم فتح'):
            with p.expect_file_chooser() as f:
                p.click('#open')
            f.value.set_files({'name': name, 'mimeType': 'application/json', 'buffer': data})
            p.wait_for_function("!document.querySelector('#open').disabled")
            assert expect in p.inner_text('#status'), (name, p.inner_text('#status'))
        pick('project.json', saved)
        assert p.inner_text('#title') == 'مسرح الاختبار'
        with p.expect_file_chooser() as f:
            p.click('#open')
        f.value.set_files([])
        assert p.inner_text('#title') == 'مسرح الاختبار'
        pick('invalid.json', b'{"name":"empty","scenes":[]}', 'تعذّر')
        pick('page.html', html.encode(), 'تعذّر')
        assert p.inner_text('#title') == 'مسرح الاختبار'
        bundle = Path('LastChime/LastChime.lantern').read_bytes()
        pick('Chime.lantern', bundle)
        original = json.loads(bundle)
        assert p.inner_text('#title') == original['project']['name']
        original['files'][original['manifest'][0]['path']] += 'x'
        pick('broken.lantern', json.dumps(original).encode(), 'تعذّر')
        assert p.inner_text('#title') == original['project']['name']
        def restart():
            p.reload()
            p.wait_for_function("!!book && !document.querySelector('#open').disabled")
        restart()
        assert p.inner_text('#title') == original['project']['name']
        hero = original['project']['scenes'][0]['cast'][0]['src']['file']
        assert p.evaluate('book.scenes[0].cast[0].src') == json.loads(bundle)['files'][hero]
        p.evaluate("""window.oldLibrary=library;library=async()=>{throw Error('disk full')};void 0""")
        pick('project.json', saved, 'المساحة')
        assert p.inner_text('#title') == original['project']['name']
        restart()
        assert p.inner_text('#title') == original['project']['name']
        p.click('#remove summary')
        p.click('#forget')
        p.wait_for_function('book===original')
        restart()
        assert p.inner_text('#title') == reference['name']
        assert p.is_hidden('#remove')
        # Reader scenarios
    print('PASS Android assets, offline library, guide, editor and standalone choices')

if __name__ == '__main__':
    run(sys.argv[1])
