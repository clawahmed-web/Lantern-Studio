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
 p.locator('#cast details summary').first.click()
 p.locator('.recordPose').first.click()
 p.evaluate("current().cast[0].x=78;draw()")
 p.locator('.recordPose').first.click()
 p.locator('.recordPose').first.click()
 rows=p.locator('.poseRow')
 rows.first.get_by_text('تأخير').click()
 assert p.evaluate("current().cast[0].keys[1].x===50")
 rows.nth(1).get_by_text('تقديم').click()
 rows.nth(1).get_by_text('حذف الوضع').click()
 p.evaluate("current().cast[0].yaw=42")
 rows.last.get_by_text('تحديث').click()
 p.locator('.keyTime').first.select_option('2000')
 p.locator('.keyEase').first.select_option('smooth')
 def observe():
  p.evaluate("""()=>{window.steps=[];window.times=[];const f=stage3.frame;stage3.frame=(id,a)=>{steps.push(a.x);times.push(performance.now());f(id,a)}}""")
 def check():
  assert p.evaluate("current().cast[0].keys.length===2&&current().cast[0].keys[1].yaw===42")
  assert p.evaluate("current().cast[0].ease==='smooth'&&easeTrack('smooth',.25)===.15625&&easeTrack('in',.5)===.25&&easeTrack('out',.5)===.75&&easeTrack(null,.5)===.5")
  p.wait_for_function('steps.includes(78)')
  assert p.evaluate("current().cast[0].interval===2000&&times.at(-1)-times[0]>1200")
  assert p.evaluate("steps.some(x=>x>50&&x<78)&&current().cast[0].x===78")
 observe()
 p.locator('.previewTrack').first.click()
 check()
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 assert p.evaluate('current().cast.length===0')
 observe()
 p.click('#actions button')
 check()
 verify()
 assert not errors,errors
 print('PASS')
