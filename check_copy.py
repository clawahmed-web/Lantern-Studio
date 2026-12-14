from pathlib import Path
from playwright.sync_api import sync_playwright
import http.server, threading
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':830},has_touch=True)
 p.set_default_timeout(8000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
 p.tap('#tutorialStart')
 p.screenshot(path='/tmp/tutorial-phone.png')
 assert p.evaluate("$('courseModal').scrollWidth<=$('courseModal').clientWidth")
 p.fill('#courseQuery','OBJ')
 p.click('#courseList button')
 assert p.evaluate('activeLesson===12')
 p.fill('#courseQuery','')
 p.tap('#exitCourse')
 p.evaluate("project.name='test-copy';idx=2;current().text='UNSAVED-ORIGINAL';persist();total=4;render()")
 saved=p.evaluate('localStorage.lantern1')
 p.locator('#tabs button').first.tap()
 p.tap('#practiceCopy')
 f=p.locator('#practiceModal iframe').element_handle().content_frame()
 f.wait_for_selector('#resetExercise')
 assert f.evaluate("idx===2&&current().text==='UNSAVED-ORIGINAL'")
 f.locator('#editor textarea').first.fill('TEST')
 f.tap('#resetExercise')
 assert f.evaluate("idx===2&&current().text==='UNSAVED-ORIGINAL'")
 f.locator('#editor textarea').first.fill('only-copy')
 with p.expect_download() as d:f.evaluate('exportStory()')
 html=Path(d.value.path()).read_text()
 assert 'UNSAVED-ORIGINAL' not in html
 p.tap('#exitPractice')
 p.wait_for_selector('#practiceModal iframe',state='detached')
 assert p.evaluate("localStorage.lantern1") == saved
 assert p.evaluate("idx===2&&total===4&&current().text==='UNSAVED-ORIGINAL'")
 p.goto('about:blank');p.set_content(html)
 assert p.evaluate("playing&&project.scenes[2].text==='only-copy'&&!practice")
 assert not errors,errors
 print('PASS copy and mobile')
server.shutdown()
