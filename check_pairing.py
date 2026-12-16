"""Test the bundled phone UI, author and clean exports with no external requests."""
from pathlib import Path
import sys
from build_story import payload
from check_android import HOME, packaged
from check_cutout import editor
from check_joints import player
from sync_pair import embed

def check_qr(image, text):
    import io,re
    import zxingcpp
    from PIL import Image
    result = zxingcpp.read_barcode(Image.open(io.BytesIO(image)))
    assert result and result.text == text
    assert re.fullmatch(r'F1:10\.1\.2\.3:[0-9]{10}:[a-f0-9]{32}',result.text)

def check_camera(page,snapshot):
    from base64 import b64encode
    image, token = snapshot
    page.evaluate("""async base64 => {
      window.requests=[]
      window.sourceCanvas=document.createElement('canvas')
      const img=new Image()
      img.src='data:image/png;base64,'+base64
      await img.decode()
      sourceCanvas.width=sourceCanvas.height=img.width+120
      const c=sourceCanvas.getContext('2d')
      c.fillStyle='white'; c.fillRect(0,0,sourceCanvas.width,sourceCanvas.height)
      c.drawImage(img,60,60)
      window.streamFromCanvas=()=>{
       const stream=sourceCanvas.captureStream(10)
       const track=window.mockTrack=stream.getVideoTracks()[0]
       // Canvas capture only produces frames when the source is repainted.
       const pump=setInterval(()=>{
        if (track.readyState==='ended') return clearInterval(pump)
        c.drawImage(img,60,60)
       },70)
       return stream
      }
      Object.defineProperty(navigator,'mediaDevices',{configurable:true,value:{
       getUserMedia: async request=>{
        requests.push(request)
        if(requests.length===1) throw new DOMException('denied','NotAllowedError')
        if(requests.length===3) return new Promise(resolve=>{window.later=resolve})
        return streamFromCanvas()
       }
      }})
    }""",b64encode(image).decode())
    page.click('#openPair')
    page.click('#pairSwitch')
    assert page.evaluate('requests.length===0')
    page.click('#pairScan')
    page.wait_for_function('document.activeElement.id==="pairPaste"')
    assert page.is_hidden('#pairVideo')
    page.fill('#pairPaste',token)
    page.click('#pairRead')
    assert page.evaluate('!!localPair.currentInvite()')
    page.click('#pairCancel')
    page.fill('#pairIP','')
    page.click('#pairScan')
    page.wait_for_selector('#pairTime',timeout=5000)
    assert page.evaluate('code=>localPair.currentInvite().text===code',token)
    assert page.evaluate("mockTrack.readyState==='ended' && requests.every(r=>r.video && !r.audio)")
    assert page.is_hidden('#pairVideo')
    page.click('#pairScan')
    page.click('#pairClose')
    page.evaluate("later(streamFromCanvas())")
    page.wait_for_function("mockTrack.readyState==='ended'")
    assert page.evaluate('!localPair.currentInvite() && !localPair.session')

def check_gate(page, host):
    assert not page.locator('#pairPanel').count()
    page.click('#openPair')
    assert page.get_attribute('#pairSwitch','aria-pressed')=='false'
    assert page.is_hidden('#pairTools')
    page.click('#pairSwitch')
    assert page.is_visible('#pairTools')
    assert page.get_attribute('#pairSwitch','aria-pressed')=='true'
    page.evaluate('window.previous = localPair.session.signal;void 0')
    page.click('#pairSwitch')
    assert page.evaluate('previous.aborted && !localPair.enabled && !localPair.session')
    page.click('#pairSwitch')
    if host:
        page.keyboard.press('Escape')
    else:
        assert page.evaluate('leaveStage()')
    assert not page.locator('#pairPanel').count()
    page.click('#openPair')
    assert page.is_hidden('#pairTools')
    page.click('#pairSwitch')
    assert page.evaluate("localPair.panel.scrollWidth<=localPair.panel.clientWidth")
    for invalid in ('127.0.0.1','172.32.1.3','10.0.0.300','192.168.0.01','example.net','10.2.3.4:80'):
        page.fill('#pairIP',invalid)
        assert page.get_attribute('#pairIP','aria-invalid')=='true'
    for valid in ('192.168.77.5','172.16.0.1','172.31.254.1','10.1.2.3'):
        page.fill('#pairIP',valid)
        assert page.evaluate('localPair.address')==valid
    if host:
        page.click('#pairMake')
        token = page.input_value('#pairCode')
        qr = page.locator('#pairQR')
        assert qr.is_visible()
        first = qr.screenshot()
        check_qr(first, token)
        assert page.evaluate("text=>LanternPair.parse(text).ip==='10.1.2.3'",token)
        page.click('#pairMake')
        assert page.input_value('#pairCode')!=token
        second = qr.screenshot()
        assert first != second
        check_qr(second, page.input_value('#pairCode'))
        page.click('#pairCancel')
        assert not qr.count()
        assert page.evaluate("!localPair.currentInvite()")
        page.click('#pairMake')
        page.fill('#pairIP','10.1.2.4')
        assert not page.locator('#pairCode').count()
        page.click('#pairMake')
    else:
        for code in ('not a code',page.evaluate("LanternPair.invite('10.2.3.4')")):
            page.fill('#pairPaste',code)
            page.click('#pairRead')
            assert page.evaluate('!localPair.currentInvite()')
        page.fill('#pairIP','')
        page.fill('#pairPaste',page.evaluate("LanternPair.invite('10.1.2.3')"))
        page.click('#pairRead')
        assert page.input_value('#pairIP')=='10.1.2.3'
    assert page.evaluate("!!localPair.currentInvite()")
    page.evaluate("window.originalNow=Date.now;Date.now=()=>originalNow()+121000;void 0")
    page.wait_for_selector('#pairTime',state='detached')
    assert page.evaluate('!localPair.currentInvite()')
    page.evaluate("Date.now=originalNow;void 0")
    # Further checks with an enabled session.
    page.click('#pairClose')
    assert page.evaluate('!localPair.panel && !localPair.session')
    assert not page.locator('#pairPanel').count()
    if host: return first,token

def check_interfaces():
    from pair_studio import local_server
    import threading
    from http.client import HTTPConnection
    calls = []
    def rows():
        calls.append(True)
        return [('self','127.0.0.1'),('public','203.0.113.10'),('link','169.254.1.8'),
                ('Wi-Fi','192.168.77.5'),('duplicate','192.168.77.5'),('Ethernet','10.2.3.4')]
    with local_server(rows=rows) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            conn = HTTPConnection(server.authority, timeout=3)
            for method,path in [('GET','/private/test'),('GET','/pair/addresses'),('POST','/pair/addresses')]:
                conn.request(method,path,headers={'Origin':'https://elsewhere.invalid','X-Lantern-Pair':'interfaces'})
                assert conn.getresponse().status in (403,404)
                conn.close()
            assert not calls
            with editor() as (p,_):
                p.context.set_offline(False)
                p.goto('http://'+server.authority+'/')
                p.evaluate('openTab(4)')
                p.click('#openPair')
                p.click('#pairSwitch')
                assert not calls
                p.click('#pairRefresh')
                p.select_option('#pairInterfaces','192.168.77.5')
                assert len(calls)==1 and p.locator('#pairInterfaces option').count()==3
                assert p.input_value('#pairIP')=='192.168.77.5'
                p.click('#pairClose')
                assert p.evaluate("!localPair.address")
                assert 'local-pair' not in player(p)
        finally:
            server.shutdown()
            thread.join()

def run(apk):
    check_interfaces()
    studio = Path('Studio.html').read_text()
    assert studio == embed(studio)
    assets = packaged(apk)
    with editor() as (page,_):
        page.evaluate('openTab(4)')
        before = page.evaluate('JSON.stringify(project)')
        snapshot=check_gate(page, True)
        assert page.evaluate('JSON.stringify(project)') == before
        html = player(page)
        for text in (html,assets['Story.html'].decode()):
            assert 'LanternPair' not in text and 'pairPanel' not in text and 'openPair' not in text
            assert 'makePairSymbol' not in text
            assert 'local-pair' not in text and 'pair.js' not in text
            assert 'pair' not in payload(text)
        page.locator('#actions button').first.click()
        assert page.evaluate('idx===1 && total===2')
        def serve(route):
            url = route.request.url
            assert url.startswith(HOME)
            name = url[len(HOME):]
            mime = {'css':'text/css','js':'application/javascript','html':'text/html','lantern':'application/json'}
            route.fulfill(body=assets[name],content_type=mime[name.split('.')[-1]]+';charset=utf-8')
        page.route('**/*', serve)
        page.set_viewport_size({'width':320,'height':620})
        page.goto(HOME+'index.html')
        page.wait_for_selector('#openPair:enabled')
        check_gate(page, False)
        check_camera(page,snapshot)
        page.click('#play')
        stage = page.frame_locator('#theater iframe')
        stage.locator('#actions button').first.click()
        assert 'جسر الريح' in stage.locator('#title').inner_text()
        assert not stage.locator('#openPair,#pairPanel').count()
        page.click('#exit')
    print('PASS pairing • opt-in, reset, Android library, independent story, editor and clean export')

if __name__=='__main__':
    run(sys.argv[1])
