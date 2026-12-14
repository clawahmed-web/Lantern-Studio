from pathlib import Path
import json,threading,http.server
from playwright.sync_api import sync_playwright
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 p.set_default_timeout(7000)
 errors=[];messages=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 def handle(d):
  messages.append((d.type,d.message))
  d.accept()
 p.on('dialog',handle)
 p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
 def load(data,kind='confirm'):
  with p.expect_event('dialog'):
   p.set_input_files('#loadFile',dict(name='test.json',mimeType='application/json',buffer=json.dumps(data).encode()))
  assert messages[-1][0]==kind,messages
 def save():
  with p.expect_download() as d:p.evaluate('saveFile()')
  return json.loads(Path(d.value.path()).read_text())
 old=p.evaluate("()=>{let x=reference();x.name='legacy';return x}")
 art=p.evaluate('avatar')
 pose=dict(x=77.125,y=88,size=40,yaw=-48,lift=2)
 layer=dict(id='cloud',name='layer',src=art,x=1,y=50,size=10,front=0)
 old['scenes'][0].update(cast=[dict(id='fish',name='fish',src=art,keys=[pose],**pose)],
                          layers=[layer],zones=[None,dict(x=0,y=5,w=50,h=60)])
 old['places']=[dict(name='night',data=dict(theme=0,bg='',layers=[layer]))]
 load(dict(old,schemaVersion=1))
 load(old)
 p.wait_for_function("project.name==='legacy'")
 version=p.evaluate('SCHEMA_VERSION')
 data=save()
 assert data['schemaVersion']==version
 first=data['scenes'][0]
 assert [first[k] for k in ('x','y','size')]==[.35,.88,.36]
 assert first['cast'][0]['keys'][0]['x']==.77125 and first['cast'][0]['x']==.77125
 assert first['layers'][0]['x']==.01 and data['places'][0]['data']['layers'][0]['x']==.01
 assert first['zones']==[None,dict(x=0,y=.05,w=.5,h=.6)]
 def placed():
  assert p.locator('#hero').evaluate('el=>el.style.left')=='35%'
  assert p.evaluate('current().cast[0].keys[0].x===77.125&&current().layers[0].x===1&&current().zones[1].w===50')
 placed()
 for bad in [35,-1,None,'0.35',1.01]:
  load(dict(data,scenes=[dict(first,x=bad)]+data['scenes'][1:]),'alert')
  placed()
 future=dict(data,schemaVersion=9000,name='future')
 load(future,'alert')
 assert 'أحدث' in messages[-1][1]
 for v in ['1',0,-1,1.1,None]:load(dict(data,schemaVersion=v),'alert')
 assert p.evaluate("project.name==='legacy'&&JSON.parse(localStorage.lantern1).name==='legacy'")
 load(data)
 assert save()==data
 p.reload()
 assert save()==data
 placed()
 with p.expect_download() as d:p.evaluate('exportStory()')
 exported=Path(d.value.path()).read_text()
 p.evaluate('v=>localStorage.lantern1=JSON.stringify(v)',future)
 p.reload()
 assert p.evaluate('()=>{persist();return protectLocal&&JSON.parse(localStorage.lantern1).name==="future"}')
 p.goto('about:blank')
 p.context.set_offline(True)
 p.set_content(exported)
 assert p.evaluate('playing&&fixed.schemaVersion===SCHEMA_VERSION')
 placed()
 for i in [0,0,1]:p.locator('#actions button').nth(i).click()
 assert p.evaluate('idx===4&&total===3')
 assert not errors,errors
 print('PASS format',version)
server.shutdown()
