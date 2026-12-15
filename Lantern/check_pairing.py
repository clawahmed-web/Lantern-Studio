"""Test the bundled phone UI, author and clean exports with no external requests."""
from pathlib import Path
import sys
from build_story import payload
from check_android import HOME, packaged
from check_cutout import editor
from check_joints import player
from sync_pair import embed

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
    # Further checks with an enabled session.
    page.click('#pairClose')
    assert page.evaluate('!localPair.panel && !localPair.session')
    assert not page.locator('#pairPanel').count()

def run(apk):
    studio = Path('Studio.html').read_text()
    assert studio == embed(studio)
    assets = packaged(apk)
    with editor() as (page,_):
        page.evaluate('openTab(4)')
        before = page.evaluate('JSON.stringify(project)')
        check_gate(page, True)
        assert page.evaluate('JSON.stringify(project)') == before
        html = player(page)
        for text in (html,assets['Story.html'].decode()):
            assert 'LanternPair' not in text and 'pairPanel' not in text and 'openPair' not in text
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
        page.click('#play')
        stage = page.frame_locator('#theater iframe')
        stage.locator('#actions button').first.click()
        assert 'جسر الريح' in stage.locator('#title').inner_text()
        assert not stage.locator('#openPair,#pairPanel').count()
        page.click('#exit')
    print('PASS pairing • opt-in, reset, Android library, independent story, editor and clean export')

if __name__=='__main__':
    run(sys.argv[1])
