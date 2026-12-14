"""Check local media deduplication, portable exports and missing-media recovery."""
import base64
import http.server
import json
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright


def records(page, clear=False):
    return page.evaluate("""clear=>new Promise((resolve,reject)=>{
      const open=indexedDB.open('lantern-assets')
      open.onerror=()=>reject(open.error)
      open.onsuccess=()=>{
        const db=open.result
        const tx=db.transaction('media', clear?'readwrite':'readonly')
        const store=tx.objectStore('media')
        const count=store.count()
        if(clear)store.clear()
        tx.oncomplete=()=>{db.close();resolve(count.result)}
        tx.onabort=()=>{db.close();reject(tx.error)}
      }
    })""", clear)


def loaded(page, places=True):
    page.wait_for_function("project.name==='asset-test'&&$('bg')?.naturalWidth>0&&$('hero')?.naturalWidth>0")
    assert page.evaluate("""()=>{
      const s=current(),src=s.bg
      return project.scenes.every(x=>x.bg===src&&x.hero===src)&&
        s.layers[0].src===src&&s.cast[0].src===src&&$('bg').src===src&&$('hero').src===src
    }""")
    if places:
        assert page.evaluate("project.places[0].data.bg===current().bg&&project.places[0].data.layers[0].src===current().bg")


def check(browser, url):
    errors, messages = [], []

    def page():
        p = browser.new_page()
        p.set_default_timeout(15000)
        p.on('pageerror', lambda e: errors.append(str(e)))

        def handle(d):
            messages.append(d.type)
            d.accept()
        p.on('dialog', handle)
        return p

    saved = "$('msg').textContent.includes('محفوظ على الجهاز')"
    p = page()
    p.goto(url)
    p.evaluate('openTab(1)')
    p.set_input_files('[data-media=bg]', 'Theatre.png')
    p.wait_for_function("!!current().bg&&" + saved)
    p.evaluate("""()=>{
      project.name='asset-test'
      const src=current().bg
      for(const scene of project.scenes)Object.assign(scene,{bg:src,hero:src})
      const actor={id:'one',name:'test',src,x:40,y:80,size:32}
      const layer={...actor,id:'layer',front:0}
      Object.assign(current(),{cast:[actor],layers:[layer]})
      project.places=[{name:'stage',data:{theme:0,bg:src,layers:[{...layer}]}}]
      persist();render()
    }""")
    p.wait_for_function("JSON.parse(localStorage.lantern1).data?.name==='asset-test'&&" + saved)
    manifest = p.evaluate('localStorage.lantern1')
    assert len(manifest) < 65536 and json.loads(manifest)['localMedia'] == 1
    assert records(p) == 1
    p.reload()
    loaded(p)

    # Files from outside the browser cannot use references to private media.
    p.evaluate("""()=>{
      window.reads=0
      const get=IDBObjectStore.prototype.get
      IDBObjectStore.prototype.get=function(...args){window.reads++;return get.apply(this,args)}
    }""")
    for value in [manifest.encode(), json.dumps(json.loads(manifest)['data']).encode()]:
        with p.expect_event('dialog'):
            p.set_input_files('#loadFile', dict(name='bad.json', mimeType='application/json', buffer=value))
        assert messages[-1] == 'alert'
        assert p.evaluate('window.reads===0') and p.evaluate('localStorage.lantern1') == manifest

    with p.expect_download() as project_file:
        p.evaluate('saveFile()')
    file_path = Path(project_file.value.path())
    data = json.loads(file_path.read_text())
    src = 'data:image/png;base64,' + base64.b64encode(Path('Theatre.png').read_bytes()).decode()
    assert file_path.stat().st_size > 5 * 1024 * 1024
    assert 'localMedia' not in data and all(s['bg'] == s['hero'] == src for s in data['scenes'])
    assert data['places'][0]['data']['layers'][0]['src'] == src
    with p.expect_download() as story:
        p.evaluate('exportStory()')
    html = Path(story.value.path()).read_text()

    # Separate browser contexts have no access to the author's IndexedDB.
    other = page()
    other.goto(url)
    other.context.set_offline(True)
    with other.expect_event('dialog'):
        other.set_input_files('#loadFile', str(file_path))
    assert messages[-1] == 'confirm'
    loaded(other)
    other.wait_for_function(saved)
    assert records(other) == 1
    other.close()

    audience = page()
    audience.context.set_offline(True)
    audience.set_content(html)
    loaded(audience, places=False)
    assert audience.evaluate('playing&&fixed&&!project.places')
    audience.locator('#actions button').first.click()
    assert audience.evaluate('idx===1&&current().hero===project.scenes[0].bg')
    audience.close()

    assert records(p, clear=True) == 1
    p.reload()
    p.wait_for_function('protectLocal')
    p.evaluate('persist()')
    assert p.evaluate('localStorage.lantern1') == manifest
    assert not errors, errors
    print('PASS media • one record, portable JSON and offline Story, protected missing record')


with http.server.ThreadingHTTPServer(('127.0.0.1', 0), http.server.SimpleHTTPRequestHandler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as w:
            browser = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
            check(browser, 'http://127.0.0.1:%d/Studio.html' % server.server_port)
            browser.close()
    finally:
        server.shutdown()
