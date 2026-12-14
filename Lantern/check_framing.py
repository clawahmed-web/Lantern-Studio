"""Full-width stage viewport, actor scale and persistent framing."""
from pathlib import Path
import sys, json
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1366,'height':768},reduced_motion='reduce')
 p.set_default_timeout(18000)
 p.context.set_offline(True)
 errors=[]
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.on('dialog',lambda d:d.accept())
 p.set_content(Path('Studio.html').read_text())
 p.click('#demoStage')
 p.wait_for_function('stage3?.drawCount()>0')
 def size():
  r=p.locator('#sky canvas').bounding_box()
  return round(r['width']),round(r['height'])
 full=size()
 assert full[0]>=1350 and full[1]>710,full
 assert p.evaluate("current().world==='stage'&&$('castScale').value==='118'")
 p.wait_for_timeout(650)
 if '--capture' in sys.argv:
  Path('previews').mkdir(exist_ok=True)
  p.screenshot(path='previews/Stage.png')
 p.click('#wideTools')
 assert p.is_visible('#director')
 old=p.evaluate('stage3.snapshot()')
 p.fill('#castScale','126')
 assert p.evaluate('stage3.snapshot()')==old
 assert p.evaluate('current().castScale===126&&current().size===40')
 p.locator('#angles button').nth(1).click()
 assert abs(int(p.locator('#sky canvas').get_attribute('data-angle')))>25
 p.keyboard.press('Escape')
 small=size()
 assert small[0]<full[0]*.78,small
 p.click('#wideToggle')
 p.locator('#wideDock button').nth(2).click()
 assert int(p.locator('#sky canvas').get_attribute('data-angle'))==0
 p.set_viewport_size({'width':844,'height':390})
 phone=size()
 assert phone[0]>=725 and phone[1]>=386,phone
 p.click('#leaveWide')
 p.set_viewport_size({'width':1366,'height':768})
 p.evaluate("""()=>{
  const s=current()
  s.cast=[{name:'actor',id:'actor',src:avatar,x:70,y:81,size:27,
   keys:[45,70].map(x=>({x,y:81,size:27,yaw:0,lift:0}))}]
  project.scenes=[s];idx=0;render()
 }""")
 with p.expect_download() as data:p.evaluate('saveFile()')
 scene=json.loads(Path(data.value.path()).read_text())['scenes'][0]
 assert scene['castScale']==126 and scene['cast'][0]['keys'][0]['size']==.27
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank');p.set_content(Path(d.value.path()).read_text())
 assert p.evaluate("playing&&$('castScale').value==='126'&&current().cast[0].keys[1].size===27")
 assert not p.locator('#wideDock,#wideToggle').count()
 assert size()[0]==full[0]
 p.click('#toggle')
 p.fill('#castScale','100')
 assert p.evaluate("current().castScale===100&&current().size===40&&fixed.scenes[0].castScale===126")
 p.select_option('#castPicker','base-actor')
 p.locator('[data-pose=x]').fill('53')
 assert p.evaluate('current().x===53')
 assert not errors,errors
 print('PASS editor',small,'wide',full,'landscape phone',phone,'export and keyframe sizes')
 b.close()
