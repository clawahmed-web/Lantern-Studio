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
 p.evaluate("project=reference();Object.assign(current(),{world:'sea',spatial:true,x:50,y:81,rig:2});tab=1;render()")
 def inspect(world,attr):
  if p.locator("body.play:not(.controls)").count():p.click("#toggle")
  canvas=p.locator('#sky canvas').first
  assert canvas.get_attribute('data-world')==world
  assert canvas.get_attribute('data-'+attr)=='true'
  p.locator('#angles button').nth(1).click()
  assert abs(int(canvas.get_attribute('data-angle')))>20
  p.wait_for_timeout(400)
  p.locator('#sky').screenshot(path='/tmp/'+world+'-angle.png')
  p.locator('#angles button').first.click()
 inspect('sea','reef')
 p.select_option('#castPicker','prop-fish-1')
 p.locator('[data-pose=x]').fill('42')
 assert p.evaluate('current().fish[1].x===42')
 p.locator('#visibility').click()
 assert p.evaluate('current().fish[1].hidden')
 p.locator('#visibility').click()
 p.evaluate('draw()')
 assert p.evaluate('current().fish[1].x===42 && !current().fish[1].hidden')
 p.evaluate("current().world='stage';draw()")
 assert p.locator('#sky canvas').first.get_attribute('data-reef')=='false'
 p.evaluate("current().world='sea';draw()")
 with p.expect_download() as d:p.evaluate("exportStory()")
 d.value.save_as('/tmp/Sea-Interactive.html')
 p.goto('about:blank')
 p.set_content(Path('/tmp/Sea-Interactive.html').read_text())
 inspect('sea','reef')
 p.select_option('#castPicker','prop-fish-1')
 p.locator('[data-pose=x]').fill('42')
 assert p.evaluate('current().fish[1].x===42')
 p.locator('#visibility').click()
 assert p.evaluate('current().fish[1].hidden')
 p.locator('#visibility').click()
 p.evaluate('draw()')
 assert p.evaluate('current().fish[1].x===42 && !current().fish[1].hidden')
 assert not errors,errors
 print('PASS')
