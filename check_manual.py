"""Manual-only authoring and playback must not use generation services."""
from check_cutout import editor,upload
from check_joints import move,player
from pathlib import Path
import json

def fake(p):
    p.evaluate("""()=>{
     window.uses=0
     Object.defineProperty(window,'speechSynthesis',{configurable:true,value:Object.assign(new EventTarget(),{
       getVoices:()=>{uses++;return []},speak:()=>uses++,cancel:()=>{}
     })})
     window.fetch=()=>{uses++;throw Error('request not permitted in this test')}
    }""")
with editor() as (p,picture):
    p.evaluate('tab=0;edit()')
    p.click('#manualOnly')
    fake(p)
    assert p.is_disabled('#scanSpeakers') and p.is_disabled('#splitDraft')
    p.click('#scriptPanel summary')
    p.fill('#scriptText','نور تدير الساعة')
    p.evaluate('openTab(1)')
    upload(p,'input[data-media=hero]',picture)
    p.click('#editor .jointOpen')
    assert p.is_disabled('#jointEstimate')
    move(p,0,.53,.28)
    p.click('#jointApply')
    p.evaluate('openTab(2)')
    assert not p.locator('#voiceName,#makeVoice').count()
    p.click('#addLine')
    p.locator('.lineRow textarea').fill('تدق الساعة من جديد')
    p.evaluate('speak()')
    assert p.evaluate("uses===0&&project.manualOnly&&current().rigging.frames[0][0].score===1")
    with p.expect_download() as d:p.evaluate('saveFile()')
    saved=json.loads(Path(d.value.path()).read_text())
    assert saved['manualOnly'] and saved['scriptDraft']=='نور تدير الساعة'
    p.evaluate("project.scenes[1].sound=practiceTone(431);project.scenes[1].soundSeconds=4")
    html=player(p)
    fake(p)
    assert p.evaluate("project.manualOnly&&$('dialog').textContent.includes('تدق الساعة')")
    assert 'نور تدير الساعة' not in html and 'function updateManualButton' not in html
    p.evaluate('speak()')
    assert p.evaluate('uses===0')
    p.locator('#actions button').first.click()
    p.evaluate('speak()')
    p.wait_for_function("audio&&!audio.paused&&audio.currentTime>0")
    assert p.evaluate('uses===0')
with editor() as (p,_):
    p.evaluate("window.interrupted=false;narrationRequest=new AbortController();narrationRequest.signal.onabort=()=>interrupted=true")
    p.click('#manualOnly')
    assert p.evaluate('interrupted&&project.manualOnly')
    p.click('#manualOnly')
    p.evaluate('openTab(2)')
    assert p.locator('#voiceName').count()==1
print('PASS manual draft, joint entry, cancellation, silent text, existing recording, re-enable and offline export')
