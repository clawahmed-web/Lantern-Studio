"""Real eSpeak events and manual corrections rendered by the exported page."""
from check_narration import local_server,threading,sync_playwright,which,Path
def verify(p):
    assert p.evaluate("""()=>{
      const s=current(),phones=s.phones
      if(!phones.some(c=>c.form==='shut')||!phones.some(c=>c.form==='round')||!phones.some(c=>c.form==='rest'))return false
      if(!validPhones(phones,s.soundSeconds)||validPhones([{at:99,unit:'_',form:'open'}],.5))return false
      const cue=lipCue(s,.001)
      if(cue.form!=='wide')return false
      placeMouth(s,1,cue.form)
      const lip=$('lipOverlay'),wide=lip.offsetWidth
      placeMouth(s,1,'round')
      if(wide<=lip.offsetWidth)return false
      placeMouth(s,0,'open')
      return lip.dataset.form==='rest'&&lip.style.height==='1px'
    }""")
    p.evaluate('speak()')
    p.wait_for_function("audio.currentTime>0&&$('lipOverlay')")
    p.evaluate('stop()')
    assert not p.locator('#lipOverlay').count()

with local_server() as server,sync_playwright() as w:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    b=w.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
    p=b.new_page()
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://'+server.authority+'/')
    p.evaluate("current().text='مرحبًا يا يونس. كيف حالك؟';tab=2;render()")
    p.click('#localVoice summary');p.click('#makeVoice')
    p.wait_for_function('current().phones?.length>5',timeout=9000)
    p.check('#enableLip');p.click('#phoneTable summary')
    p.fill('#phoneTime','0');p.select_option('#phoneForm','wide');p.click('#phoneSave')
    p.click('#phonePreview')
    assert p.locator('#lipOverlay').get_attribute('data-form')=='wide'
    verify(p)
    with p.expect_download() as d:p.evaluate('exportStory()')
    html=Path(d.value.path()).read_text()
    assert 'function mouthTable' not in html
    server.shutdown()
    p.goto('about:blank');p.context.set_offline(True);p.set_content(html)
    verify(p)
    b.close()
    assert not errors,errors
print('PASS real Arabic phoneme timestamps, manual override, lip widths, silence, cleanup and offline replay')
