"""Run from Lantern/LastChime. Test the actual engine and the first-generation export."""
import json,threading
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer
from serve import Service
def all_paths(p):
    # Skip the 10,240 repaints but keep the real choice resolver and accumulated score.
    return p.evaluate("""()=>{
      const rerender=render,fx=ringDecision
      const totals={},seen=new Set()
      try{
        render=()=>{};ringDecision=()=>{}
        for(let path=0;path<1024;path++){
          start()
          const stops=new Set()
          for(let n=1;n<=10;n++){
            const s=current()
            if(s.decision!==n||s.choices.length!==2)throw Error('Early ending '+path+' @'+n)
            stops.add(s.world);seen.add(s.sceneId)
            chooseScene(s,s.choices[(path>>(10-n))&1])
          }
          const last=current()
          if(last.choices.length||!last.ending||stops.size!==6)throw Error('Invalid route '+path)
          totals[last.sceneId]=(totals[last.sceneId]||0)+1
          seen.add(last.sceneId)
        }
        if(seen.size!==project.scenes.length)throw Error('Inaccessible cue')
        return totals
      }finally{start();render=rerender;ringDecision=fx}
    }""")
def main():
    srv=ThreadingHTTPServer(('127.0.0.1',0),Service)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(srv.server_port)
    problems=[]
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox','--enable-unsafe-swiftshader'])
        def page(real=False):
            p=b.new_page(viewport={'width':390,'height':844},has_touch=True)
            if not real:
                p.add_init_script("window.WebGL2RenderingContext=undefined;HTMLCanvasElement.prototype.getContext=new Proxy(HTMLCanvasElement.prototype.getContext,{apply(f,t,a){return a[0].startsWith('webgl')?null:f.apply(t,a)}})")
            p.set_default_timeout(25000)
            p.on('pageerror',lambda e:problems.append(str(e)[:130]))
            p.on('request',lambda r:problems.append(r.url[:90]) if r.url.startswith('http') and not r.url.startswith(url+'/') else None)
            return p
        p=page()
        p.goto(url+'/studio')
        assert p.evaluate("project.name==='آخر رنّة'&&project.scenes.length===24")
        assert p.evaluate("auditStory(project.scenes)")==dict(broken=[],ends=5,unseen=[],trapped=[])
        with p.expect_download() as d:p.evaluate("exportStory()")
        exported=Path(d.value.path()).read_text()
        assert 'starterChime" type=' not in exported and 'function exportStory' not in exported
        p.close()
        p=page()
        p.route(url+'/stock',lambda r:r.fulfill(content_type='text/html;charset=utf-8',body=Path('../Studio.html').read_text()))
        p.goto(url+'/stock')
        p.on('dialog',lambda dialog:dialog.accept())
        p.set_input_files('#loadFile','LastChime.lantern')
        p.wait_for_function("project.scenes.length===24")
        assert p.evaluate('project.chimeEdition===1&&current().cast.length===3')
        p.close()
        print('PASS special editor, re-export and import into stock Studio')
        p=page()
        p.route(url+'/exported',lambda r:r.fulfill(content_type='text/html;charset=utf-8',body=exported))
        p.goto(url+'/exported')
        p.context.set_offline(True)
        result=all_paths(p)
        assert result=={'chorus':93,'dawn':163,'home':256,'orbit':256,'theatre':256},result
        print('PASS 1024 paths, 10 choices, 6 sets, 5 endings',result)
        assert p.evaluate("""async()=>{
          for(const s of project.scenes){
            const track=new Audio(s.sound)
            await new Promise((res,rej)=>{track.onloadedmetadata=res;track.onerror=rej})
            if(Math.abs(track.duration-s.soundSeconds)>.3||s.lines.length!==2||s.lines[1].at>=track.duration||!s.lipEnvelope.match(/[6-9]/))throw Error(s.sceneId)
          }return true
        }""")
        p.tap('#meet')
        assert p.locator('.profiles img').count()==6
        p.tap('#closeBook')
        p.tap('#begin')
        p.wait_for_function("audio.currentTime>0&&!audio.paused")
        p.tap('#hold')
        assert p.evaluate('audio.paused')
        p.tap('#hold');p.wait_for_function('!audio.paused')
        p.tap('#soundOn');assert p.evaluate('audio.muted')
        p.tap('#soundOn');assert p.evaluate('!audio.muted')
        p.tap('#rewind');p.wait_for_function('audio.currentTime>0')
        for bits,result in [('0000000000','chorus'),('1111111100','dawn'),('0101010101','theatre'),('0110000010','home'),('1100011111','orbit')]:
            for j,d in enumerate(bits):
                assert p.evaluate("current().decision")==j+1
                p.locator('#actions button').nth(int(d)).tap()
            assert p.evaluate('current().sceneId')==result
            p.tap('#actions button:first-child')
        assert p.evaluate('trophies.size')==5
        print('PASS 24 audio assets, offline taps to five endings, portraits and voice controls')
        p.close()
        p=page(True)
        p.goto(url+'/')
        p.context.set_offline(True)
        assert all_paths(p)=={'chorus':93,'dawn':163,'home':256,'orbit':256,'theatre':256}
        p.tap('#begin')
        p.wait_for_function('stage3?.drawCount()>1&&audio.currentTime>0')
        assert p.evaluate("stage3.canvas.dataset.world==='room'&&!$('director').hidden")
        p.evaluate('stage3.setQuality("eco")')
        p.tap('#adjust')
        p.locator('#angles button').nth(1).tap()
        p.tap('#adjust')
        left=p.evaluate('stage3.snapshot().eye[0]')
        p.tap('#resetCam')
        assert abs(left-p.evaluate('stage3.snapshot().eye[0]'))>5
        # Software WebGL may outlast the first recording during camera gestures.
        # Replay it before seeking, so this always checks an active speaker.
        p.tap('#rewind')
        p.wait_for_function('audio===linkedAudio && !audio.paused && audio.currentTime>0')
        p.evaluate('audio.currentTime=current().lines[1].at+.2')
        p.wait_for_function("chimeMotion().who==='y'&&$('dialog').textContent.includes('يونس')")
        for num in range(1,11):
            p.locator('#actions button').first.tap()
            p.wait_for_function('n=>current().decision===n&&audio.currentTime>0&&stage3.canvas.dataset.world===current().world',arg=num+1)
            assert p.evaluate("!$('director').hidden")
        assert p.evaluate("current().sceneId==='chorus'&&total===8")
        p.close()
        b.close()
    srv.shutdown()
    assert not problems,problems[:6]
    print('PASS WebGL stage, camera, speech sync, all 6 sets via 10 real taps. No external requests.')
if __name__=='__main__':main()
