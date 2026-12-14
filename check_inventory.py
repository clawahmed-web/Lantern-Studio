from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 p.set_default_timeout(5000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("project=reference();idx=total=0;tab=3;project.scenes=[scene(['A','',0,[['collect',0,0],['leave',0,1]]]),scene(['B','',0,[['cross',2,2,2,0]]]),scene(['C'])];render()")
 for i,mode in enumerate(['take','use']):
  p.evaluate('i=>{idx=i;render()}',i)
  p.locator('.toolName').first.fill('بوصلة')
  p.locator('.toolAction').first.select_option(mode)
 p.evaluate('tab=4;render()')
 p.click('#branchMap summary')
 assert p.locator('.branchNode').count()==3
 assert 'A' in p.locator('[data-path="بديل"]').inner_text()
 p.click('[data-path="نجاح"]')
 assert p.evaluate('idx===2&&total===0&&!bag.size')
 def pick(i):
  p.locator('#actions button').nth(i).click()
 def verify():
  pick(1);pick(0)
  assert p.evaluate('idx===1&&total===0')
  p.evaluate('start()')
  pick(0);pick(1)
  p.evaluate('total=-1')
  pick(0)
  assert p.evaluate('idx===0&&total===1&&bag.size===1')
  p.evaluate('start()')
  pick(0);pick(0);pick(1)
  assert p.evaluate("bag.size===1&&bag.has('بوصلة')") and p.locator('#bag').is_visible()
  pick(0)
  assert p.evaluate('idx===2&&total===2&&!bag.size')
  p.evaluate('start()')
  pick(0)
  p.evaluate('start()')
  assert p.evaluate('!bag.size')
 p.evaluate('play(true)')
 verify()
 p.evaluate('play(false)')
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 verify()
 assert not errors,errors
 print('PASS')
