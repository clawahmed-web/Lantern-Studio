from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 p.set_default_timeout(5000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("project=reference();idx=total=0;tab=3;project.scenes=[scene(['A','',0,[['skip',0,0],['door',3,1,3,0]]]),scene(['B'])];render()")
 p.locator('.zoneToggle').last.click()
 p.locator('[data-zone="1x"]').fill('95')
 assert p.evaluate("validZones(current())&&current().zones[1].x===70")
 p.locator('#editor button').filter(has_text='حذف القرار').first.click()
 assert p.evaluate("current().zones[0].x===70")
 def verify():
  p.click('.zone')
  assert p.evaluate('idx===1&&total===3')
 p.evaluate('play(true)')
 verify()
 p.evaluate('play(false)')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 verify()
 assert not errors,errors
 print('PASS')
