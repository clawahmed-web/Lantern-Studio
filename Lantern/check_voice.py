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
 with p.expect_download() as d:p.evaluate('exportStory()')
 load(Path(d.value.path()).read_text())
 verify()
 assert not errors,errors
 print('PASS')
