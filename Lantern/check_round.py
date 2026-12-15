"""Offline challenge tests in the editor, downloaded HTML and the APK reader assets."""
import json
from pathlib import Path
import sys
from check_android import HOME, packaged
from check_cutout import editor
from check_game import enable, accept_saved, play_both


def solve(p,code='142',keys=False):
    for n in code:
        if keys:
            p.keyboard.press(n)
        else:
            p.click('[data-symbol="'+n+'"]')
    p.click('#tryPuzzle')


def choose(p,index=0):
    p.locator('#actions button').nth(index).click()


def left(p):
    return int(p.get_attribute('#puzzleMeter','data-left'))


def configure(p):
    enable(p)
    p.locator('.puzzleSetup summary').first.click()
    p.locator('.togglePuzzle').first.click()
    p.fill('.puzzleGoal','142')
    p.select_option('.puzzleLimit','2')
    accept_saved(p)


def limits(p):
    initial=p.evaluate('JSON.stringify(project)')
    choose(p)
    assert left(p)==2
    p.keyboard.press('1')
    assert p.is_disabled('#tryPuzzle')
    p.keyboard.press('Escape')
    choose(p)
    solve(p,'241')
    assert left(p)==1
    p.keyboard.press('Escape')
    choose(p)
    assert left(p)==1
    solve(p,'114',True)
    assert left(p)==0 and p.is_disabled('#tryPuzzle')
    p.keyboard.press('2')
    assert p.evaluate("idx===0&&total===0&&puzzleMisses.get('0/0')===2")
    p.keyboard.press('Escape')
    choose(p)
    assert left(p)==0 and p.is_disabled('[data-symbol="1"]')
    p.keyboard.press('Escape')
    p.evaluate('start()')
    choose(p)
    assert left(p)==2
    solve(p,keys=True)
    assert p.evaluate('total===2&&idx===1&&!puzzleMisses.size')
    assert initial==p.evaluate('JSON.stringify(project)')


def test_limits():
    with editor() as (p,_):
        configure(p)
        assert p.evaluate("""()=>[0,10,-1,1.2,'2'].every(limit=>
          !validPuzzle({...current().puzzles[0],limit}))""")
        raw=p.evaluate('JSON.stringify(encodeProject(project))')
        play_both(p,limits)
    print('PASS attempt limits • cancel, keyboard, taps, exhaustion and restart in both players',flush=True)
    return raw


def test_phone(apk,raw):
    assets=packaged(apk)
    with editor() as (p,_):
        p.set_viewport_size({'width':360,'height':740})
        def serve(route):
            url=route.request.url
            assert url.startswith(HOME)
            path=url[len(HOME):]
            mime={'html':'text/html','css':'text/css','js':'application/javascript','lantern':'application/json'}[path.split('.')[-1]]
            route.fulfill(body=assets[path],content_type=mime+';charset=utf-8')
        p.route('**/*',serve)
        p.goto(HOME+'index.html')
        p.wait_for_selector('#open:enabled')
        with p.expect_file_chooser() as f:
            p.click('#open')
        f.value.set_files({'name':'round.json','mimeType':'application/json','buffer':raw.encode()})
        p.wait_for_function("document.querySelector('#status').textContent.includes('تم فتح')")
        def launch():
            p.click('#play')
            frame=p.locator('#theater iframe').element_handle().content_frame()
            frame.wait_for_selector('#actions button')
            return frame
        def restart():
            p.click('#exit')
            p.reload()
            p.wait_for_selector('#play:enabled')
            return launch()
        frame=launch()
        choose(frame)
        solve(frame,'214')
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.misses?.[0]?.[1]===1")
        frame=restart()
        choose(frame)
        assert left(frame)==1
        solve(frame)
        assert frame.evaluate('idx===1&&total===2')
    print('PASS APK assets • remaining attempts survive restart',flush=True)


if __name__=='__main__':
    raw=test_limits()
    if len(sys.argv)>1:
        test_phone(sys.argv[1],raw)
