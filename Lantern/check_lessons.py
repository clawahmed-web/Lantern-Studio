"""Exercise all 30 lessons in isolated training frames and replay a real export."""
import http.server
import json
import threading
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

def do_lesson(f, i):
    run=f.evaluate
    if i==0:
        f.locator('#editor input[type=text]').nth(1).fill('المرفأ')
    elif i==1:
        f.locator('#editor textarea').first.fill('عثرت نور على البوصلة')
    elif i==2:
        f.get_by_text('＋ مشهد',exact=True).click()
        f.locator('#editor input[type=text]').nth(1).fill('الجزيرة')
    elif i==3:
        f.select_option('#blend','500')
    elif i in (4,27):
        run('play(true)')
        for k in ([1,1,1] if i==4 else [0,0]):
            f.locator('#actions button').nth(k).click()
        run('play(false)')
        if i==27:
            f.click('#rehearsal summary')
    elif i==5:
        f.click('[data-set=cave]')
    elif i==6:
        run("current().paths=[{kind:'rect',color:'#cc7722',w:4,points:[[50,50],[120,120]]}];draw()")
    elif i==7:
        f.select_option('#layerSide','1')
    elif i==8:
        f.click('#perspective')
    elif i==9:
        f.click('#places summary')
        f.locator('#places input').first.fill('بيتي')
        f.click('#savePlace')
    elif i==10:
        f.click('#lightPanel summary')
        f.fill('[data-light=brightness]','75')
    elif i==11:
        f.click('#cameraBook summary')
        f.fill('#cameraName','جانب')
        f.click('#addCamera')
    elif i==12:
        f.click('#cast details summary')
        f.fill('.modelTint','#44aabb')
    elif i==13:
        f.click('#cast details summary')
        f.click('.sendCast')
    elif i==14:
        f.click('#cast details summary')
        f.click('.recordPose')
        f.locator('#cast details input[type=range]').first.fill('70')
        f.click('.recordPose')
    elif i==15:
        f.click('#addLine')
        f.locator('.lineRow input').first.fill('نور')
        f.locator('.lineRow textarea').first.fill('اتبع الضوء')
    elif i==16:
        f.fill('#clipFrom','1')
        f.fill('#clipTo','3')
        f.click('#applyClip')
    elif i==17:
        f.locator('.translation').first.fill('Follow the light')
        f.locator('.cueTime').first.fill('0.5')
        f.locator('.cueTime').first.blur()
    elif i==18:
        f.fill('#musicVolume','60')
        f.fill('#duck','50')
    elif i==19:
        f.check('#syncAudio')
        f.check('#enableLip')
    elif i==20:
        run("current().choices[0].splice(2,3,1,3,2)")
    elif i==21:
        f.locator('.keyMode').first.select_option('give')
        f.locator('.rewardOnce').first.check()
        f.locator('#strip button').nth(1).click()
        f.locator('.keyMode').first.select_option('use')
    elif i==22:
        f.locator('.toolName').first.fill('بوصلة')
        f.locator('.toolAction').first.select_option('take')
    elif i==23:
        f.locator('.zoneToggle').first.click()
        f.fill('[data-zone="0x"]','12')
    elif i==24:
        f.select_option('#choiceTime','5')
        f.select_option('#choiceDefault','1')
    elif i==25:
        f.click('#branchMap summary')
    elif i==26:
        f.click('#checkAudio')
        f.wait_for_function("$('audioReport').textContent.includes('تم فحص')")
    elif i in (28,29):
        with f.page.expect_download() as download:
            run('saveFile()' if i==28 else 'exportStory()')
        data=Path(download.value.path()).read_text(encoding='utf8')
        assert 'PRIVATE-ORIGINAL' not in data
        if i==28:
            assert len(json.loads(data)['scenes'])>=7
        else:
            return data
    else:
        raise ValueError(i)

class SilentHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def main():
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),SilentHandler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=which('chromium') or which('google-chrome'),args=['--no-sandbox','--enable-unsafe-swiftshader'])
        p=b.new_page(viewport={'width':1440,'height':920})
        p.set_default_timeout(9000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto('http://127.0.0.1:%d/Studio.html'%server.server_port)
        p.evaluate("project.name='PRIVATE-ORIGINAL';idx=2;persist();render()")
        saved=p.evaluate('localStorage.lantern1')
        assert saved and 'PRIVATE-ORIGINAL' in saved
        assert p.evaluate("course.length===30&&new Set(course.map(x=>x.section)).size===6&&course.every(x=>x.steps.length===3)")
        p.click('#tutorialStart')
        p.locator('#courseModal').wait_for()
        p.screenshot(path='/tmp/guide-desktop.png')
        exported=None
        for i in range(30):
            title=p.evaluate('i=>course[i].title',i)
            print('Lesson',i+1,title,flush=True)
            p.click('[data-lesson="'+str(i)+'"]')
            p.click('#tryLesson')
            f=p.locator('#practiceModal iframe').element_handle().content_frame()
            f.wait_for_selector('#checkExercise')
            assert f.evaluate('i=>practice.id===i&&tab===course[i].tab',i),i
            f.click('#checkExercise')
            assert f.locator('#practiceResult').get_attribute('data-passed')=='false',('already passed',i,title)
            result=do_lesson(f,i)
            if result:
                exported=result
            f.click('#checkExercise')
            assert f.locator('#practiceResult').get_attribute('data-passed')=='true',(i,title,f.locator('#practiceResult').inner_text())
            p.wait_for_function('courseDone.size==='+str(i+1))
            if i==0:
                f.click('#resetExercise')
                f.click('#checkExercise')
                assert f.locator('#practiceResult').get_attribute('data-passed')=='false'
            p.click('#exitPractice')
            p.wait_for_selector('#practiceModal iframe',state='detached')
            assert p.evaluate("saved=>idx===2&&project.name==='PRIVATE-ORIGINAL'&&localStorage.lantern1===saved",saved)
            assert not errors,errors
        p.goto('about:blank')
        p.set_content(exported)
        assert p.evaluate('playing&&!practice&&!!fixed')
        assert not p.locator('#tutorialStart').is_visible()
        p.locator('#actions button').first.click()
        assert p.evaluate('idx===1')
        assert not errors,errors
        b.close()
    server.shutdown()
    server.server_close()
    print('PASS 30 lessons, storage isolation and exported player')

if __name__=='__main__':
    main()
