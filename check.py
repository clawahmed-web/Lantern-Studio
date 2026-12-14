import threading,http.server
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url="http://127.0.0.1:%d/"%server.server_port
from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page()
 p.on('pageerror',lambda e:print('ERR',e))
 p.set_default_timeout(1800)
 p.goto(url+'Studio.html')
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
 print('PASS')
