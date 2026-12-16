"""Two Chromium pages, packaged APK, real Python and Kotlin TLS on loopback only."""
import io
import json
import os
from socketserver import TCPServer
import subprocess
import sys
from threading import Thread
from unittest.mock import patch
from PIL import Image
import zxingcpp
from check_android import HOME, packaged
from check_cutout import editor
from check_joints import player
from pair_studio import local_server
from pairing.session import LocalPeer, Meeting, Refused

IP = '10.1.2.3'

def loopback(server):
    server.server_address = ('127.0.0.1', 0)
    TCPServer.server_bind(server)

def denied(meeting, role, **data):
    try:
        meeting.request(role, data)
    except Refused:
        return
    raise AssertionError('Unexpected consent')

def policy():
    owner, guest = 'a'*64, 'b'*64
    m = Meeting(owner)
    invite = m.invite
    denied(m, 'phone', token=guest, action='status')
    denied(m, 'computer', token=guest, action='status')
    denied(m, 'phone', token=guest, action='join', invite='wrong')
    m.request('phone', dict(token=guest, action='join', invite=invite))
    denied(m, 'phone', token='c'*64, action='join', invite=invite)
    assert not m.paired
    denied(m, 'computer', token=owner, action='cue', sequence=1, text='before consent')
    denied(m, 'phone', token=guest, action='confirm', code='wrong')
    assert m.closed
    denied(m, 'computer', token=owner, action='status')
    m = Meeting(owner)
    m.start -= 121
    denied(m, 'phone', token=guest, action='join', invite=m.invite)
    m = Meeting(owner)
    m.seen -= 31
    denied(m, 'computer', token=owner, action='status')

def permissions():
    for scope in ('view','control','media'):
        m = Meeting('a'*64,scope)
        def phone(action, **values):
            return m.request('phone', dict(token='b'*64,action=action,**values))
        phone('join', invite=m.invite, scope='control')
        assert not m.allows('view')
        denied(m,'phone',token='b'*64,action='check',operation='view')
        phone('confirm', code=m.code, scope=scope)
        m.request('computer', dict(token=m.owner,action='confirm',code=m.code,scope=scope))
        for operation in ('view','control','media','edit','delete'):
            answer = phone('check', scope='control', operation=operation)
            assert answer['allowed'] == (operation in ('view',scope))
        def cue(seq,text):
            return dict(token=m.owner,action='cue',sequence=seq,text=text)
        denied(m,'computer', **cue(1,'x'*241))
        denied(m,'computer', **cue(1,' '))
        denied(m,'phone',token='b'*64,action='cue',sequence=1,text='wrong side')
        m.request('computer',cue(1,'test'))
        denied(m,'computer',**cue(2,'overwrite'))
        phone('read',sequence=1)
        denied(m,'computer',**cue(1,'duplicate'))
        m.request('computer',cue(2,'next'))
        denied(m,'phone',token='b'*64,action='read',sequence=1)
        assert m.cue=='next'
        phone('close')
        assert m.cue is None
        assert not m.allows('view')
    m = Meeting('a'*64)
    m.request('phone',dict(token='b'*64,action='join',invite=m.invite))
    denied(m,'phone',token='b'*64,action='confirm',code=m.code,scope='media')
    assert m.closed

def install_phone(p, assets, wire):
    phone = p.context.browser.new_page()
    phone.set_viewport_size({'width':390, 'height':844})
    phone.set_default_timeout(10000)
    def serve(route):
        url = route.request.url
        assert url.startswith(HOME)
        name = url[len(HOME):]
        mime = {'css':'text/css','js':'application/javascript','html':'text/html','lantern':'application/json'}
        route.fulfill(body=assets[name],content_type=mime[name.split('.')[-1]]+';charset=utf-8')
    phone.route('**/*', serve)
    phone.expose_function('testNative', wire)
    phone.goto(HOME+'index.html')
    phone.wait_for_selector('#openPair:enabled')
    phone.evaluate("""()=>{
      const {port1,port2}=new MessageChannel()
      port1.onmessage=async e=>{
        const packet=JSON.parse(e.data)
        const result=await testNative(packet)
        port1.postMessage(JSON.stringify({id:packet.id,result}))
      }
      window.dispatchEvent(new MessageEvent('message',{data:'lantern-link',ports:[port2]}))
    }""")
    phone.click('#openPair')
    phone.click('#pairSwitch')
    return phone

def revoke_phone(p, phone, meeting, wire, peer, note):
    device = meeting.device
    guest = meeting.guest
    assert device and device in p.text_content('#pairDevice') and device in phone.text_content('#pairDevice')
    assert not phone.locator('#pairRevoke').count()
    denied(meeting, 'computer', action='revoke', token=meeting.owner, device='unknown')
    denied(meeting, 'phone', action='revoke', token=guest, device=device)
    p.click('#pairRevoke')
    p.click('#pairRevokeCancel')
    assert meeting.paired
    p.fill('#pairCue',note)
    p.click('#pairCueAction')
    phone.wait_for_selector('#pairCueAction')
    assert meeting.cue
    p.click('#pairRevoke')
    p.click('#pairRevokeYes')
    p.wait_for_function("document.querySelector('#pairNotice').textContent.includes('تم سحب')")
    phone.wait_for_function("document.querySelector('#pairNotice').textContent.includes('سحب الكمبيوتر')")
    assert meeting.closed and not meeting.paired and not meeting.allows('view')
    assert meeting.device is meeting.cue is meeting.guest is meeting.owner is None
    for action in ('status', 'read', 'check', 'join'):
        query = dict(action=action, token=guest, sequence=1, operation='view')
        assert wire(dict(ip=IP,pin=peer.pin,request=query)) == {'error':'revoked'}
    assert not phone.locator('#pairCue,#pairRetry').count()
    p.click('#pairMake')
    p.wait_for_selector('#pairCode')
    assert p.input_value('#pairCode').split(':')[-1] != peer.pin
    p.click('#pairCancel')

def exercise(p, server, assets, revoke=False):
    p.context.set_offline(False)
    p.goto('http://'+server.authority+'/')
    p.evaluate('openTab(4)')
    before = p.evaluate('JSON.stringify(project)')
    p.click('#openPair')
    p.click('#pairSwitch')
    p.fill('#pairIP', IP)
    assert p.input_value('#pairScope')=='view'
    p.select_option('#pairScope','media')
    p.click('#pairMake')
    p.wait_for_selector('#pairCode')
    text = p.input_value('#pairCode')
    snap = p.locator('#pairQR').screenshot()
    qr = zxingcpp.read_barcode(Image.open(io.BytesIO(snap)))
    assert qr and qr.text == text and text.startswith('F2:')
    peer = server.pairing.peer
    meeting = peer.meeting
    command = ['java','-cp',os.environ['LANTERN_PROBE_CP'], 'studio.lantern.reader.ProbeKt',
               str(peer.server_address[1])]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding='utf-8') as jvm:
        interrupted = []
        blocked = False
        def wire(packet):
            if blocked and packet['request']['action'] != 'close':
                interrupted.append(packet['request']['action'])
                return {'error':'network'}
            jvm.stdin.write(packet['ip']+' '+packet['pin']+' '+json.dumps(packet['request'])+'\n')
            jvm.stdin.flush()
            return json.loads(jvm.stdout.readline())
        attempt = dict(action='join', invite=meeting.invite, token='b'*64)
        for ip,pin in [(IP,'0'*64), ('10.1.2.4',peer.pin)]:
            assert wire(dict(ip=ip, pin=pin, request=attempt)).get('error') == 'identity'
        assert meeting.guest is None
        phone = install_phone(p, assets, wire)
        phone.fill('#pairPaste', text)
        phone.click('#pairRead')
        assert meeting.guest is None
        phone.click('#pairConnect')
        for page in (p,phone):
            page.wait_for_selector('#pairDigits')
            assert 'إرسال وسائط' in page.inner_text('#pairGrant')
        assert p.is_disabled('#pairScope')
        code = p.inner_text('#pairDigits')
        assert code == phone.inner_text('#pairDigits') and len(code)==6
        assert wire(dict(ip=IP, pin=peer.pin, request=attempt)).get('error')=='refused'
        phone.click('#pairApprove')
        phone.wait_for_function("document.querySelector('#pairNotice').textContent.includes('انتظر')")
        assert not meeting.paired and not p.locator('#pairEnd').count()
        p.click('#pairApprove')
        for page in (p,phone):
            page.wait_for_selector('#pairEnd')
        assert meeting.paired
        if revoke:
            note = 'ملاحظة تجريبية لسحب الصلاحية'
            revoke_phone(p, phone, meeting, wire, peer, note)
        else:
            phone.click('#pairCheck')
            phone.wait_for_function("document.querySelector('#pairLimits').textContent.includes('التحكّم ✕')")
            assert 'إرسال الوسائط ✓' in phone.inner_text('#pairLimits')
            assert p.is_disabled('#pairCueAction') and phone.is_hidden('#pairCueAction')
            note = "خُد خطوة لليمين 🎭\n<em>ستارة</em>"
            p.fill('#pairCue',note)
            p.click('#pairCueAction')
            p.wait_for_function("document.querySelector('#pairReceipt').textContent.includes('بانتظار')")
            assert p.is_disabled('#pairCue')
            attempt = dict(action='status',token=meeting.guest)
            assert wire(dict(ip=IP,pin='0'*64,request=attempt)) == {'error':'identity'}
            phone.wait_for_selector('#pairCueAction')
            assert phone.text_content('#pairCue') == note and not phone.locator('#pairCue em').count()
            blocked = True
            phone.click('#pairCueAction')
            phone.wait_for_selector('#pairRetry')
            assert phone.is_disabled('#pairCueAction') and meeting.cue==note
            p.click('#pairHide')
            assert p.is_visible('#pairRestore') and p.is_hidden('#pairPanel')
            p.click('#phoneHelp summary')
            assert p.evaluate("document.querySelector('#phoneHelp').open")
            with meeting.lock:
                meeting.phone_seen -= 7
            p.wait_for_function("document.querySelector('#pairRestore').textContent.includes('بانتظار')")
            phone.wait_for_function('localPair.link.attempt>=2')
            assert interrupted[:2] == ['read','status']
            blocked = False
            phone.click('#pairRetry')
            phone.wait_for_selector('#pairCueAction:enabled')
            p.wait_for_function("document.querySelector('#pairRestore').textContent.includes('متصلان')")
            p.click('#pairRestore')
            assert p.is_visible('#pairEnd') and not p.locator('#pairRestore').count()
            assert meeting.cue == note and phone.text_content('#pairCue') == note
            phone.click('#pairCueAction')
            for page in (p,phone):
                page.wait_for_function("document.querySelector('#pairReceipt').textContent.includes('تم تأكيد')")
            assert meeting.cue is None and p.is_enabled('#pairCue')
            assert not phone.text_content('#pairCue')
            blocked = True
            phone.wait_for_selector('#pairRetry')
            calls = len(interrupted)
            phone.click('#pairEnd')
            phone.wait_for_timeout(1400)
            assert len(interrupted)==calls and not phone.locator('#pairRetry').count()
            p.wait_for_selector('#pairEnd', state='detached')
            assert meeting.closed and not meeting.paired
            assert p.is_enabled('#pairScope')
        phone.close()
    p.click('#pairClose')
    assert before == p.evaluate('JSON.stringify(project)')
    html = player(p)
    assert all(x not in html for x in ('LanternLink', 'pair/session', 'local-pair', text, peer.pin, note))
    p.locator('#actions button').first.click()
    assert p.evaluate('idx===1 && total===2')

def run(apk):
    policy()
    permissions()
    assets = packaged(apk)
    with patch.object(LocalPeer,'server_bind',loopback), local_server(rows=lambda:[('WiFi',IP)]) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with editor() as (p,_):
                exercise(p, server, assets)
                exercise(p, server, assets, revoke=True)
        finally:
            server.shutdown()
            server.pairing.stop()
            thread.join()
    print('PASS link • Kotlin TLS, wrong identity, mutual approval, permissions, notes, reconnect, revoke, clean export')

if __name__ == '__main__':
    run(sys.argv[1])
