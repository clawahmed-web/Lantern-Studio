from pathlib import Path
import io, wave
from playwright.sync_api import sync_playwright

with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(8000)
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("""()=>{
  project=reference();idx=0;tab=2
  const a=scene(['A','Hello',0,[['Go',0,1]]])
  a.lines=[{speaker:'N',text:'First',at:0.5},{speaker:'N',text:'Second',at:1.5}]
  const keys=[20,50,80].map(x=>({x,y:81,lift:1,yaw:30,size:38}))
  a.cast=[{...keys[0],name:'Traveler',id:'t',src:avatar,keys}]
  project.scenes=[a,scene(['B'])];render()
 }""")
 raw=io.BytesIO()
 with wave.open(raw,'wb') as f:
  f.setparams((1,2,8000,0,'NONE','NONE'));f.writeframes(bytes(64000))
 p.set_input_files('[data-media=sound]',dict(name='sync.wav',mimeType='audio/wav',buffer=raw.getvalue()))
 p.check('#syncAudio')
 p.fill('#clipFrom','0.5');p.fill('#clipTo','2.5');p.click('#applyClip')
 def verify():
  assert p.locator('#timelineSeek').is_visible()
  assert p.evaluate('!linkedAudio')
  p.click('#bar button[onclick="speak()"]')
  p.wait_for_function('linkedAudio&&!audio.paused&&audio.currentTime>.6')
  p.click('#timelinePause')
  p.wait_for_function('audio.paused')
  for time,x,line in [(2,65,'Second'),(1,35,'First')]:
   p.fill('#timelineSeek',str(time))
   p.wait_for_function('t=>!audio.seeking&&Math.abs(audio.currentTime-t)<.02',arg=time)
   assert p.evaluate("parseFloat(document.querySelector('.actor').style.left)")==x
   assert line in p.locator('#dialog').text_content()
  p.click('#timelinePause')
  p.wait_for_function('!linkedAudio&&audio.paused')
  assert p.evaluate("document.querySelector('.actor').style.left==='80%'")
  p.click('#actions button')
  assert p.locator('#timeline').is_hidden()
 verify()
 p.evaluate('start()')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank');p.set_content(Path(d.value.path()).read_text())
 verify()
 assert not errors,errors
 print('PASS sync')
