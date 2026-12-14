import threading,http.server
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url="http://127.0.0.1:%d/"%server.server_port
from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(15000)
 p.goto(url+'Studio.html')
 import sys
 names=['cave','space','city','room','street']
 names.append("sea")
 world=sys.argv[1] if len(sys.argv)>1 else names[-2]
 p.evaluate("""names=>{
 project=reference()
 project.name='جولة في ستة عوالم'
 project.scenes=names.map((world,i)=>({...scene([['كهف البلور','الفضاء','المدينة','البيت','الشارع','تحت البحر'][i],'اسحب لتغيير زاوية الرؤية ثم انتقل للعالم التالي',0,[['التالي',0,(i+1)%names.length]]]),world,spatial:true,x:50,y:81,rig:2}))
 tab=1;render()
 }""",names)
 def inspect():
  if p.locator("body.play:not(.controls)").count():p.click("#toggle")
  p.evaluate('world=>{idx=project.scenes.findIndex(s=>s.world===world);render()}',world)
  assert p.locator('#sky canvas').get_attribute('data-built')=='true'
  p.select_option('#castPicker','prop-'+world+'-0')
  p.locator('[data-pose=yaw]').fill('27')
  assert p.evaluate("current()['items_'+current().world][0].yaw===27")
  p.click('#visibility')
  assert p.evaluate("current()['items_'+current().world][0].hidden")
  p.click('#visibility')
  p.locator('#angles button').nth(1).click()
  p.wait_for_timeout(450)
  p.locator('#sky').screenshot(path='/tmp/'+world+'-preview.png')
  p.locator('#angles button').first.click()
 inspect()
 p.evaluate("current()['items_'+current().world]=[];draw()")
 with p.expect_download() as d:p.evaluate('exportStory()')
 d.value.save_as('/tmp/Worlds.html')
 p.goto('about:blank');p.set_content(Path('/tmp/Worlds.html').read_text())
 Path("/tmp/Worlds.json").write_text(p.locator("#payload").text_content())
 for expected in names:
  assert p.evaluate("current().world")==expected
  p.click("#actions button")
 assert p.evaluate("current().world")==names[0]
 inspect()
 assert not errors,errors
 print('PASS',world)
