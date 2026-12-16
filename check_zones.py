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
 def drag(selector,dx,dy):
  p.locator(selector).scroll_into_view_if_needed()
  r=p.locator(selector).bounding_box()
  x=r['x']+r['width']/2;y=r['y']+r['height']/2
  p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+dx,y+dy,steps=4);p.mouse.up()
 drag('.zone',-100,-10)
 drag('.zoneGrip',40,30)
 assert p.evaluate('validZones(current())&&current().zones[0].x<70&&current().zones[0].w>30')
 expected=p.evaluate('current().zones[0]')
 p.locator('.keyMode').first.select_option('use')
 p.evaluate("current().choices.push(['key',0,0]);render()")
 p.locator('.keyMode').last.select_option('give')
 def verify():
  assert p.evaluate('current().zones[0]')==expected
  assert p.locator('.zoneGrip').count()==0
  p.click('.zone')
  assert p.evaluate('idx===0&&total===0&&!hasKey')
  p.locator('#actions button').last.click()
  assert p.evaluate('hasKey')
  p.click('.zone')
  assert p.evaluate('idx===1&&total===3&&!hasKey')
  p.evaluate('start()')
  p.locator('#actions button').last.click()
  p.evaluate('start()')
  assert p.evaluate('!hasKey')
 p.evaluate('play(true)')
 verify()
 p.evaluate('play(false)')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 verify()
 assert not errors,errors
 print('PASS')
