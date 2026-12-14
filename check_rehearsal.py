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
 def run():
  for _ in range(2):p.click('#actions button')
  assert p.evaluate('idx===1&&total===2')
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
