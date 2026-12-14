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
 p.set_default_timeout(6000)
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
 p.locator('[data-set=stage]').click()
 assert p.locator('#sky canvas').count()==1
 p.wait_for_timeout(1000)
 p.locator('#sky').screenshot(path='/tmp/lanternStage.png')
 p.evaluate('project=reference();persist();start();openTab(0)')
 p.evaluate("openTab(1)")
 p.locator('[data-set=city]').click()
 p.locator('#editor > label input[type=range]').first.fill('73')
 shape=p.locator('#sky svg g').first.get_attribute('transform')
 p.reload()
 assert p.locator('#sky svg g').first.get_attribute('transform')==shape
 p.evaluate("project=reference();persist();start();openTab(0)")
 p.evaluate("openTab(1)")
 for name in ['room','street','space','sea','cave']:
  p.locator('[data-set='+name+']').click()
  before=p.locator('#sky').inner_html()
  p.locator('#editor > label input[type=range]').first.fill('86')
  assert before!=p.locator('#sky').inner_html()
 p.evaluate("project=reference();persist();start();openTab(0)")
 p.evaluate("openTab(1)")
 p.locator('[data-set=blank]').click()
 p.locator('#artTools summary').click()
 p.locator('[data-brush=rect]').click()
 box=p.locator('#painting').bounding_box()
 p.mouse.move(box['x']+10,box['y']+10);p.mouse.down()
 p.mouse.move(box['x']+180,box['y']+100,steps=5);p.mouse.up()
 assert p.evaluate('current().paths.length===1')
 p.reload()
 assert p.evaluate("document.getElementById('painting').getContext('2d').getImageData(50,50,1,1).data[3]===255")
 p.evaluate('openTab(1)');p.locator('#artTools summary').click();p.locator('#undoArt').click()
 assert p.evaluate("!current().paths.length")
 p.evaluate('project=reference();persist();start();openTab(0)')
 def click(q,i=0):p.locator(q).nth(i).click()
 print(p.title(),p.locator('#strip button').count())
 for path,end in [([0,0,1],4),([1,1,1,0],6),([0,1,1,0],4),([1,1,1,1],6)]:
  p.evaluate('start()')
  for i in path:click('#actions button',i)
  assert p.evaluate('idx')==end
 p.evaluate('start()')
 for i in range(5):click('#tabs button',i)
 with p.expect_download() as d: click('#editor button',1)
 d.value.save_as('Story.html')
 with p.expect_download() as d: click('#editor button')
 d.value.save_as('/tmp/lantern.json')
 p.on('dialog',lambda d:d.accept())
 p.set_input_files('#loadFile','/tmp/lantern.json')
 p.wait_for_timeout(220)
 click('#tabs button')
 p.fill('textarea','test')
 p.reload()
 assert p.input_value('textarea')=='test'
 p.set_viewport_size({'width':360,'height':800})
 p.goto(url+'Story.html')
 print(p.evaluate('[playing,document.body.scrollWidth]'))
 assert p.evaluate('playing&&document.body.scrollWidth<=360')
 for i in [0,0,0]:click('#actions button',i)
 assert p.evaluate('idx')==4
 assert not errors,errors
 print('PASS')
