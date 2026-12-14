"""Real WebGL frames in the editor and in an offline exported player."""
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1280,'height':1024})
 p.set_default_timeout(15000)
 p.context.set_offline(True)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("""()=>{
  let a={id:'a',name:'نجم',src:avatar,x:45,y:80,yaw:0,lift:0,size:30}
  Object.assign(current(),{world:'stage',motion:0,cast:[a]});render()
 }""")
 def frames():
  return p.evaluate('stage3.drawCount()')
 def stable():
  p.evaluate("""async()=>{
   for(let i=0;i<4;i++)await new Promise(requestAnimationFrame)
  }""")
 def check(viewer):
  if viewer:p.click('#toggle')
  p.wait_for_function('stage3?.drawCount()>0')
  p.click('#performancePanel summary')
  p.locator('#sky canvas').scroll_into_view_if_needed()
  stable()
  p.evaluate("stage3.frame('a',current().cast[0])")
  stable()
  n=frames()
  assert p.locator('#renderCount').text_content()==str(n)
  p.evaluate("()=>{for(let i=0;i<80;i++)stage3.frame('a',{...current().cast[0]})}")
  stable()
  assert frames()==n
  if not viewer:
   p.fill('#editor textarea','تعديل نص فقط')
   assert p.locator('#dialog').text_content()=='تعديل نص فقط'
   stable()
   assert frames()==n
  p.evaluate("()=>{for(let i=0;i<60;i++)stage3.frame('a',{...current().cast[0],x:i+5})}")
  stable()
  assert frames()==n+1
  p.evaluate("stage3.preset('side')")
  stable()
  assert frames()>n+1
  n=frames()
  # Canvas removed from the page should do no work, even on dirty events.
  p.evaluate("()=>{stage3.canvas.remove();stage3.preset('top')}")
  stable()
  assert frames()==n
  p.evaluate("()=>{$('sky').prepend(stage3.canvas);stage3.preset('front')}")
  p.wait_for_function('n=>stage3.drawCount()>n',arg=n)
  stable()
  n=frames()
  stable()
  assert frames()==n
  print('PASS', 'player' if viewer else 'editor', 'idle 0, 80 identical poses 0, burst 1, camera and resumption OK')
 check(False)
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 assert p.evaluate("playing&&current().text==='تعديل نص فقط'")
 check(True)
 assert not errors,errors
 b.close()
