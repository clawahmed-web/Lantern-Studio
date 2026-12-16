from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright
cases={
 'city':[([2],4,0),([0,0,0,0,2],4,1),([0,0,1,0,2],3,2),([1,0,0,0,2],3,2)],
 'space':[([0],1,0),([2],3,0),([0,0,1],2,1),([1],2,1)],
 'sea':[([0,0,0],4,2),([0,1,0],5,0),([0,0,1],5,0)],
 'cave':[([1],2,0),([0,1,1],2,0),([0,0,0,0,1],3,1),([0,0,1],3,1)],
}
def routes(view,key):
 for path,scene,points in cases[key]:
  view.evaluate('start()')
  for i in path:
   view.evaluate("i=>$('actions').querySelectorAll('button')[i].click()",i)
  assert view.evaluate('[idx,total]')==[scene,points],(key,path)
  if key=='cave':
   assert view.evaluate('!bag.size')
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(12000)
 for key in (sys.argv[1:] or list(cases)):
  p.goto('about:blank')
  p.set_content(Path('Studio.html').read_text())
  p.evaluate("project.name='PRIVATE-EXAMPLE'")
  p.click('#openExamples')
  p.click('[data-example='+key+']')
  f=p.locator('#practiceModal iframe').element_handle().content_frame()
  f.wait_for_selector('#sky canvas')
  assert f.evaluate('playing&&auditStory(project.scenes).broken.length===0')
  routes(f,key)
  f.click('#run')
  assert f.evaluate('!playing')
  with p.expect_download() as data:f.evaluate('saveFile()')
  saved=Path(data.value.path()).read_text()
  assert 'PRIVATE-EXAMPLE' not in saved
  assert len(json.loads(saved)['scenes'])>=4
  with p.expect_download() as d:f.evaluate('exportStory()')
  exported=Path(d.value.path()).read_text()
  assert 'PRIVATE-EXAMPLE' not in exported
  p.click('#exitPractice')
  assert p.evaluate("project.name==='PRIVATE-EXAMPLE'")
  p.goto('about:blank')
  p.set_content(exported)
  assert p.evaluate('playing&&fixed&&!practice')
  routes(p,key)
  assert not errors,errors
  print('PASS',key)
