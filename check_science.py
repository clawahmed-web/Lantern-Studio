from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
def capture(p,name):
 if '--capture' in sys.argv:
  Path('previews').mkdir(exist_ok=True)
  p.screenshot(path='previews/'+name+'.png')
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1050,'height':716},reduced_motion='reduce')
 p.context.set_offline(True)
 p.set_default_timeout(8000)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 def picture(q):
  q.wait_for_function("!!$('bg')&&$('bg').complete&&$('bg').naturalWidth===900")
 def branch(q,seq):
  for i in seq:q.locator('#actions button').nth(i).click()
 for item in ['ohm','precipitation']:
  p.goto('about:blank');p.set_content(Path('Studio.html').read_text())
  p.click('#openExamples');p.click('[data-example='+item+']')
  f=p.locator('#practiceModal iframe').element_handle().content_frame()
  f.wait_for_selector('#actions button')
  f.click('#run')
  assert f.evaluate('!playing&&!!practice')
  if item=='precipitation':
   picture(f);branch(f,[1,0,0,1,0,0]);assert f.evaluate('idx===3&&total===2')
  else:
   f.fill('#ohmV','12');assert f.text_content('#ohmAmp')=='2 A'
  with p.expect_download() as d:f.evaluate('exportStory()')
  html=Path(d.value.path()).read_text()
  p.click('#exitPractice')
  assert p.evaluate("project.name===reference().name")
  p.goto('about:blank');p.set_content(html)
  assert p.evaluate('playing&&fixed&&!practice')
  if item=='ohm':
   p.fill('#ohmV','12')
   assert p.text_content('#ohmReadout')=='12 V / 6 Ω = 2 A'
   p.locator('#ohmV').blur()
   capture(p,'Physics')
   branch(p,[0,0]);assert p.evaluate('idx===2&&total===2')
  else:
   picture(p);capture(p,'Chemistry-before')
   branch(p,[0]);picture(p);capture(p,'Chemistry')
   branch(p,[1,0,0]);assert p.evaluate('idx===3&&total===2')
   p.set_viewport_size({'width':390,'height':810})
   p.evaluate('start()');branch(p,[1,0,0,0]);picture(p)
   assert p.evaluate('idx===3&&total===2')
  assert not errors,errors
  print('PASS',item,'editor, offline export, choices and original project isolation')
 b.close()
