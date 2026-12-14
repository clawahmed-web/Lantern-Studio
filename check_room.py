from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(has_touch=True)
 p.set_default_timeout(6000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content(Path('Studio.html').read_text())
 p.evaluate('project=roomLesson();idx=total=tab=0;render()')
 def check(tap=False):
  p.locator('#roomGrid').scroll_into_view_if_needed()
  def rect(a,y,c,d):
   r=p.locator('#roomGrid').bounding_box()
   x1,y1=r['x']+a*r['width']/900,r['y']+y*r['height']/480
   x2,y2=r['x']+c*r['width']/900,r['y']+d*r['height']/480
   if tap:
    p.touchscreen.tap(x1,y1);p.touchscreen.tap(x2,y2)
   else:
    p.mouse.move(x1,y1);p.mouse.down();p.mouse.move(x2,y2,steps=4);p.mouse.up()
  submit=p.locator('#actions button').first
  rect(100,120,520,310)
  assert submit.is_disabled() and 'جرّب' in p.text_content('#roomStage')
  rect(60,375,840,455)
  assert 'الباب' in p.text_content('#roomStage')
  p.click('#roomUndo')
  assert 'الأرضية' in p.text_content('#roomStage')
  rect(840,455,60,375);rect(170,150,325,375)
  assert 'النافذة' in p.text_content('#roomStage') and submit.is_disabled()
  rect(530,155,740,285)
  assert submit.is_enabled()
  submit.click()
  assert p.evaluate('idx===1&&total===1')
  p.evaluate('start()')
 check()
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank');p.set_content(Path(d.value.path()).read_text())
 check(True)
 p.set_viewport_size(dict(width=390,height=810))
 check(True)
 assert not errors,errors
 print('PASS room')
