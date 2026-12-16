from pathlib import Path
import threading,http.server
from playwright.sync_api import sync_playwright

server=http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 p.set_default_timeout(8000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
 p.evaluate("project.name='PRIVATE-ORIGINAL';idx=2;persist();render()")
 saved=p.evaluate('localStorage.lantern1')
 def launch(selector):
  p.click(selector)
  frame=p.locator('#practiceModal iframe').element_handle().content_frame()
  frame.wait_for_selector('#sky')
  return frame
 def leave():
  p.click('#exitPractice')
  p.wait_for_selector('#practiceModal iframe',state='detached')
  assert p.evaluate('localStorage.lantern1')==saved
  assert p.evaluate("idx===2&&project.name==='PRIVATE-ORIGINAL'")
 f=launch('#tryTab')
 for i in range(5):
  f.locator('#tabs button').nth(i).click()
  f.click('#checkExercise')
  assert f.locator('#practiceResult').get_attribute('data-passed')=='false'
  if i==0:f.locator('#editor input[type=text]').nth(1).fill('المرفأ')
  if i==1:f.click('[data-set=cave]')
  if i==2:
   f.click('#addLine')
   f.locator('.lineRow input').first.fill('N')
   f.locator('.lineRow textarea').first.fill('Hello')
  if i==3:f.locator('.rewardOnce').first.check()
  if i==4:f.click('#branchMap summary')
  f.click('#checkExercise')
  assert f.locator('#practiceResult').get_attribute('data-passed')=='true'
 f.click('#resetExercise')
 assert f.evaluate("!current().once&&current().name==='الميناء الغارق'")
 with p.expect_download() as d:f.evaluate("exportStory()")
 exported=Path(d.value.path()).read_text()
 assert 'PRIVATE-ORIGINAL' not in exported
 leave()
 p.goto('about:blank');p.set_content(exported)
 assert p.evaluate('playing&&!practice&&!!fixed')
 p.locator('#actions button').first.click()
 assert p.evaluate('idx===1')
 assert not errors,errors
 print('PASS practice')
server.shutdown()
