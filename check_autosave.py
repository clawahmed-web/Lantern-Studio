"""Rapid typing must not publish intermediate states or let slow writes win."""
import http.server
import threading
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

with http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  p=b.new_page()
  p.set_default_timeout(10000)
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
  p.evaluate("""()=>{
   window.writes=[]
   const save=Storage.prototype.setItem
   Storage.prototype.setItem=function(k,v){
    if(k==='lantern1')writes.push(JSON.parse(v))
    return save.call(this,k,v)
   }
   const input=document.querySelector('#editor textarea')
   for(let i=1;i<=20;i++){
    input.value='خطوة '+i
    input.dispatchEvent(new Event('input'))
   }
   if(writes.length||current().text!=='خطوة 20')throw Error('unbatched')
  }""")
  p.wait_for_function('writes.length===1')
  assert p.evaluate("writes[0].scenes[0].text==='خطوة 20'")
  # Force the previous media hash to finish after a newer plain edit.
  p.evaluate("""()=>{
   const hash=mediaDigest
   mediaDigest=async s=>{await new Promise(ok=>window.releaseHash=ok);return hash(s)}
   current().hero='data:image/png;base64,'+'A'.repeat(70000)
   project.name='stale';window.slow=persist()
   current().hero='';project.name='latest'
   scheduleSave()
  }""")
  p.wait_for_function("writes.length===2")
  p.evaluate('async()=>{releaseHash();await slow}')
  assert p.evaluate("writes.length===2&&JSON.parse(localStorage.lantern1).name==='latest'")
  # JSON and HTML must use the live edit even before the timer expires.
  for func in ['saveFile','exportStory']:
   with p.expect_download() as d:
    p.evaluate("""fn=>{
     const input=document.querySelector('#editor textarea')
     input.value=fn+' • آخر تعديل'
     input.dispatchEvent(new Event('input'))
     window[fn]()
    }""",func)
   raw=Path(d.value.path()).read_text()
   if func=='saveFile':
    assert json.loads(raw)['scenes'][0]['text']=='saveFile • آخر تعديل'
   else:
    audience=b.new_page()
    audience.on('pageerror',lambda e:errors.append(str(e)))
    audience.context.set_offline(True)
    audience.set_content(raw)
    assert audience.evaluate("playing&&current().text==='exportStory • آخر تعديل'&&saveTimer===null")
    audience.locator('#actions button').first.click()
    assert audience.evaluate('idx===1')
    audience.close()
  p.fill('#editor textarea','غلق مباشر')
  p.reload()
  assert p.input_value('#editor textarea')=='غلق مباشر'
  assert not errors,errors
  b.close()
  print('PASS autosave burst, race, pending exports and immediate reload')
 server.shutdown()
