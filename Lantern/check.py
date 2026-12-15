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
 for width in (360,1366):
  p.set_viewport_size({'width':width,'height':800})
  assert p.evaluate('document.body.scrollWidth<=innerWidth')
  p.locator('#tabs button').first.click()
  assert p.locator('#props').is_visible()
  p.keyboard.press('Escape')
  assert p.locator('#props').is_visible()==(width>850)
 assert p.locator('#strip .thumb').count()==7
 p.keyboard.press('Tab')
 assert p.evaluate("getComputedStyle(document.activeElement).outlineStyle=='solid'")
 p.locator('#strip button').nth(2).click()
 p.locator('#quick button').nth(3).click()
 assert p.evaluate('playing&&idx===2') and not p.locator('#quick').is_visible()
 p.locator('#actions button').first.click();p.locator('#run').click()
 assert p.evaluate('!playing&&idx===2')
 p.evaluate('start()')
 p.select_option('#mode','pro')
 assert p.locator('#inspection').is_visible()
 before=p.evaluate('JSON.stringify(project)')
 p.select_option('#mode','simple');assert not p.locator('#guide').is_visible()
 p.select_option('#mode','guided');assert p.locator('#guide').is_visible()
 assert p.evaluate('JSON.stringify(project)')==before
 p.evaluate('openTab(1)')
 for key in p.evaluate("Object.keys(worlds)"):
  p.locator('[data-set="'+key+'"]').click()
  assert p.evaluate("current().world") == key
  assert p.locator('#sky svg,#sky canvas').count()>0
 assert p.locator('#sky canvas').count()==1
 assert p.locator('#hero').is_hidden()
 p.select_option('#castPicker','base-actor')
 p.locator('[data-pose=yaw]').fill('30')
 assert p.evaluate('current().yaw===30')
 p.wait_for_function('!!stage3')
 p.evaluate('current().cast=[{id:"cast1",name:"one",src:avatar,x:42,y:81,size:30},{id:"cast2",name:"two",src:avatar,x:70,y:81,size:30}];render()')
 assert p.locator('#cast details').count()==2
 p.locator('#cast details summary').first.click();p.locator('#cast details button').filter(has_text='حذف الممثل').first.click()
 assert p.evaluate('current().cast.length===1 && current().cast[0].id==="cast2"')
 p.wait_for_timeout(450)
 p.locator('#sky').screenshot(path='/tmp/lanternStage.png')
 p.evaluate('project=reference();persist();start();openTab(0)')
 p.evaluate("openTab(1)")
 p.locator('[data-set=city]').click()
 p.locator('#setParam').first.fill('73')
 shape=p.locator('#sky svg g').first.get_attribute('transform')
 p.reload()
 assert p.locator('#sky svg g').first.get_attribute('transform')==shape
 p.evaluate("project=reference();persist();start();openTab(0)")
 p.evaluate("openTab(1)")
 for name in ['room','street','space','sea','cave']:
  p.locator('[data-set='+name+']').click()
  before=p.locator('#sky').inner_html()
  p.locator('#setParam').first.fill('86')
  assert before!=p.locator('#sky').inner_html()
 p.evaluate("project=reference();persist();start();openTab(0)")
 p.evaluate("openTab(1)")
 p.locator('[data-set=blank]').click()
 p.locator('#artTools > summary').click()
 p.locator('[data-brush=rect]').click()
 box=p.locator('#painting').bounding_box()
 p.mouse.move(box['x']+10,box['y']+10);p.mouse.down()
 p.mouse.move(box['x']+180,box['y']+100,steps=5);p.mouse.up()
 assert p.evaluate('current().paths.length===1')
 p.reload()
 assert p.evaluate("document.getElementById('painting').getContext('2d').getImageData(50,50,1,1).data[3]===255")
 p.evaluate('openTab(1)');p.locator('#artTools > summary').click();p.locator('#undoArt').click()
 assert p.evaluate("!current().paths.length")
 p.evaluate('project=reference();persist();start();openTab(0)')
 p.evaluate('openTab(1)')
 p.locator('[data-set=room]').click();p.locator('#places summary').click()
 p.locator('#places input').fill('بيت نور');p.locator('#savePlace').click()
 p.locator('#strip button').nth(1).click()
 p.locator('#places summary').click()
 p.once('dialog',lambda d:d.accept())
 p.locator('.applyPlace').click()
 assert p.evaluate("current().world==='room' && current().name==='جسر الريح' && current().choices.length===2")
 p.locator('[data-set=sea]').click()
 assert p.evaluate("project.places[0].data.world==='room'")
 p.evaluate('project=reference();persist();start();openTab(0)')
 p.evaluate('openTab(1)')
 image=p.locator('[data-media=bg]')
 image.set_input_files('Theatre.png')
 p.wait_for_function("current().bg.startsWith('data:image/png')")
 p.select_option('#fit','1')
 assert p.locator('#bg').evaluate('el=>getComputedStyle(el).objectFit')=='contain'
 p.select_option('#fit','0')
 assert p.locator('#bg').evaluate('el=>getComputedStyle(el).objectFit')=='cover'
 old=p.evaluate('current().bg')
 image.set_input_files({'name':'bad.png','mimeType':'image/png','buffer':b'not-a-png'})
 p.wait_for_function("document.querySelector('#msg').textContent.includes('تالفة')")
 assert p.evaluate('current().bg')==old
 p.evaluate('project=reference();persist();start();openTab(0)')
 p.evaluate('openTab(1)')
 p.locator('#addLayer').set_input_files('Theatre.png')
 p.wait_for_selector('#sky .prop')
 assert p.locator('.prop + #hero').count()==1
 p.select_option('#layerSide','1')
 assert p.locator('#hero + .prop').count()==1
 p.evaluate('project=reference();persist();start();openTab(0)')
 p.evaluate("openTab(1);current().layers=['one','two'].map(id=>({id,src:avatar,name:id,x:50,y:70,size:20,front:1}));layerId='one';render()")
 p.click('#raise');assert p.evaluate("current().layers[1].id==='one'")
 assert p.locator('#raise').is_disabled()
 p.click('#layer-locked');assert p.locator('#raise').count()==0
 assert p.locator('[data-layer=one]').is_visible()
 p.click('#layer-hidden');assert not p.locator('[data-layer=one]').count()
 p.click('#layer-hidden');p.click('#layer-locked')
 p.select_option('#pivot','1')
 def foot():return p.locator('[data-layer=one]').evaluate('el=>el.getBoundingClientRect().bottom-el.parentNode.getBoundingClientRect().top')
 y=foot();p.locator('#propSize').fill('44');assert abs(foot()-y)<1
 p.click('#perspective')
 assert p.locator('[data-layer=one]').bounding_box()['height'] < p.locator('#sky').bounding_box()['height']*.4
 assert abs(foot()-y)<1
 p.click('#perspective')
 p.locator('#depth').fill('25');p.locator('#pan').fill('100')
 assert p.locator('[data-layer=one]').evaluate('el=>el.style.left')=='55%'
 p.locator('#opacity').fill('35')
 assert p.locator('[data-layer=one]').evaluate("el=>el.style.opacity")=='0.35'
 p.click('#propGroup summary')
 for cb in p.locator('#propGroup input').all():cb.check()
 pos=p.locator('[data-layer=one]').bounding_box()
 p.mouse.move(pos['x']+pos['width']*.65,pos['y']+pos['height']*.55)
 p.mouse.down();p.mouse.move(pos['x']+pos['width']*.65+40,pos['y']+pos['height']*.55+10);p.mouse.up()
 assert p.evaluate('current().layers.every(item=>item.x>50)&&current().layers[0].x===current().layers[1].x')
 p.click('#lower');assert p.evaluate("current().layers[0].id==='one'")
 p.evaluate('project=reference();persist();start();openTab(0)')
 def click(q,i=0):p.locator(q).nth(i).click()
 print(p.title(),p.locator('#strip button').count())
 for path,end in [([0,0,1],4),([1,1,1,0],6),([0,1,1,0],4),([1,1,1,1],6)]:
  p.evaluate('start()')
  for i in path:click('#actions button',i)
  assert p.evaluate('idx')==end
 p.evaluate('start()')
 for i in range(5):click('#tabs button',i)
 with p.expect_download() as d: p.get_by_text('تصدير القصة HTML',exact=True).click()
 exported=Path(d.value.path()).read_text()
 with p.expect_download() as d: p.get_by_text('حفظ المشروع JSON',exact=True).click()
 d.value.save_as('/tmp/lantern.json')
 p.on('dialog',lambda d:d.accept())
 p.set_input_files('#loadFile','/tmp/lantern.json')
 p.wait_for_timeout(220)
 click('#tabs button')
 p.fill('textarea','test')
 p.reload()
 assert p.input_value('textarea')=='test'
 p.set_viewport_size({'width':360,'height':800})
 p.goto('about:blank');p.set_content(exported)
 print(p.evaluate('[playing,document.body.scrollWidth]'))
 assert p.evaluate('playing&&document.body.scrollWidth<=360')
 for i in [0,0,0]:click('#actions button',i)
 assert p.evaluate('idx')==4
 def stagecheck():
  c=p.locator('#sky canvas').first
  c.scroll_into_view_if_needed()
  box=c.bounding_box()
  p.mouse.move(box['x']+box['width']*.77,box['y']+box['height']*.26)
  p.mouse.down();p.mouse.move(box['x']+box['width']*.56,box['y']+box['height']*.36,steps=3);p.mouse.up()
  assert abs(int(c.get_attribute('data-angle')))>10
  if p.locator("body.play:not(.controls)").count():p.click("#toggle")
  p.locator('#angles button').first.click()
  assert int(c.get_attribute('data-angle'))==0
  p.locator('#angles [aria-label="تقريب"]').click()
  assert float(c.get_attribute('data-distance'))<90
  p.locator('#angles button').first.click()
  # The phone-sized director panel can cover the actor. Drag on the actual stage.
  was_open=p.locator('body.play.controls').count()
  if was_open:p.click('#toggle')
  c.scroll_into_view_if_needed()
  p.wait_for_timeout(300)
  box=c.bounding_box()
  x=box['x']+box['width']*.5;y=box['y']+box['height']*.60
  assert c.evaluate('(node,pt)=>document.elementFromPoint(...pt)===node',[x,y])
  p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+box['width']*.09,y);p.mouse.up()
  if was_open:p.click('#toggle')
  assert p.evaluate('current().cast[0].x>55')
  assert int(c.get_attribute('data-angle'))==0
  for key,val in [('x',47.5),('y',82.3),('yaw',45),('lift',3),('size',32)]:
   p.locator('[data-pose='+key+']').fill(str(val))
   assert p.evaluate("key=>current().cast[0][key]",key)==val
  p.select_option('#castPicker','prop-4')
  p.locator('[data-pose=yaw]').fill('65')
  p.click('#visibility')
  assert p.evaluate('current().furniture[4].hidden&&current().furniture[4].yaw===65')
  p.click('#visibility')
  p.click('#lightPanel summary')
  p.locator('[data-light=power]').fill('65')
  assert p.evaluate('current().lighting.power===65')
  p.click('#lightKnobs button')
  assert p.evaluate('!current().lighting')
  p.click('#holdShot')
  p.locator('#angles button').nth(1).click()
  assert abs(int(c.get_attribute('data-angle')))>20
  p.click('#cameraBook summary')
  p.fill('#cameraName','جانب'+str(int(p.evaluate('playing'))))
  p.click('#addCamera')
  p.locator('#angles button').first.click()
  assert int(c.get_attribute('data-angle'))==0
  p.locator('#cameraList div button').first.click()
  assert abs(int(c.get_attribute('data-angle')))>20
  p.click('#undoShot')
  assert int(c.get_attribute('data-angle'))==0
  p.evaluate("Object.assign(current().cast[0],{x:50,y:81,yaw:0,lift:0,size:40});draw()")
 p.goto(url+'Studio.html')
 p.evaluate("current().world='stage';current().hide=true;current().cast=[{name:'Test',id:'test',x:50,y:81,size:40,src:'data:image/svg+xml;charset=utf-8,'+encodeURIComponent('<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"100\" height=\"200\"><rect width=\"100\" height=\"200\"/></svg>')}];render()")
 stagecheck()
 with p.expect_download() as demo:p.evaluate("exportStory()")
 demo.value.save_as('/tmp/testL.html')
 p.goto('about:blank')
 p.set_content(Path('/tmp/testL.html').read_text())
 assert p.evaluate('playing')
 stagecheck()
 p.goto(url+'Studio.html')
 p.evaluate("project=reference();current().world='sea';tab=1;render()")
 p.evaluate("openTab(1)");p.click('#spatial')
 assert p.locator('#sky canvas').get_attribute('data-world')=='sea'
 assert p.locator('#castPicker option').count()>2 and not p.locator('#castPicker option[value=prop-4]').count()
 p.locator('#angles button').nth(1).click()
 assert abs(int(p.locator('#sky canvas').get_attribute('data-angle')))>20
 p.locator('#angles button').first.click()
 p.wait_for_timeout(550)
 p.locator('#sky').screenshot(path='/tmp/sea36.png')
 p.evaluate('openTab(1)')
 p.evaluate("openTab(1)");p.click('#spatial')
 assert p.locator('#sky svg').count()==1
 assert not errors,errors
 print('PASS')
