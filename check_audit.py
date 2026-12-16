from pathlib import Path
import io, wave
from playwright.sync_api import sync_playwright

with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(10000)
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("""project=reference();idx=total=0;tab=2
 project.scenes=[scene(['راوٍ','أهلاً',0,[['التالي',0,1]]]),scene(['صامت']),scene(['قراءة','Hi']),scene(['تالف']),scene(['مؤقت'])];render()""")
 raw=io.BytesIO()
 with wave.open(raw,'wb') as f:
  f.setparams((1,2,8000,0,'NONE','NONE'))
  f.writeframes(bytes(32000))
 p.set_input_files('[data-media=sound]',dict(name='audio.wav',mimeType='audio/wav',buffer=raw.getvalue()))
 p.wait_for_function('current().soundSeconds===2')
 p.evaluate("""()=>{
  const [a,b,c,d,e]=project.scenes
  c.voiceLang='en'
  d.sound=d.music='data:audio/wav;base64,AAAA'
  e.sound=e.music=a.sound
  e.clipFrom=.5;e.clipTo=9
  e.lines=[{speaker:'نور',text:'Hello',at:.2},{speaker:'سليم',text:'Hi',at:1},{speaker:'منى',text:'Hi',at:1}]
  window.speechSynthesis.getVoices=()=>[{voiceURI:'en',lang:'en-GB'}]
  tab=4;render()
 }""")
 def scan():
  p.click('#checkAudio')
  p.wait_for_function("!$('checkAudio').disabled")
  return p.locator('#audioReport').text_content()
 report=scan()
 for note in ['للمراجعة 4','لا تسجيل ولا نص','سيقرأ النص صوت الجهاز','تعذّر تشغيل تسجيل','تعذّر تشغيل الموسيقى','حدود القص','نور • بداية','منى • وقت']:
  assert note in report,report
 assert 'راوٍ' not in report
 p.evaluate('window.speechSynthesis.getVoices=()=>[]')
 assert 'ولا صوت جهاز مطابق' in scan()
 p.locator('#audioReport button').last.click()
 assert p.evaluate('idx===4&&tab===2')
 p.evaluate("project.scenes=project.scenes.slice(0,2);project.scenes[1].sound=project.scenes[0].sound;idx=0;tab=4;render()")
 assert 'للمراجعة 0' in scan()
 def verify():
  p.click('#bar button[onclick="speak()"]')
  p.wait_for_function('audio&&!audio.paused')
  p.click('#actions button')
  assert p.evaluate('idx===1&&audio.paused')
 verify()
 p.evaluate('start()')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 assert not p.locator('#audioReport').count()
 verify()
 assert not errors,errors
 print('PASS audio audit')
