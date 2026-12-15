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


if __name__=='__main__':
    options=(next((a for a in sys.argv if a.endswith('.apk')),None),WRITE)
    patch=next((int(a) for a in sys.argv if a.isdigit()),None)
    if patch in (None,221):
        curtain_editor()
        template('theatre','Theatre','آخر فانوس',theatre,*options)
    if patch in (None,222):
        mirror_settings()
        template('mirror','Mirror','معمل الضوء',mirror,*options)
