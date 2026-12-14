"""Drive controlled animation intervals through real editor and player canvases."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1280,'height':1024}, reduced_motion='reduce')
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(20000)
 p.context.set_offline(True)
 p.set_content(Path('Studio.html').read_text())
 p.evaluate("Object.assign(current(),{world:'stage',motion:0}); render()")
 def check(viewer):
  if viewer:p.click('#toggle')
  p.wait_for_function('stage3?.drawCount()>0')
  p.click('#performancePanel summary')
  p.locator('#sky canvas').scroll_into_view_if_needed()
  p.wait_for_timeout(500)
  initial=p.evaluate('[JSON.stringify(project),stage3.snapshot(),stage3.canvas.clientWidth,stage3.canvas.clientHeight]')
  def dims():
   return p.evaluate('[stage3.canvas.width,stage3.canvas.height]')
  assert p.input_value('#qualityMode')=='auto' and dims()==[1440,768]
  for mode,width,height in [('eco',720,384),('high',1440,768),('auto',1440,768)]:
   p.select_option('#qualityMode',mode)
   p.wait_for_function('w=>stage3.canvas.width===w',arg=width)
   assert p.text_content('#renderResolution')==f'{width} × {height}'
   assert dims()==[width,height]
  p.wait_for_timeout(250)
  # Substitute only timestamps of pending animation callbacks, without sleeps
  # or extra redraws. Manual and initial redraws use the complete WebGL scene.
  # Skip rasterizing identical geometry in the synthetic time series.
  result=p.evaluate("""async()=>{
   const orig=window.requestAnimationFrame, widths=[]
   const gl=stage3.canvas.getContext('webgl2')
   const calls=['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced']
   let time=100,callback=null
   try{
    for(const k of calls)gl[k]=()=>{}
    window.requestAnimationFrame=fn=>{callback=fn;return 1}
    function frames(n,dt){
     for(let j=0;j<n;j++){
      stage3.preset('front')
      const fn=callback;callback=null;fn(time+=dt)
     }
     widths.push(stage3.canvas.width)
    }
    frames(8,60);frames(1,3000);frames(6,60);frames(4,60)
    frames(44,16);frames(1,16)
    $('qualityMode').value='high'
    $('qualityMode').dispatchEvent(new Event('change'))
    frames(15,80)
    return widths
   }finally{
    for(const k of calls)delete gl[k]
    window.requestAnimationFrame=orig
   }
  }""")
  assert result==[1440,1440,1440,1200,1200,1440,1440],result
  assert p.evaluate('[JSON.stringify(project),stage3.snapshot(),stage3.canvas.clientWidth,stage3.canvas.clientHeight]')==initial
  p.select_option('#qualityMode','eco')
  print('PASS', 'player' if viewer else 'editor', 'idle, drop/recover, manual, unchanged composition and project')
 check(False)
 with p.expect_download() as d:p.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 check(True)
 assert not errors,errors
 b.close()
