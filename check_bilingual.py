from check_narration import local_server,threading,sync_playwright,which,Path

def fake(p):
    p.evaluate("""()=>{
      window.spoken=[]
      window.SpeechSynthesisUtterance=class{constructor(text){this.text=text}}
      Object.defineProperty(window,'speechSynthesis',{configurable:true,value:Object.assign(new EventTarget(),{
        getVoices:()=>[{lang:'en-US',voiceURI:'cloud',localService:false},{lang:'ar-EG',voiceURI:'ar',localService:true},{lang:'en-GB',voiceURI:'en',localService:true}],
        speak:u=>{spoken.push(u);u.onstart?.()},cancel:()=>{}
      })})
    }""")
def test_queue(p):
    fake(p)
    assert p.evaluate("""()=>{
     speak()
     if(spoken.length!==1||spoken[0].lang!=='ar-EG')return false
     spoken[0].onend()
     if(spoken[1].lang!=='en-GB'||spoken[1].text!=='Good morning')return false
     if(!$('dialog').textContent.includes('صباح الخير'))return false
     spoken[1].onend()
     speak();stop();spoken[2].onend()
     return spoken.length===3
    }""")
def save(p):
    with p.expect_download() as d:p.evaluate('exportStory()')
    return Path(d.value.path()).read_text()

with sync_playwright() as w:
    with local_server() as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        b=w.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
        p=b.new_page()
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto('http://'+server.authority+'/')
        p.evaluate('tab=2;edit()')
        for i,text in enumerate(['أهلا يا يونس','Good morning']):
            p.click('#addLine')
            p.locator('.lineRow textarea').nth(i).fill(text)
            p.locator('.lineLanguage').nth(i).select_option(['ar','en'][i])
        p.locator('.translation').last.fill('صباح الخير')
        test_queue(p)
        raw=save(p)
        p.click('#localVoice summary');p.click('#makeVoice')
        p.wait_for_function('current().soundSeconds>0',timeout=9000)
        assert p.evaluate('current().lines[0].at===0&&current().lines[1].at>0&&current().lines[1].at<current().soundSeconds')
        audio_html=save(p)
        server.shutdown()
        p.goto('about:blank');p.context.set_offline(True)
        p.set_content(raw);test_queue(p)
        p.goto('about:blank');p.set_content(audio_html)
        p.evaluate('speak();audio.currentTime=current().lines[1].at+.05')
        p.wait_for_function("$('dialog').textContent.includes('Good morning')&&!audio.paused")
        assert not errors,errors
        b.close()
print('PASS real mixed WAV and caption timing, simulated OS voice priority, interruption and bilingual HTML export')
