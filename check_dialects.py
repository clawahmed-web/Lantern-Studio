"""Device voice settings, simulated speech inventory and WebMessagePort bridge."""
from pathlib import Path
from check_android import HOME,packaged
from check_cutout import editor
from check_joints import player
import json,sys

VOICES=[dict(voiceURI=tag,lang=tag,name=tag,localService=True) for tag in ['ar-JO','ar-EG','en-US','en-GB','fr-FR']]

def fake(p):
    p.evaluate("""list=>{
      window.spoken=[]
      window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}}
      Object.defineProperty(window,'speechSynthesis',{configurable:true,value:Object.assign(new EventTarget(),{
       getVoices:()=>list,speak:u=>{spoken.push(u);u.onstart?.()},cancel:()=>{}
      })})
      refreshNarrators()
    }""", VOICES)

def set_slider(p,id,value):
    p.locator('#'+id).evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))}",value)

def editor_check():
    with editor() as (p,_):
        fake(p)
        p.evaluate("openTab(2)")
        p.select_option('#voiceLocale','ar-eg')
        p.select_option('#voiceName','ar-EG')
        set_slider(p,'voiceRate',.85)
        set_slider(p,'voicePitch',1.2)
        set_slider(p,'voiceVolume',70)
        p.click('#voicePreview')
        assert p.evaluate("spoken.at(-1).lang==='ar-EG' && spoken.at(-1).rate===.85 && spoken.at(-1).pitch===1.2 && spoken.at(-1).volume===.7")
        p.get_by_text('تطبيق إعدادات الراوي على كل المشاهد',exact=True).click()
        assert p.evaluate("project.scenes.every(s=>s.voiceLocale==='ar-eg')")
        with p.expect_download() as d:p.evaluate('saveFile()')
        data=json.loads(Path(d.value.path()).read_text())
        assert data['scenes'][0]['voicePitch']==1.2
        p.evaluate("current().sound=practiceTone(360);current().soundSeconds=4")
        player(p)
        fake(p)
        p.click('#bar button[onclick="speak()"]')
        assert p.evaluate("spoken.at(-1).lang==='ar-EG' && spoken.at(-1).rate===.85")
        p.set_viewport_size({'width':360,'height':740})
        p.click('#voiceSettings')
        assert p.evaluate("document.querySelector('#narratorDialog').scrollWidth<=document.querySelector('#narratorDialog').clientWidth")
        p.select_option('#listenLang','en')
        p.select_option('#listenLocale','en-gb')
        p.click('#applyNarrator')
        assert p.evaluate("spoken.at(-1).lang==='en-GB'")
        p.click('#voiceSettings')
        p.select_option('#listenMode','auto')
        set_slider(p,'listenRate',1.25)
        p.click('#applyNarrator')
        p.wait_for_function("audio && !audio.paused && audio.playbackRate===1.25")
        assert p.evaluate("current().sound && current().voiceLocale==='ar-eg'")
        p.goto('about:blank')
        p.set_content(Path('LastChime/index.html').read_text())
        fake(p)
        p.click('#begin')
        p.click('#storyMenu')
        p.get_by_text('الصوت واللهجة',exact=True).last.click()
        p.select_option('#listenLocale','ar-eg')
        p.click('#applyNarrator')
        assert p.evaluate("spoken.at(-1).lang==='ar-EG' && audio.paused")

def phone_check(apk):
    assets=packaged(apk)
    with editor() as (p,_):
        def serve(route):
            key=route.request.url[len(HOME):]
            mime={'html':'text/html','css':'text/css','js':'application/javascript','lantern':'application/json'}
            route.fulfill(body=assets[key],content_type=mime[key.split('.')[-1]]+';charset=utf-8')
        p.route('**/*',serve)
        p.set_viewport_size({'width':390,'height':844})
        p.goto(HOME+'index.html')
        p.wait_for_selector('#play:enabled')
        p.evaluate("""voices=>{
          window.sent=[]
          const pipe=new MessageChannel()
          pipe.port1.onmessage=e=>{
           const m=JSON.parse(e.data)
           if(m.op==='voices')pipe.port1.postMessage(JSON.stringify({voices}))
           if(m.op==='speak')sent.push(m)
          }
          window.dispatchEvent(new MessageEvent('message',{data:'lantern-speech',ports:[pipe.port2]}))
        }""",VOICES)
        p.click('#chime')
        frame=p.frame_locator('#theater iframe')
        frame.locator('#voiceSettings').click()
        frame.locator('#listenLocale').select_option('ar-eg')
        frame.locator('#listenPreview').click()
        p.wait_for_function("sent.some(m=>m.voice==='ar-EG')")
        frame.locator('#applyNarrator').click()
        p.wait_for_function("sent.length===2 && sent[1].voice==='ar-EG'")
        p.click('#exit')

if __name__=='__main__':
    editor_check()
    phone_check(sys.argv[1])
    print('PASS language, regional voice, sample, sliders, recording, Chime, export and simulated Android TTS port')
