from pathlib import Path
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(8000)
 p.set_content(Path('Studio.html').read_text())
 p.evaluate('x=>{project=x;idx=0;tab=1;render()}',json.loads(Path('Worlds.json').read_text()))
 def transfer(button):
  p.locator('#cast details summary').first.click()
  p.click(button)
 transfer('.sendCast')
 assert p.evaluate('current().cast.length===1&&project.scenes[1].cast.length===2')
 transfer('.moveCast')
 assert p.evaluate('current().cast.length===0')
 def verify():
  assert p.evaluate('current().cast.length===3&&new Set(current().cast.map(a=>a.id)).size===3')
  assert p.locator('#sky canvas').count()==1
 p.evaluate('idx=1;render()')
 verify()
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 assert p.evaluate('current().cast.length===0')
 p.click('#actions button')
 verify()
 assert not errors,errors
 print('PASS')
