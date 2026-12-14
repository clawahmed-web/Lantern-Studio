from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(6000)
 def load(html):
  p.goto('about:blank')
  p.evaluate('''()=>{
   window.spoken=[]
   window.voices=['en-US','en-GB'].map(lang=>({name:lang,lang,voiceURI:lang}))
   window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}}
   Object.defineProperty(window,'speechSynthesis',{value:Object.assign(new EventTarget(),{
    getVoices:()=>voices,speak:u=>spoken.push(u),cancel:()=>{}
   })})
  }''')
  p.set_content(html)
 load(Path('Studio.html').read_text())
 p.evaluate("project=reference();idx=0;tab=2;project.scenes=[scene(['A','Hello',0,[['Next',0,1]]]),scene(['B','مرحبا'])];render()")
 listen='#bar button[onclick="speak()"]'
 p.click(listen)
 assert p.evaluate("spoken.length===0&&$('msg').textContent.includes('لا يوجد')")
 p.select_option('#voiceLang','en')
 p.select_option('#voiceName','en-GB')
 p.click('#addLine')
 p.locator('.lineRow textarea').fill('Hello')
 p.fill('.translation','مرحبًا')
 p.fill('.cueTime','0.5')
 p.locator('.cueTime').blur()
 def verify():
  assert p.evaluate("current().lines[0].at===0.5")
  p.evaluate('syncCaption(current(),0.25)')
  assert p.locator('#dialog').text_content()==''
  p.evaluate('syncCaption(current(),0.5)')
  assert p.locator('#dialog').text_content().splitlines()==['Hello','مرحبًا']
  p.click(listen)
  assert p.evaluate("spoken.at(-1).lang==='en-GB'&&spoken.at(-1).text==='Hello'")
  p.evaluate("voices.pop()")
  p.click(listen)
  assert p.evaluate("spoken.at(-1).lang==='en-US'")
 verify()
 import io,wave
 raw=io.BytesIO()
 with wave.open(raw,'wb') as f:
  f.setparams((1,2,8000,0,'NONE','NONE'))
  f.writeframes(bytes(48000))
 p.set_input_files('[data-media=sound]',dict(name='voice.wav',mimeType='audio/wav',buffer=raw.getvalue()))
 p.wait_for_function('current().soundSeconds===3')
 original=p.evaluate('current().sound')
 p.fill('#clipFrom','0.25')
 p.fill('#clipTo','1.4')
 p.click('#applyClip')
 p.fill('#clipTo','0.1')
 p.click('#applyClip')
 def check_clip():
  assert p.evaluate('current().sound')==original
  assert p.evaluate('current().clipFrom===0.25&&current().clipTo===1.4')
  p.click(listen)
  p.wait_for_function('audio&&!audio.paused&&audio.currentTime>=.25')
  p.wait_for_function("audio.currentTime>.6&&!audio.paused&&$('dialog').textContent.includes('مرحبًا')")
  p.wait_for_function('audio.paused&&audio.currentTime>=1.4')
  assert p.evaluate('audio.currentTime<1.7')
 check_clip()
 with p.expect_download() as d:p.evaluate('exportStory()')
 load(Path(d.value.path()).read_text())
 check_clip()
 p.evaluate("current().sound=''")
 verify()
 assert not errors,errors
 print('PASS')
