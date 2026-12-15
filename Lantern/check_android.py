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
    assert assets['LastChime.lantern'] == Path('LastChime/LastChime.lantern').read_bytes()
    assert 'Studio.html' not in assets
    for path in Path('android/app/src/main/assets').iterdir():
        assert assets[path.name] == path.read_bytes()
    return assets

def about(p, phone=False):
    p.click('#aboutOpen')
    panel = p.get_by_role('dialog', name='عن التطبيق', exact=True)
    credit = panel.locator('.credit')
    assert credit.is_visible() and credit.inner_text() == 'An Abo Rawya App'
    assert credit.evaluate("node=>getComputedStyle(node).direction==='ltr' && node.scrollWidth<=node.clientWidth")
    assert panel.evaluate('node=>node.scrollWidth<=node.clientWidth')
    panel.get_by_role('button', name='إغلاق').click()
    assert p.is_hidden('#aboutApp')
    p.click('#aboutOpen')
    if phone:
        assert p.evaluate('leaveStage()')
    else:
        p.keyboard.press('Escape')
    assert p.is_hidden('#aboutApp')

def run(apk):
    assets = packaged(apk)
    reference = json.loads(payload(assets['Story.html'].decode()))
    with editor() as (p, _):
        about(p)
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
        assert 'An Abo Rawya App' not in html and 'aboutApp' not in html
        p.locator('#actions button').first.click()
        assert p.evaluate('idx===1 && total===2')
        p.set_viewport_size({'width':360, 'height':720})
        def serve(route):
            url = route.request.url
            assert url.startswith(HOME), url
            path = url[len(HOME):]
            mime = {'html':'text/html', 'css':'text/css', 'js':'application/javascript', 'lantern':'application/json'}[path.split('.')[-1]]
            route.fulfill(body=assets[path], content_type=mime+'; charset=utf-8')
        p.route('**/*', serve)
        p.goto(HOME + 'index.html')
        p.wait_for_function("typeof book!=='undefined' && !!book && !document.querySelector('#open').disabled")
        assert p.inner_text('#title') == reference['name']
        assert p.inner_text('#intro') == reference['scenes'][0]['text'][:240]
        assert p.evaluate("book.scenes.length===7 && document.body.scrollWidth<=innerWidth")
        about(p, phone=True)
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
            p.wait_for_function("typeof book!=='undefined' && !!book && !document.querySelector('#open').disabled")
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
        def play(button='#play'):
            p.click(button)
            p.wait_for_selector('#theater iframe')
            frame = p.locator('#theater iframe').element_handle().content_frame()
            frame.wait_for_selector('body.play #actions button')
            assert not frame.locator('#editor,#loadFile,#saveBundle,#phoneHelp').count()
            assert frame.is_hidden('#director') and frame.is_hidden('#dock')
            return frame
        frame = play()
        frame.locator('#actions button').first.click()
        assert frame.evaluate('idx===1 && total===2')
        p.click('#exit')
        assert p.is_visible('#title')
        hostile = json.loads(saved)
        hostile['name'] = '</script><script>window.injection=true</script>'
        pick('text.json', json.dumps(hostile).encode())
        frame = play()
        assert frame.evaluate('project.name') == hostile['name']
        assert frame.evaluate('!window.injection')
        assert p.evaluate('leaveStage()')
        frame = play('#chime')
        assert frame.evaluate('project.scenes.length===24 && !!current().sound')
        frame.click('#bar button[onclick="speak()"]')
        for _ in range(60):
            if frame.evaluate('audio && audio.currentTime>0'):
                break
            p.wait_for_timeout(100)
        assert frame.evaluate('audio && audio.currentTime>0')
        p.evaluate('holdReading()')
        frame.wait_for_selector('#returnToBook[open]')
        position = frame.evaluate('audio.currentTime')
        p.wait_for_timeout(350)
        assert frame.evaluate('audio.paused && audio.currentTime') == position
        frame.click('#returnToBook button')
        p.wait_for_timeout(400)
        assert frame.evaluate('!audio.paused && audio.currentTime') > position
        frame.click('#timelinePause')
        p.evaluate('holdReading()')
        p.wait_for_timeout(100)
        assert frame.evaluate("audio.paused && !document.querySelector('#returnToBook').open")
        frame.locator('#actions button').first.click()
        assert frame.evaluate("current().sceneId==='owl' && total===1")
        p.click('#exit')
        assert p.inner_text('#title') == hostile['name']
        long_book = json.loads(saved)
        first = long_book['scenes'][0]
        first['text'] = ('كيف نعيد النور إلى المدينة؟\n' * 14).strip()
        long_book['scenes'][2]['text'] = first['text']
        first['choices'][1][0] = 'أحمل النجمة ' * 12
        pick('long.json', json.dumps(long_book).encode())
        frame = play()
        for width in (320,390,600):
            p.set_viewport_size({'width':width,'height':width+350})
            frame.locator('#actions button').last.scroll_into_view_if_needed()
            assert frame.evaluate("""()=>{
             const box=id=>document.getElementById(id).getBoundingClientRect()
             const last=document.querySelector('#actions button:last-child').getBoundingClientRect()
             return box('dialog').top>=box('sky').bottom && box('actions').top>=box('dialog').bottom &&
              last.bottom<=innerHeight+1 && last.top>=0 && document.body.scrollWidth<=innerWidth
            }""")
        frame.locator('#actions button').last.click()
        assert frame.evaluate('idx===2 && total===0 && scrollY===0')
        p.click('#exit')
        pick('rotate.json', saved)
        frame = play()
        frame.locator('#actions button').first.click()
        assert frame.evaluate('idx===1 && total===2')
        for width,height in [(844,390),(568,320),(1024,460)]:
            p.set_viewport_size({'width':width,'height':height})
            frame.locator('#actions button').last.scroll_into_view_if_needed()
            assert frame.evaluate("""()=>{
             const box=id=>document.getElementById(id).getBoundingClientRect()
             return box('sky').left>=box('dialog').right-1 && box('sky').top>=-1 &&
              box('sky').bottom<=innerHeight+1 && box('sky').width>=innerWidth*.58 &&
              document.querySelector('section').scrollWidth<=document.querySelector('section').clientWidth &&
              idx===1 && total===2
            }""")
        p.set_viewport_size({'width':390,'height':844})
        assert frame.evaluate('idx===1 && total===2')
        frame.locator('#actions button').first.click()
        assert frame.evaluate('idx===3 && total===3')
        p.click('#exit')
        def touch_targets(context):
            sizes = context.locator('button:visible,summary:visible,input[type=range]:visible').evaluate_all(
                'els=>els.map(el=>[el.id,el.getBoundingClientRect().width,el.getBoundingClientRect().height])')
            assert sizes and all(w>=48 and h>=48 for _,w,h in sizes), sizes
        touch_targets(p)
        zones = json.loads(saved)
        zones['scenes'][0]['zones'] = [{'x':.95,'y':.95,'w':.05,'h':.05}]
        pick('zones.json', json.dumps(zones).encode())
        frame = play()
        for width,height in [(320,640),(720,360),(390,844)]:
            p.set_viewport_size({'width':width,'height':height})
            touch_targets(frame)
            assert frame.evaluate("""()=>{
             const a=document.querySelector('.zone').getBoundingClientRect()
             const s=document.querySelector('#sky').getBoundingClientRect()
             return a.right<=s.right+1 && a.bottom<=s.bottom+1
            }""")
        frame.click('.zone',position={'x':3,'y':3})
        assert frame.evaluate('idx===1 && total===2')
        p.click('#exit')
        timed = json.loads(saved)
        timed['scenes'][0].update(choiceTime=1,choiceDefault=0)
        pick('timer.json',json.dumps(timed).encode())
        frame = play()
        p.evaluate('holdReading();holdReading()')
        frame.wait_for_selector('#returnToBook[open]')
        p.wait_for_timeout(1200)
        assert frame.evaluate('idx===0 && autoPaused')
        frame.click('#returnToBook button')
        p.wait_for_timeout(1400)
        assert frame.evaluate('idx===1 && total===2')
        p.click('#exit')
        loot = json.loads(saved)
        loot['scenes'][0].update(walkSpeed=24,pickups=[dict(name='بوصلة',icon='compass',x=.72,y=.52)])
        pick('items.json',json.dumps(loot).encode())
        frame = play()
        for width,height in [(360,720),(720,360)]:
            p.set_viewport_size({'width':width,'height':height})
            frame.locator('#gamePad').scroll_into_view_if_needed()
            assert frame.evaluate('''()=>[...document.querySelectorAll('#gamePad button')].every(node=>{
                const r=node.getBoundingClientRect(), sky=document.querySelector('#sky').getBoundingClientRect()
                const overlap=r.right>sky.left && r.left<sky.right && r.top<sky.bottom && r.bottom>sky.top
                return !overlap && r.height>=48 && r.width>=48 && r.left>=0 && r.right<=innerWidth
            })''')
        p.set_viewport_size({'width':390,'height':844})
        frame.click('.loot')
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.picked?.length===1")
        restart()
        frame = play()
        assert frame.evaluate("bag.has('بوصلة')&&takenLoot.size===1&&!document.querySelector('.loot')")
        frame.click('#bar button[onclick="start()"]')
        assert frame.locator('.loot').count()==1
        p.click('#exit')
        # Restore score, inventory and actual choice identities, including old files.
        quest = json.loads(saved)
        quest['scenes'][0].update(once=[True], keyModes=['give'],
            tools=[{'mode':'take','name':'البوصلة'}])
        quest['scenes'][1]['choices'][0][2] = quest['scenes'][0]['sceneId']
        pick('quest.json',json.dumps(quest).encode())
        frame = play()
        frame.locator('#actions button').first.click()
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.key")
        restart()
        frame = play()
        assert frame.evaluate("idx===1 && total===2 && hasKey && bag.has('البوصلة')")
        frame.click('#bag')
        assert 'البوصلة' in frame.inner_text('#msg')
        frame.locator('#actions button').first.click()
        frame.locator('#actions button').first.click()
        assert frame.evaluate('idx===1 && total===3')
        frame.click('#bar button[onclick="start()"]')
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.total===0")
        restart()
        frame = play()
        assert frame.evaluate('idx===0 && total===0 && !hasKey && !bag.size && !claimed.size')
        frame.locator('#actions button').first.click()
        p.click('#exit')
        quest['scenes'][0]['text'] += '!'
        pick('quest.json',json.dumps(quest).encode())
        frame = play()
        assert frame.evaluate('idx===0 && total===0')
        p.click('#exit')
        p.click('#remove summary')
        p.click('#forget')
        p.wait_for_function('book===original')
        frame = play()
        assert frame.evaluate('idx===1 && total===2')
        p.click('#exit')
        # Old numeric links and normalized positions survive the phone round trip.
        old = dict(reference, schemaVersion=1, name='إصدار أول')
        pick('v1.json', json.dumps(old).encode())
        frame = play()
        assert frame.evaluate('current().x===35')
        p.click('#exit')
        v2 = dict(old, schemaVersion=2, name='إصدار ثانٍ')
        for scene in v2['scenes']:
            for prop in ('x', 'y', 'size'):
                scene[prop] /= 100
        version_two = json.dumps(v2)
        pick('v2.json', version_two.encode())
        frame = play()
        assert frame.evaluate('current().x===35')
        frame.locator('#actions button').first.click()
        assert frame.evaluate('idx===1 && total===2')
        p.click('#exit')
        for bad, reason in [
            (dict(v2,schemaVersion=12),'المشروع من إصدار أحدث'),
            (dict(v2,schemaVersion=0),'رقم إصدار'),
            (dict(v2,schemaVersion='3'),'رقم إصدار'),
            ({'localMedia':1},'حفظ تلقائي'),
            ({'format':'LanternBundle','version':2},'الحزمة من إصدار أحدث'),
            ({'format':'LanternBundle','version':1,'project':dict(v2,schemaVersion=42)},'المشروع من إصدار أحدث')
        ]:
            pick('new.json', json.dumps(bad).encode(), reason)
            assert p.evaluate("library('read')") == version_two
        restart()
        frame = play()
        assert frame.evaluate('idx===1 && total===2')
        p.click('#exit')
        p.add_init_script('window.structuredClone=undefined')
        p.reload()
        assert 'WebView' in p.inner_text('#status')
        assert p.is_disabled('#open')
        # Reader scenarios
    print('PASS Android assets, offline library, guide, editor and standalone choices')

if __name__ == '__main__':
    run(sys.argv[1])
