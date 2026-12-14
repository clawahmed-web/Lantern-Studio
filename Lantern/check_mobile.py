import threading,http.server
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path.cwd()
html=Path('Studio.html').read_text().replace('id="payload">null','id="payload">'+Path('Worlds.json').read_text())
Path('Tour.html').write_text(html)
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 for mode in ['static','fallback','3d']:
  p=b.new_page(viewport=dict(width=390,height=810),has_touch=True,java_script_enabled=mode!='static')
  p.set_default_timeout(6000)
  if mode=='fallback':p.add_init_script("HTMLCanvasElement.prototype.getContext=new Proxy(HTMLCanvasElement.prototype.getContext,{apply(f,t,a){return a[0].startsWith('webgl')?null:f.apply(t,a)}})")
  p.goto('http://127.0.0.1:%s/Tour.html'%server.server_port)
  p.locator({'static':'#boot','fallback':'#sky svg','3d':'#sky canvas'}[mode]).first.wait_for()
  print(mode,'OK')
 if mode=='3d':
  p.tap('#toggle')
  assert p.locator('#castPicker').is_visible()
  p.tap('#toggle')
  p.tap('#actions button')
  assert p.evaluate("current().world")=='space'
  p.set_viewport_size(dict(width=810,height=390))
  p.wait_for_timeout(450)
  p.screenshot(path='/tmp/mobile.png')
  p.tap('#clean')
  assert not p.locator('#actions').is_visible()
  p.tap('#clean')
  assert p.locator('#actions').is_visible()
