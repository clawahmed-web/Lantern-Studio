"""Run after installing espeakng-loader. No external model or internet."""
from voice_studio import local_server
from playwright.sync_api import sync_playwright
from shutil import which
from pathlib import Path
import threading,urllib.request as http,urllib.error,base64,wave,io

def main():
    server=local_server()
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://'+server.authority
    try:
        http.urlopen(http.Request(url+'/speech',data=b'[]',method='POST'))
        raise AssertionError('Missing token accepted')
    except urllib.error.HTTPError as err:assert err.code==403
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
        p=b.new_page()
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(url)
        p.evaluate("project=reference();tab=2;idx=0;current().text='توقّف جرس الفجر يا يونس.';render()")
        p.click('#localVoice summary');p.click('#makeVoice')
        p.wait_for_function('current().soundSeconds>0')
        raw=p.evaluate('current().sound')
        assert raw.startswith('data:audio/wav;base64,')
        with wave.open(io.BytesIO(base64.b64decode(raw.split(',')[1]))) as f:
            assert f.getframerate()>8000 and max(f.readframes(f.getnframes()))>50
        p.click('#localVoice summary')
        assert p.is_disabled('#makeVoice')
        p.evaluate('speak()');p.wait_for_function('audio.currentTime>0')
        with p.expect_download() as d:p.evaluate('exportStory()')
        html=Path(d.value.path()).read_text()
        assert server.token not in html and '/speech' not in html and 'function localVoice' not in html
        server.shutdown();server.server_close()
        p.goto('about:blank');p.context.set_offline(True);p.set_content(html)
        assert p.evaluate("playing&&current().soundName==='Lantern-Voice.wav'")
        p.evaluate('speak()');p.wait_for_function('audio.currentTime>0')
        assert not errors,errors
        b.close()
    print('PASS local Arabic waveform, origin guard, existing take protected, independent offline audio after server shutdown')
if __name__=='__main__':main()
