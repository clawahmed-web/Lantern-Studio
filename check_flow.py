from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(5000)
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("project=reference();idx=tab=total=0;project.scenes=[scene(['A','',0,[['go',2,1]]]),scene(['B','',0,[['back',0,0]]])];render()")
 p.select_option('#blend','500')
 p.select_option('#autoSeconds','1')
 def sequence():
  p.click('#pauseFlow')
  p.wait_for_timeout(1200)
  assert p.evaluate('idx===0')
  p.click('#pauseFlow')
  p.wait_for_function('idx===1&&!pendingScene')
  assert p.evaluate('total===2')
  p.evaluate('start()')
 def verify():
  assert p.evaluate("current().blend===500")
  assert p.evaluate("()=>{const b=$('actions').firstChild;b.click();b.click();return !!pendingScene}")
  p.wait_for_function('idx===1&&!pendingScene')
  assert p.evaluate('total===2')
  p.click('#actions button')
  assert p.evaluate('idx===0')
 verify()
 p.evaluate('play(true)')
 sequence()
 p.evaluate('play(false)')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 verify()
 p.evaluate('start()')
 sequence()
 assert not errors,errors
 print('PASS')
