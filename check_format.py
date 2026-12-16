from pathlib import Path
from test_download import read_download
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
  return json.loads(read_download(d.value).decode('utf-8'))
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
 # v2 still has integer destinations. Names may legitimately be repeated.
 legacy2=json.loads(json.dumps(data))
 legacy2['schemaVersion']=2
 for i,s in enumerate(legacy2['scenes']):
  del s['sceneId']
  s['choices']=old['scenes'][i]['choices']
 load(legacy2)
 assert p.evaluate("current().choices[0][2]===1&&current().x===35")
 load(data)
 # Exhaustively exercise teaching presets plus one old 3D project.
 p.evaluate("""raw=>{
  const all=[readProject(raw),...examples.map(entry=>entry[1]()),...course.map((_,i)=>buildExercise(i))]
  for(const x of all)readProject(JSON.stringify(encodeProject(x)))
 }""",Path('Worlds.json').read_text())
 def check_invalid():
  invalid=[
   dict(clipFrom=2,clipTo=1,soundSeconds=3),dict(clipTo=4,soundSeconds=3),dict(soundSeconds='3'),
   dict(syncAudio=1),dict(voiceVolume=101),dict(lipX=-1),dict(lines=[dict(speaker='a',text=1)]),
   dict(camera=dict(eye=[1,2],target=[0,0,0])),dict(lighting=dict(gel='blue')),dict(lighting=dict(power=181)),
   dict(layers=first['layers']*2),dict(layers=[dict(first['layers'][0],opacity=-1)]),dict(cast=first['cast']*2),
   dict(cast=[dict(first['cast'][0],keys=[dict(first['cast'][0]['keys'][0],yaw=190)])]),
   dict(paths=[dict(color='#ffb260',w=6,kind='line',points=[[0,0],[0,481]])]),
   dict(blend=44),dict(once=[1]),dict(heroChoice=2),dict(choiceDefault=-2),dict(lockedRoute=[False]*3),
   dict(winFx='bell'),dict(failFx=['unknown']),dict(keyModes=['take']),dict(choiceTime=42),dict(pan=-1)]
  assert p.evaluate("""([data,invalid])=>invalid.every(fields=>{
   const x=structuredClone(data)
   Object.assign(x.scenes[0],fields)
   try{readProject(JSON.stringify(x));return false}catch(e){return e instanceof RangeError&&e.message.includes('المشهد 1')}
  })""",[data,invalid])
  before=p.evaluate('localStorage.lantern1')
  load(dict(data,scenes=[dict(first,clipFrom=2,clipTo=1,soundSeconds=3)]+data['scenes'][1:]),'alert')
  assert 'الصوت' in messages[-1][1] and p.evaluate('localStorage.lantern1')==before
  assert save()==data
  assert p.evaluate("""()=>{try{readProject(JSON.stringify(encodeProject(project)).replace('"x":0.35','"x":1e999'));return false}catch{return true}}""")
 check_invalid()
 ids=[s['sceneId'] for s in data['scenes']]
 assert len(set(ids))==len(ids) and first['choices'][0][2]==ids[1]
 assert data['scenes'][3]['choices'][0][2:]==[ids[4],3,ids[5]]
 for bad in [None,ids[1],'',42]:
  load(dict(data,scenes=[dict(first,sceneId=bad)]+data['scenes'][1:]),'alert')
 dangling=json.loads(json.dumps(data))
 dangling['scenes'][3]['choices'][0][4]='deleted'
 load(dangling,'alert')
 assert save()==data
 p.locator('#strip button').nth(1).click()
 p.click('#sceneLater')
 assert p.evaluate("idx===2&&current().name==='جسر الريح'&&project.scenes[0].choices[0][2]===2")
 p.get_by_role('button',name='نسخ المشهد',exact=True).click()
 assert p.evaluate("current().sceneId!==project.scenes[2].sceneId&&new Set(project.scenes.map(x=>x.sceneId)).size===8")
 p.locator('#strip button').nth(5).click()
 p.click('#sceneEarlier')
 assert p.evaluate('project.scenes[3].choices[0][4]===4&&project.scenes[3].choices[0][2]===5')
 moved=save()
 assert moved['scenes'][3]['choices']==data['scenes'][3]['choices']
 # Reorder an external file without updating any links.
 moved['scenes'][4],moved['scenes'][5]=moved['scenes'][5],moved['scenes'][4]
 load(moved)
 p.reload()
 assert save()==moved and p.locator('#sceneEarlier').is_disabled()
 assert p.evaluate('project.scenes[3].choices[0][4]===5&&project.scenes[3].choices[0][2]===4')
 with p.expect_download() as d:p.evaluate('exportStory()')
 exported=read_download(d.value).decode('utf-8')
 p.evaluate('v=>localStorage.lantern1=JSON.stringify(v)',future)
 p.reload()
 assert p.evaluate('()=>{persist();return protectLocal&&JSON.parse(localStorage.lantern1).name==="future"}')
 p.goto('about:blank')
 p.context.set_offline(True)
 p.set_content(exported)
 assert p.evaluate('playing&&fixed.schemaVersion===SCHEMA_VERSION')
 placed()
 p.locator('#actions button').first.click()
 assert p.evaluate("idx===2&&current().name==='جسر الريح'")
 p.evaluate('start()')
 for i in [1,1,0]:p.locator('#actions button').nth(i).click()
 assert p.evaluate("idx===5&&current().name==='الحارس الأخير'")
 p.evaluate('start()')
 for i in [0,0,1]:p.locator('#actions button').nth(i).click()
 assert p.evaluate('idx===4&&total===3')
 # Corrupt embedded data should stop playback before any decisions appear.
 p.goto('about:blank')
 corrupted=exported.replace('"motion":1','"motion":500',1)
 assert corrupted!=exported
 p.set_content(corrupted)
 assert p.evaluate("!playing&&protectLocal&&$('sky').textContent.includes('المشهد 1')")
 assert not errors,errors
 print('PASS format',version)
server.shutdown()
