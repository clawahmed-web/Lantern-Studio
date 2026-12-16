"""Check each lesson in an isolated copy, an actual export and offline APK assets."""
from pathlib import Path
import sys

from check_cutout import editor
from check_round import choose
from check_templates import download, template

WRITE='--write' in sys.argv


def curtain_editor():
    with editor() as (p,_):
        p.evaluate("openTab(0)")
        p.select_option('#curtainMode','closed')
        assert p.inner_text('#actCurtain b')==p.evaluate("current().name")
        p.select_option('#curtainMode','open')
        assert p.get_attribute('#actCurtain','data-state')=='open'
        p.select_option('#curtainMode','')
        assert p.evaluate("!$('actCurtain')&&!('curtain' in current())")
        assert p.evaluate("""()=>{
          const bad=structuredClone(project);bad.scenes[0].curtain='wide'
          try{validateProject(bad);return false}catch{return true}
        }""")
        p.emulate_media(reduced_motion='no-preference')
        p.evaluate("project=twoActPlay();play(true)")
        assert p.evaluate("getComputedStyle($('actCurtain').firstChild).animationName==='drawAside'")
        choose(p)
        assert p.evaluate("getComputedStyle($('actCurtain').firstChild).animationDirection==='normal'")
        choose(p)
        assert p.evaluate("getComputedStyle($('actCurtain').firstChild).animationDirection==='reverse'")
    print('PASS curtain settings, invalid value, opening/closing animations',flush=True)


def theatre(p):
    def closed(name):
        assert p.get_attribute('#actCurtain','data-state')=='closed'
        assert p.inner_text('#actCurtain b')==name
        assert p.evaluate("getComputedStyle($('actCurtain').firstChild).animationName==='none'")
    def opened():
        assert p.get_attribute('#actCurtain','data-state')=='open'
        assert not p.locator('#actCurtain b').count()
        assert p.evaluate("current().world==='stage'&&current().lines.length===2&&current().cast[0].keys.length===2")
        p.wait_for_selector('#sky canvas[data-world=stage]',timeout=24000)
        assert p.evaluate("current().furniture[5].hidden===false")
        if p.evaluate("window.name!=='audience'"):
            assert not p.is_hidden('#playChair')
        else:
            # The Android reader deliberately hides the studio dock.
            assert p.is_hidden('#dock')
            if WRITE and p.evaluate('idx===1&&total===0'):
                p.page.wait_for_timeout(1600)
                p.page.screenshot(path='private/ActMobile.png')
        assert p.evaluate("stage3.canvas.isConnected && stage3.drawCount()>0 && !!document.querySelector('#castPicker option[value=sahar]')")
    for i,end in enumerate(['نور على الرصيف','شراع النجدة']):
        closed('آخر فانوس')
        choose(p)
        opened()
        if WRITE and not i and hasattr(p,'screenshot'):
            p.wait_for_timeout(1750)
            p.screenshot(path='private/Act.png')
        choose(p,i)
        closed('استراحة')
        assert p.evaluate('total')==1-i
        choose(p)
        opened()
        choose(p)
        closed(end)
        assert p.evaluate('!current().choices.length')
        p.evaluate('start()')


def mirror_settings():
    with editor() as (p,_):
        p.evaluate("project=mirrorLesson();idx=0;render();openTab(3)")
        p.fill('#mirrorAngleSetting','18')
        p.fill('#mirrorTargetSetting','48')
        raw=download(p,p,'saveFile()')
        p.evaluate("raw=>{project=readProject(raw);play(true)}",raw.decode())
        assert p.input_value('#mirrorRange')=='18'
        p.fill('#mirrorRange','48')
        assert p.is_enabled('#actions button')
        assert p.evaluate("""()=>{
          const bad=structuredClone(project)
          bad.scenes[0].mirrorTarget=95
          try{validateProject(bad);return false}catch{return true}
        }""")
        with p.expect_download() as ready:
            p.evaluate('exportStory()')
        html=Path(ready.value.path()).read_text()
        assert 'function mirrorLesson(' not in html
        p.goto('about:blank')
        p.set_content(html)
        assert p.input_value('#mirrorRange')=='18'
        assert '48°' in p.inner_text('#mirrorGoal')
    print('PASS saved mirror configuration, validation and export',flush=True)


def mirror(p):
    assert p.is_disabled('#actions button')
    p.evaluate('chooseScene(current(),current().choices[0])')
    assert p.evaluate('idx===0')
    assert p.evaluate("""()=>{
      const range=$('mirrorRange')
      for(let i=0;i<=80;i++){
        range.value=i;range.dispatchEvent(new Event('input'))
        const a=$('inBeam').getPointAtLength(0)
        const b=$('outBeam').getPointAtLength($('outBeam').getTotalLength())
        const measure=v=>Math.atan2(Math.abs(v.x-450),326-v.y)*180/Math.PI
        if(Math.abs(measure(a)-i)>.001||Math.abs(measure(b)-i)>.001||
           a.x>450||b.x<450||$('inDegrees').textContent!==i+'°'||
           $('outDegrees').textContent!==i+'°'||$('actions').firstElementChild.disabled===(i===45))return false
      }
      return current().mirrorAngle===25
    }""")
    p.click('#mirrorLab button')
    assert p.input_value('#mirrorRange')=='25'
    p.fill('#mirrorRange','44')
    p.press('#mirrorRange','ArrowRight')
    assert p.is_enabled('#actions button')
    choose(p)
    choose(p,2)
    assert p.input_value('#mirrorRange')=='25'
    p.fill('#mirrorRange','45')
    choose(p)
    choose(p,0)
    assert p.evaluate('idx===2&&total===0')
    choose(p)
    choose(p,1)
    assert p.evaluate('idx===3&&total===1')


def board_settings():
    with editor() as (p,_):
        p.evaluate('project=drawingLesson();idx=0;render();openTab(1)')
        p.click('#artTools > summary')
        p.click('#strokeSettings summary')
        p.select_option('#strokeGap','500')
        p.select_option('#strokeIndex',index=1)
        assert p.input_value('#strokeIndex')=='1'
        p.select_option('#strokeWait','2000')
        assert p.evaluate('strokeTimes(current())')==[0,2000,2500,3000]
        p.click('#undoArt')
        assert p.locator('#strokeIndex option').count()==3
        p.click('[data-brush=line]')
        box=p.locator('#painting').bounding_box()
        p.mouse.move(box['x']+60,box['y']+60)
        p.mouse.down()
        p.mouse.move(box['x']+180,box['y']+70,steps=4)
        p.mouse.up()
        assert p.evaluate('strokeTimes(current())')==[0,2000,2500,3000]
        raw=download(p,p,'saveFile()')
        p.evaluate('x=>{project=readProject(x);idx=0;render()}',raw.decode())
        assert p.evaluate("strokeTimes(current())") == [0,2000,2500,3000]
        assert p.evaluate("""()=>{
          const bad=structuredClone(project)
          bad.scenes[0].paths[0].waitMs=-1
          try{validateProject(bad);return false}catch{return true}
        }""")
        html=download(p,p,'exportStory()')
        assert b'function strokeOptions' not in html and b'function drawingLesson' not in html
        p.goto('about:blank')
        p.set_content(html.decode())
        p.fill('#strokeSeek','1999')
        assert p.inner_text('#strokeCount')=='1 / 4'
        p.fill('#strokeSeek','2000')
        assert p.inner_text('#strokeCount')=='2 / 4'
    print('PASS drawing settings, real pointer stroke, undo, custom delay, reload and export',flush=True)


def board(p):
    def ink():
        return p.evaluate("""()=>{
         const g=$('painting').getContext('2d')
         return [[375,340],[220,178],[254,320],[380,220]].map(([x,y])=>g.getImageData(2*x,2*y,1,1).data[3]>0)
        }""")
    for ms in [1,999,1000,1999,2000,2999,3000,999]:
        p.fill('#strokeSeek',str(ms))
        assert ink()==[ms>=i*1000 for i in range(4)],(ms,ink())
    assert p.inner_text('#strokePause')=='كمّل'
    p.click('#strokePause')
    p.locator('#strokeCount').filter(has_text='2 / 4').wait_for()
    p.click('#strokePause')
    p.fill('#strokeSeek','3000')
    if WRITE and hasattr(p,'screenshot'):
        p.screenshot(path='private/Board.png')
    assert p.is_disabled('#strokePause')
    p.click('#strokeReplay')
    assert p.is_enabled('#strokePause')
    assert ink()==[True,False,False,False]
    choose(p,1)
    assert not p.locator('#strokeBar').count() and all(ink())
    choose(p)
    p.fill('#strokeSeek','3000')
    choose(p)
    assert p.evaluate('idx===2&&total===1') and all(ink())


def pier(p):
    assert p.evaluate("idx===0&&current().layers[0].x===76")
    choose(p,1)
    assert p.evaluate('idx===1&&current().layers[0].x===26')
    choose(p)
    choose(p)
    assert p.evaluate('idx===2&&total===1')


def test_transfer(apk):
    with editor() as (p,_):
        # An offline, secure context is needed to verify SHA-256 in a .lantern bundle.
        p.route('**/Studio.html',lambda route:route.fulfill(content_type='text/html; charset=utf-8',
                                                        body=Path('Studio.html').read_bytes()))
        p.goto('https://lantern.invalid/Studio.html')
        p.on('dialog',lambda d:d.accept())
        p.evaluate('project=pierLesson();idx=0;render();openTab(1)')
        p.click('#placeTransfer summary')
        original=p.evaluate("JSON.stringify(current())")
        local=p.evaluate("JSON.stringify(project.places[0])")
        p.click('#placeSample')
        assert 'الرصيف (2)' in p.inner_text('#placeTransfer')
        p.click('#importPlace')
        assert p.evaluate("JSON.stringify(current())")==original
        assert p.evaluate("project.places[1].data.layers[0].id!=='wind'")
        assert 'الرصيف (2)' in p.inner_text('#placeResult')

        def load(data,filename='source.json'):
            p.set_input_files('#placeSource',{'name':filename,'mimeType':'application/json','buffer':data})
        broken=p.evaluate("""async()=>{
          const bundle=await packProject(encodeProject(duskSource()))
          bundle.checksum='bad'
          return JSON.stringify(bundle)
        }""")
        for damaged in [b'{',broken.encode()]:
            load(damaged)
            p.locator('#placeResult').filter(has_text='تعذّر').wait_for()
            assert not p.locator('#importPlace').count()
            assert p.evaluate('project.places.length===2&&JSON.stringify(current())')==original
        # Import a scene from a legacy (percent-coordinate) project as well as a saved set.
        legacy=p.evaluate("""()=>{
          const source=duskSource(),s=source.scenes[0]
          s.text='PRIVATE_DONOR_TEXT'
          s.layers[0].unrelated='UNRELATED_METADATA'
          s.paths=[{color:'#ffaa00',points:[[0,5],[156,5]],kind:'line',w:4}]
          s.strokeGap=1000
          s.lighting={power:97}
          s.name='الرَّصيف'
          return JSON.stringify(source)
        }""")
        load(legacy.encode())
        p.select_option('#candidatePlace',index=1)
        p.click('#importPlace')
        assert p.evaluate("project.places[2].name.endsWith('(3)')")
        assert p.evaluate("project.places[2].data.strokeGap===1000&&project.places[2].data.lighting.power===97")
        bundle=p.evaluate("""async()=>JSON.stringify(await packProject(encodeProject(duskSource())))""")
        load(bundle.encode(),'source.lantern')
        p.wait_for_selector('#importPlace')
        p.click('#importPlace')
        assert p.evaluate("new Set(project.places.map(place=>place.data.layers[0].id)).size===4")
        assert p.evaluate("JSON.stringify(project.places[0])")==local
        assert p.evaluate('JSON.stringify(current())')==original
        p.locator('.applyPlace').nth(2).click()
        assert p.evaluate('current().layers[0].x===26&&current().theme===1')
        assert p.evaluate("raw=>current().text===JSON.parse(raw).text&&JSON.stringify(current().choices)===JSON.stringify(JSON.parse(raw).choices)",original)
        assert p.evaluate('current().layers!==project.places[2].data.layers')
        saved=download(p,p,'saveFile()')
        assert b'PRIVATE_DONOR_TEXT' not in saved and b'UNRELATED_METADATA' not in saved
        p.evaluate('raw=>{project=readProject(raw);idx=0;render()}',saved.decode())
        assert p.evaluate("project.places.length===4&&current().layers[0].id===project.places[2].data.layers[0].id")
        html=download(p,p,'exportStory()')
        assert b'function transferPanel' not in html and b'function duskSource' not in html
        def applied(f):
            assert f.evaluate("!current().layers.some(l=>l.id==='wind')&&current().layers[0].x===26")
            assert f.evaluate("!!document.querySelector('#painting')&&current().theme===1")
            choose(f)
            assert f.evaluate('idx===2&&total===1')
        p.evaluate('play(true)')
        applied(p)
        p.goto('about:blank')
        p.set_content(html.decode())
        assert p.evaluate('!fixed.places')
        applied(p)
        if apk:
            from check_templates import apk_preview
            apk_preview(p,apk,'Merged',saved,applied)
    print('PASS imported sets, scene, bundle, damaged files, collision repair, isolated copies and export',flush=True)


if __name__=='__main__':
    options=(next((a for a in sys.argv if a.endswith('.apk')),None),WRITE)
    patch=next((int(a) for a in sys.argv if a.isdigit()),None)
    if patch in (None,221):
        curtain_editor()
        template('theatre','Theatre','آخر فانوس',theatre,*options)
    if patch in (None,222):
        mirror_settings()
        template('mirror','Mirror','معمل الضوء',mirror,*options)
    if patch in (None,223):
        board_settings()
        template('board','Board','لوحة فيثاغورس',board,*options)
    if patch in (None,224):
        test_transfer(options[0])
        template('pier','Pier','وردة الرياح',pier,*options)
