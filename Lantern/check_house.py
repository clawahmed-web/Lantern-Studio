"""Theatre regression: preserve furniture slots, inspect old views and pick an actual chair."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1200,'height':680},reduced_motion='reduce')
 p.set_default_timeout(20000)
 p.context.set_offline(True)
 errors=[]
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.on('dialog',lambda d:d.accept())
 p.set_content(Path('Studio.html').read_text())
 def capture(label):
  p.wait_for_timeout(350)
  if '--capture' in sys.argv:p.screenshot(path='previews/'+label+'.png')
 def angle():
  return int(p.locator('#sky canvas').get_attribute('data-angle'))
 p.click('#demoStage')
 p.wait_for_function('stage3?.drawCount()>0')
 assert p.evaluate("current().furniture.length===8&&!current().furniture[5].hidden")
 p.click('#wideHall')
 assert float(p.locator('#sky canvas').get_attribute('data-distance'))==128
 capture('Audience')
 p.click('#wideSide')
 assert angle()==30
 capture('Side')
 p.click('#wideChair')
 capture('Chair')
 assert p.evaluate('Math.abs(stage3.snapshot().target[0]-11.05)<0.01')
 old=p.evaluate('current().furniture[5].x')
 p.mouse.move(600,340)
 p.mouse.down()
 p.mouse.move(693,361,steps=4)
 p.mouse.up()
 assert p.input_value('#castPicker')=='prop-5',p.input_value('#castPicker')
 assert p.evaluate('current().furniture[5].x')!=old
 p.click('#wideTools')
 p.fill('[data-pose=yaw]','48')
 p.fill('[data-pose=lift]','1')
 p.click('#visibility')
 assert p.evaluate('current().furniture[5].hidden') and 'إظهار' in p.text_content('#chairView')
 p.click('#chairView')
 assert p.evaluate('!current().furniture[5].hidden')
 p.select_option('#castPicker','prop-6')
 p.fill('[data-pose=size]','62')
 p.keyboard.press('Escape')
 p.evaluate('project.scenes=[current()];idx=0;render()')
 with p.expect_download() as d:p.evaluate('saveFile()')
 data=json.loads(Path(d.value.path()).read_text())['scenes'][0]['furniture']
 assert data[5]['yaw']==48 and data[5]['lift']==1 and data[6]['size']==62
 with p.expect_download() as d:p.evaluate('exportStory()')
 player=Path(d.value.path()).read_text()
 p.evaluate("""()=>{
  current().furniture=[{x:24},{},{},{},{hidden:true}];render()
 }""")
 assert p.evaluate('current().furniture[0].x===24&&current().furniture.slice(4).every(x=>x.hidden)')
 p.goto('about:blank');p.set_content(player)
 p.wait_for_function('playing&&stage3?.drawCount()>0')
 assert p.evaluate('current().furniture[5].yaw===48&&current().furniture[6].size===62')
 p.set_viewport_size({'width':844,'height':390})
 p.click('#playChair')
 assert abs(angle()-87)<2
 p.click('#clean')
 assert not p.is_visible('#playViews')
 p.click('#clean')
 p.set_viewport_size({'width':390,'height':844})
 p.locator('#playViews button').nth(2).click()
 assert angle()==30
 p.set_viewport_size({'width':1200,'height':680})
 p.click('#toggle')
 p.click('#chairView')
 assert abs(angle()-87)<2,angle()
 p.select_option('#castPicker','prop-5')
 p.fill('[data-pose=yaw]','-16')
 assert p.evaluate('current().furniture[5].yaw===-16&&fixed.scenes[0].furniture[5].yaw===48')
 p.locator('#angles button[data-house]').first.click()
 assert float(p.locator('#sky canvas').get_attribute('data-distance'))==128
 assert not errors,errors
 b.close()
 print('PASS auditorium, side, chair mesh drag, rotation, hide/show, desk, legacy props, JSON and offline export')
