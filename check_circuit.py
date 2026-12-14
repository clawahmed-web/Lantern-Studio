from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as w:
    b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_default_timeout(6000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.set_content(Path('Studio.html').read_text())
    p.click('#openExamples')
    p.click('[data-example=ohm]')
    frame=p.locator('#practiceModal iframe').element_handle().content_frame()
    frame.wait_for_selector('#ohmAmp')
    assert frame.text_content('#ohmAmp')=='1 A'
    p.click('#exitPractice')
    p.click('#examplesModal .courseTop button')
    p.evaluate('project=circuitLesson();idx=total=tab=0;render()')
    def pick(i=0):
        p.locator('#actions button').nth(i).click()
    def check():
        submit=p.locator('#actions button').first
        assert submit.is_disabled() and p.text_content('#ohmAmp')=='1 A'
        assert p.get_attribute('#ohmR','min')=='1'
        p.fill('#ohmR','2')
        assert p.text_content('#ohmAmp')=='3 A' and submit.is_disabled()
        p.fill('#ohmV','4')
        assert submit.is_enabled()
        p.click('#ohmReset')
        assert submit.is_disabled() and p.text_content('#ohmAmp')=='1 A'
        p.fill('#ohmV','12')
        assert p.text_content('#ohmReadout')=='12 V / 6 Ω = 2 A' and submit.is_enabled()
        pick()
        pick(1)
        assert p.evaluate('idx===3&&total===1')
        pick()
        pick()
        assert p.evaluate('idx===2&&total===2')
        pick()
        assert p.evaluate('idx===0&&total===0') and submit.is_disabled()
    check()
    with p.expect_download() as d:
        p.evaluate('exportStory()')
    p.goto('about:blank')
    p.set_content(Path(d.value.path()).read_text())
    for width,height in [(1280,720),(390,810),(810,390)]:
        p.set_viewport_size(dict(width=width,height=height))
        assert p.evaluate("$('sky').scrollWidth<=$('sky').clientWidth+1")
        if width==390:p.screenshot(path='/tmp/ohm-portrait.png')
        check()
    assert not errors,errors
    print('PASS circuit')
