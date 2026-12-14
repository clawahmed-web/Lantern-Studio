from pathlib import Path
import threading,http.server
from playwright.sync_api import sync_playwright
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':810},has_touch=True)
 p.on('pageerror',lambda e:print(e))
 p.set_default_timeout(6000)
 p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
 p.evaluate("project.name='private';persist()")
 original=p.evaluate('localStorage.lantern1')
 def exercise(ok):
  p.tap('#tryLesson')
  f=p.locator('#practiceModal iframe').element_handle().content_frame()
  f.wait_for_selector('#checkExercise')
  if ok:
   f.locator('#editor input[type=text]').nth(1).fill('المرفأ')
   f.tap('#checkExercise')
   p.wait_for_function('courseDone.size===1')
  p.tap('#exitPractice')
  p.wait_for_selector('#practiceModal iframe',state='detached')
 def verify(count):
  p.tap('#showProgress')
  assert p.evaluate("Array.from(document.querySelectorAll('#sectionProgress progress'),x=>x.value)")==[count,0,0,0,0,0]
  p.locator('#sectionProgress button').first.tap()
  assert p.evaluate('activeLesson')==count
 p.tap('#tutorialStart')
 exercise(False);verify(0)
 exercise(True);exercise(True);verify(1)
 p.reload()
 p.tap('#tutorialStart')
 verify(1)
 p.tap('#showProgress')
 p.screenshot(path='/tmp/lesson-progress.png')
 p.once('dialog',lambda d:d.accept())
 p.tap('#resetProgress')
 verify(0)
 assert p.evaluate('localStorage.lantern1')==original
 p.tap('#exitCourse')
 with p.expect_download() as d:p.evaluate('exportStory()')
 signed=Path(d.value.path()).read_text()
 p.goto('about:blank');p.set_content(signed)
 assert p.evaluate('playing&&courseDone.size===0')
 assert not p.locator('#showProgress').is_visible()
 print('PASS progress')
server.shutdown()
