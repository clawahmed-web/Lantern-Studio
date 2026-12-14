"""Test browser-local recovery, corruption handling and export isolation."""
import http.server
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

with http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  p=b.new_page()
  p.set_default_timeout(12000)
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
  p.evaluate("""async()=>{
   for(const text of ['A','B','C','D','D']){
    current().text='VERS-'+text
    persist()
   }
   await recoveryQueue
  }""")
  assert p.evaluate("async()=> (await readVersions()).map(r=>JSON.parse(r.raw).scenes[0].text)")==['VERS-D','VERS-C','VERS-B']
  p.reload()
  assert p.evaluate("current().text==='VERS-D'")
  p.evaluate("""()=>recoveryTransaction('readwrite',store=>{
   const last=store.openCursor(null,'prev')
   last.onsuccess=()=>{
    const c=last.result,row=c.value
    row.raw=row.raw.replace('VERS-D','MISMATCH')
    c.update(row)
   }
  })""")
  p.evaluate('openTab(4)')
  p.click('#recovery summary')
  p.click('#checkRecovery')
  p.wait_for_selector('#recoveryList .restoreVersion')
  assert p.locator('#recoveryList .restoreVersion').count()==2
  assert 'تخطّي' in p.locator('#recoveryList').inner_text()
  p.once('dialog',lambda d:d.dismiss())
  p.locator('.restoreVersion').first.click()
  assert p.evaluate("current().text==='VERS-D'")
  p.once('dialog',lambda d:d.accept())
  p.locator('.restoreVersion').first.click()
  p.wait_for_function("current().text==='VERS-C'")
  p.evaluate('()=>recoveryQueue')
  p.reload()
  assert p.evaluate("current().text==='VERS-C'")
  with p.expect_download() as d:p.evaluate('exportStory()')
  raw=Path(d.value.path()).read_text()
  for text in ['MISMATCH','VERS-D','VERS-B']:
   assert text not in raw
  p.evaluate('openTab(1)')
  p.set_input_files('[data-media=bg]','Theatre.png')
  p.wait_for_function("!!current().bg&&$('msg').textContent.includes('محفوظ على الجهاز')")
  p.evaluate('()=>recoveryQueue')
  assert p.evaluate("async()=> (await verifyVersion((await readVersions())[0])).scenes[0].bg===current().bg")
  # Neither a missing image nor an invalid local autosave can replace valid history.
  p.evaluate("""async()=>{
   await mediaTransaction('readwrite',s=>s.clear())
   localStorage.lantern1='unreadable'
  }""")
  p.reload()
  p.evaluate('openTab(4)')
  p.click('#recovery summary')
  p.click('#checkRecovery')
  p.wait_for_selector('.restoreVersion')
  p.once('dialog',lambda d:d.accept())
  p.locator('.restoreVersion').first.click()
  p.wait_for_function("current().text==='VERS-C'&&!current().bg")
  assert p.evaluate("protectLocal&&localStorage.lantern1==='unreadable'")
  p.goto('about:blank')
  p.context.set_offline(True)
  p.set_content(raw)
  assert p.evaluate("playing&&current().text==='VERS-C'&&!$('recovery')")
  p.locator('#actions button').first.click()
  assert p.evaluate('idx===1')
  assert not errors,errors
  print('PASS recovery dates, retention, corruption, media, cancel/restore, offline isolation')
  b.close()
 server.shutdown()
