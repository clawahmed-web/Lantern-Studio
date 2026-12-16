from pathlib import Path
from playwright.sync_api import sync_playwright
import http.server,threading
with http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  p=b.new_page(viewport={'width':1366,'height':920})
  p.set_default_timeout(8000)
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('dialog',lambda d:d.accept())
  p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
  assert p.is_disabled('#undoEdit') and p.is_disabled('#redoEdit')
  # Leave a text edit pending, drag the actor in 24 increments, undo only the drag.
  p.fill('#editor textarea','نص محفوظ')
  hero=p.locator('#hero')
  # The character floats continuously. Scroll its stable parent, then drag it in motion.
  p.locator('#sky').scroll_into_view_if_needed()
  r=hero.bounding_box()
  x,y=r['x']+r['width']/2,r['y']+r['height']/2
  p.mouse.move(x,y);p.mouse.down()
  p.mouse.move(x+115,y-24,steps=24);p.mouse.up()
  moved=p.evaluate('current().x')
  assert moved>35 and p.evaluate('pastEdits.length===2')
  p.click('#undoEdit')
  assert p.evaluate("current().x===35&&current().text==='نص محفوظ'&&pastEdits.length===1")
  p.keyboard.press('Control+y')
  assert p.evaluate('current().x')==moved
  p.keyboard.press('Control+z')
  assert p.locator('#hero').evaluate('el=>el.style.left')=='35%'
  p.fill('#editor textarea','نسخة العرض')
  assert p.is_disabled('#redoEdit')
  p.locator('#strip button').nth(1).click()
  p.click('#sceneLater')
  p.click('#undoEdit')
  assert p.evaluate("idx===1&&current().name==='جسر الريح'&&project.scenes[0].choices[0][2]===1")
  p.click('#redoEdit')
  assert p.evaluate("idx===2&&current().name==='جسر الريح'&&project.scenes[0].choices[0][2]===2")
  p.click('#undoEdit')
  p.evaluate('start()')
  # History stays out of public HTML and the saved project.
  with p.expect_download() as d:p.evaluate('exportStory()')
  raw=Path(d.value.path()).read_text()
  assert 'نص محفوظ' not in raw
  assert p.evaluate("!localStorage.lantern1.includes('نص محفوظ')")
  p.evaluate("()=>{for(let i=0;i<55;i++){current().text=String(i);persist()}}")
  assert p.evaluate('pastEdits.length===50')
  p.evaluate('fresh()')
  assert p.is_disabled('#undoEdit') and p.is_disabled('#redoEdit')
  p.goto('about:blank')
  p.context.set_offline(True)
  p.set_content(raw)
  assert p.evaluate("playing&&current().text==='نسخة العرض'&&current().x===35&&!pastEdits.length")
  assert not p.is_visible('#undoEdit') and not p.is_visible('#redoEdit')
  p.locator('#actions button').first.click()
  assert p.evaluate("idx===1&&current().name==='جسر الريح'")
  assert not errors,errors
  print('PASS history drag, redo, branching, reorder, isolation and offline playback')
  b.close()
 server.shutdown()
