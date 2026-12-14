from pathlib import Path
import io, wave, math, struct
from playwright.sync_api import sync_playwright
def tone(hz):
 buf=io.BytesIO()
 with wave.open(buf,'wb') as f:
  f.setparams((1,2,8000,0,'NONE','NONE'))
  f.writeframes(b''.join(struct.pack('<h',int(8500*math.sin(i*hz*math.pi/4000))) for i in range(16000)))
 return dict(name='tone.wav',mimeType='audio/wav',buffer=buf.getvalue())
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(6000)
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("project=reference();idx=total=0;tab=2;project.scenes=[scene(['A','Hi',0,[['Go',1,1]]]),scene(['B'])];render()")
 p.set_input_files('[data-media=sound]',tone(550))
 p.wait_for_function('current().soundSeconds===2')
 p.set_input_files('#musicFile',tone(220))
 p.wait_for_function('!!current().music')
 for k,v in [('voiceVolume','80'),('musicVolume','60'),('duck','50')]:p.fill('#'+k,v)
 p.fill('#clipTo','1')
 p.click('#applyClip')
 p.check('#enableLip')
 p.fill('#lipY','42')
 assert p.locator('#lipOverlay').count()==1
 p.evaluate('tab=3;render()')
 p.select_option('.winFx','bell')
 p.select_option('.failFx','low')
 p.evaluate('current().choices[0].push(1,0);tab=2;render()')
 def verify():
  p.evaluate('total=-2')
  p.click('#actions button')
  assert p.evaluate('idx===0&&fxNode.frequency.value===220')
  p.evaluate('total=0')
  p.click('#bar button[onclick="speak()"]')
  p.wait_for_function('speakingNow&&!music.paused&&music.volume===0.3&&audio.volume===0.8')
  p.wait_for_function("current().lipY===42&&parseFloat($('lipOverlay')?.style.height)>3")
  p.wait_for_function('audio.paused&&music.volume===0.6&&!music.paused')
  assert p.locator('#lipOverlay').count()==0
  p.evaluate('window.oldMusic=music')
  p.click('#actions button')
  assert p.evaluate('oldMusic.paused&&idx===1&&fxNode.frequency.value===880')
 verify()
 p.evaluate('start()')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 verify()
 assert not errors,errors
 print('PASS')
