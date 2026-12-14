from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 p.set_default_timeout(6000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("project=reference();idx=total=0;tab=4;project.scenes=[scene(['A','',0,[['Try',1,1,2,0]]]),scene(['B'])];render()")
 import io,wave
 raw=io.BytesIO()
 with wave.open(raw,'wb') as f:
  f.setparams((1,2,8000,0,'NONE','NONE'))
  f.writeframes(bytes(48000))
 p.evaluate('tab=2;render()')
 def upload(data):
  p.set_input_files('[data-media=sound]',dict(name='voice.wav',mimeType='audio/wav',buffer=data))
 upload(raw.getvalue())
 p.wait_for_function('current().soundSeconds===3')
 upload(b'bad')
 p.wait_for_function("$('msg').textContent.includes('غير صالح')")
 p.evaluate('idx=1;render()')
 p.click('#recordings summary')
 p.click('#recordings button')
 assert p.evaluate('current().sound===project.scenes[0].sound&&current().soundSeconds===3')
 p.evaluate('idx=0;render()')
 for name,line in [('نور','أهلاً'),('سليم','مرحبًا')]:
  p.click('#addLine')
  p.locator('.lineRow').last.locator('input').first.fill(name)
  p.locator('.lineRow textarea').last.fill(line)
 p.locator('.lineRow').last.get_by_text('تقديم').click()
 p.evaluate('tab=4;render()')
 def run():
  assert p.locator('#dialog').text_content().splitlines()==['سليم — مرحبًا','نور — أهلاً']
  assert p.evaluate('current().soundSeconds===3')
  p.click('#bar button[onclick="speak()"]')
  p.wait_for_function('audio&&!audio.paused')
  for _ in range(2):p.click('#actions button')
  assert p.evaluate('idx===1&&total===2&&audio.paused')
 p.evaluate('play(true)')
 run()
 p.evaluate('play(false)')
 p.click('#rehearsal summary')
 assert p.locator('#rehearsal p').count()==2
 assert p.evaluate("rehearsal[0][3]==='A'&&rehearsal[1][3]==='B'&&rehearsal[1][5]===2")
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 run()
 assert p.evaluate('rehearsal.length===0')
 assert not errors,errors
 print('PASS')
