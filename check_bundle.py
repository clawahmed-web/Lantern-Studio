"""Exercise the portable package using fully separate browser storage."""
import http.server,json,threading
from pathlib import Path
from test_download import read_download
from copy import deepcopy
from playwright.sync_api import sync_playwright
with http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 url='http://127.0.0.1:%d/Studio.html'%server.server_port
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  errors=[];messages=[]
  def page():
   p=b.new_page()
   p.set_default_timeout(12000)
   p.on('pageerror',lambda e:errors.append(str(e)))
   def answer(d):
    messages.append((d.type,d.message));d.accept()
   p.on('dialog',answer)
   p.goto(url)
   p.context.set_offline(True)
   return p
  author=page()
  author.evaluate("""()=>{
   project.name='قصة متنقلة'
   const music=practiceTone(440)
   Object.assign(current(),{hero:avatar,bg:avatar,music,sound:music,soundSeconds:4})
   project.scenes[1].cast=[{name:'bot',id:'bot',src:avatar,obj:courseRobot,x:40,y:82,size:30}]
   project.places=[{name:'home',data:{bg:avatar,theme:2,layers:[{id:'prop',name:'prop',front:1,src:avatar,x:21,y:55,size:16}]}}]
   tab=4;render()
  }""")
  with author.expect_download() as d:author.click('#saveBundle')
  assert d.value.suggested_filename=='Project.lantern'
  bundle=json.loads(read_download(d.value).decode('utf-8'))
  assert len(bundle['manifest'])==len(bundle['files'])==3
  assert all(row['path'] in bundle['files'] for row in bundle['manifest'])
  assert 'localHash' not in json.dumps(bundle)
  p=page()
  p.evaluate("project.name='لا تستبدل';persist()")
  def load(data,kind):
   with p.expect_event('dialog'):
    p.set_input_files('#loadFile',dict(name='story.lantern',mimeType='application/json',buffer=json.dumps(data).encode()))
   assert messages[-1][0]==kind,messages
   if kind=='alert':
    assert p.evaluate("project.name==='لا تستبدل'&&JSON.parse(localStorage.lantern1).name==='لا تستبدل'")
  photo=bundle['project']['scenes'][0]['bg']['file']
  bad=deepcopy(bundle);del bad['files'][photo];load(bad,'alert')
  bad=deepcopy(bundle);bad['files'][photo]+='a';load(bad,'alert')
  bad=deepcopy(bundle);bad['project']['scenes'][0]['text']='changed';load(bad,'alert')
  bad=deepcopy(bundle);bad['manifest'][1]=bad['manifest'][0];load(bad,'alert')
  load(dict(bundle,version=5),'alert')
  load(bundle,'confirm')
  p.wait_for_function("project.name==='قصة متنقلة'&&$('bg').naturalWidth>0")
  assert p.evaluate("project.places[0].data.layers[0].src===avatar&&project.scenes[1].cast[0].obj===courseRobot")
  with p.expect_download() as out:p.evaluate('exportStory()')
  raw=read_download(out.value).decode('utf-8')
  assert 'قصة متنقلة' in raw
  screen=b.new_page()
  screen.on('pageerror',lambda e:errors.append(str(e)))
  screen.context.set_offline(True)
  screen.set_content(raw)
  screen.wait_for_function("playing&&$('bg').naturalWidth>0&&current().sound===practiceTone(440)")
  screen.locator('#actions button').first.click()
  assert screen.evaluate("idx===1&&current().cast[0].obj===courseRobot&&!project.places")
  assert not errors,errors
  print('PASS .lantern independent media, rejection of missing/changed entries and offline export')
  b.close()
 server.shutdown()
