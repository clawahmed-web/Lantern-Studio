from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 p.set_default_timeout(5000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("project=reference();idx=total=0;tab=3;project.scenes=[scene(['A','',0,[['collect',3,0],['pay',-1,0],['gate',2,1,5,2]]]),scene(['B']),scene(['C'])];render()")
 p.locator('.rewardOnce').first.check()
 p.locator('.rewardOnce').nth(1).check()
 p.locator('.keyMode').nth(2).select_option('use')
 p.locator('.lockedRoute').check()
 p.locator('.rewardOnce').nth(2).check()
 def pick(i):
  p.locator('#actions button').nth(i).click()
 def verify():
  pick(0);pick(0)
  assert p.evaluate('total===3')
  pick(1);pick(1)
  assert p.evaluate('total===1')
  p.evaluate('start()')
  pick(0)
  assert p.evaluate('total===3')
  p.evaluate('start()')
  pick(2)
  assert p.evaluate('idx===2&&total===0&&claimed.size===0')
  for points in [2,3,4]:
   p.evaluate('v=>{start();hasKey=true;total=v}',points)
   pick(2)
   assert p.evaluate("hasKey")== (points<3)
   assert p.evaluate('[idx,total]')==[1 if points>=3 else 2,points+2]
 p.evaluate('play(true)')
 verify()
 p.evaluate('play(false)')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 verify()
 assert not errors,errors
 print('PASS')
