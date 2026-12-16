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


def station_setup(p):
    p.evaluate("""()=>{
        project.name='محطتان'
        project.scenes=[
          Object.assign(scene(['مدخل','',0,[['تقدم',3,1]]]),{gameCheckpoint:true,
              pickups:[{name:'خريطة',icon:'book',x:55,y:40}],once:[true],keyModes:['give']}),
          Object.assign(scene(['المخيم','',0,[['معبر',7,2]]]),{
              tools:[{name:'خريطة',mode:'use'}],keyModes:['use']}),
          Object.assign(scene(['المغارة','',0,[['لغز',5,3]]]),{
              puzzles:[{goal:'142',limit:1,prompt:'دليل'}],
              pickups:[{name:'نجمة',icon:'star',x:45,y:45}]}),
          scene(['المنارة'])]
        idx=1;render();openTab(3)
    }""")
    p.click('#gamePanel summary')
    p.check('#gameCheckpoint')
    assert p.evaluate("current().gameCheckpoint===true")
    raw=p.evaluate('JSON.stringify(encodeProject(project))')
    p.evaluate("data=>{project=readProject(data);idx=0;render()}",raw)
    return raw


def enter_cave(p):
    p.click('.loot')
    choose(p)
    assert p.evaluate("idx===1&&bag.has('خريطة')&&gameStation.at===1&&hasKey&&total===3")
    choose(p)
    p.click('.loot')
    assert p.evaluate('idx===2&&!hasKey&&total===10&&bag.size===1')


def station_failure(p):
    choose(p)
    assert 'المخيم' in p.inner_text('#puzzleMeter')
    solve(p,'141')
    assert p.is_visible('#stationStatus')
    assert p.evaluate("""idx===1&&gameStation.at===1&&total===3&&hasKey&&bag.has('خريطة')&&
          !bag.has('نجمة')&&claimed.has(project.scenes[0].choices[0])&&takenLoot.size===1""")
    choose(p)
    assert p.is_visible('.loot')
    choose(p)
    assert left(p)==1
    solve(p)
    assert p.evaluate('idx===3&&total===15')
    p.evaluate('start()')
    assert p.evaluate('gameStation.at===0&&total===0&&!hasKey&&!bag.size')


def test_station():
    with editor() as (p,_):
        data=station_setup(p)
        def verify(p):
            before=p.evaluate('JSON.stringify(project)')
            enter_cave(p)
            station_failure(p)
            assert p.evaluate('JSON.stringify(project)')==before
            assert p.evaluate("!validStation({...gameStation,at:99})")
        play_both(p,verify)
    print('PASS station • latest safe scene, score, key, tools, spent rewards, restart, export',flush=True)
    return data


def hints_path(p):
    choose(p)
    assert not p.text_content('#puzzleHints') and p.is_hidden('#puzzleHints')
    solve(p,'111')
    assert p.is_hidden('#puzzleHints')
    solve(p,'222')
    assert p.is_visible('#puzzleHints') and p.locator('#puzzleHints p').count()==1
    assert '<b>الشمس</b>' in p.inner_text('#puzzleHints')
    assert not p.locator('#puzzleHints span b').count()
    assert 'مرساة' not in p.inner_text('#puzzleHints')
    p.keyboard.press('Escape')
    choose(p)
    assert p.is_visible('#puzzleHints')
    solve(p,'333')
    assert 'مرساة' in p.inner_text('#puzzleHints')
    assert p.locator('#puzzleHints p').count()==2
    solve(p)
    assert p.evaluate('total===2&&idx===1')
    p.evaluate('start()')
    choose(p)
    assert p.is_hidden('#puzzleHints')
    p.keyboard.press('Escape')


def test_hints():
    with editor() as (p,_):
        configure(p)
        p.select_option('.puzzleLimit','4')
        p.fill('.puzzleHint2','<b>الشمس</b>')
        p.fill('.puzzleHint3','مرساة')
        accept_saved(p)
        assert p.evaluate("!validPuzzle({...current().puzzles[0],hint2:'x'.repeat(161)})")
        play_both(p,hints_path)
    print('PASS hints • delayed text, extra clue, cancel and reset in both players',flush=True)


def scoring(p):
    choose(p)
    solve(p,'111')
    assert p.evaluate('total===0&&!claimed.size')
    solve(p)
    assert p.evaluate('idx===0&&total===5&&claimed.size===1')
    choose(p)
    assert 'من قبل' in p.inner_text('#puzzleReward')
    solve(p)
    assert p.evaluate('total===5&&claimed.size===1')
    choose(p,1)
    assert 'من قبل' not in p.inner_text('#puzzleReward')
    solve(p)
    assert p.evaluate('total===12&&claimed.size===2')
    for _ in range(2):
        choose(p,2)
        solve(p)
    assert p.evaluate('total===8&&claimed.size===2')
    for _ in range(2):
        choose(p,3)
    assert p.evaluate('total===14&&claimed.size===2')
    p.evaluate('start()')
    choose(p)
    solve(p)
    assert p.evaluate('total===5&&claimed.size===1')


def test_rewards():
    with editor() as (p,_):
        p.evaluate("""()=>{
          project.scenes=[scene(['تحديات','',0,[['أ',5,0],['ب',7,0],['تكلفة',-2,0],['عادي',3,0]]])]
          current().puzzles=Array.from({length:3},()=>({goal:'142',prompt:'نفس الحل'}))
          current().gameCheckpoint=true
          current().walkSpeed=24
          idx=0;render();openTab(3)
        }""")
        assert p.locator('.rewardOnce').first.is_checked()
        assert p.locator('.rewardOnce').first.is_disabled()
        assert p.locator('.rewardOnce').last.is_enabled()
        accept_saved(p)
        data=p.evaluate('JSON.stringify(encodeProject(project))')
        play_both(p,scoring)
    print('PASS scoring • identical puzzles, replay, normal choices, costs, new round, export',flush=True)
    return data


def report_path(p):
    before=p.evaluate('JSON.stringify(project)')
    p.set_viewport_size({'width':360,'height':740})
    choose(p,0)
    choose(p,0)
    p.click('#roundOpen')
    assert p.locator('#roundSteps li').count()==2
    assert p.inner_text('#roundScore')=='٤'
    assert p.inner_text('#roundCount')=='٢'
    assert p.inner_text('#roundErrors')=='٠'
    assert 'طريق طويل' in p.inner_text('#roundSteps')
    assert p.evaluate("document.querySelector('#roundSheet').scrollWidth<=document.querySelector('#roundSheet').clientWidth")
    p.keyboard.press('Escape')
    p.wait_for_selector('#roundSheet',state='detached')
    assert p.evaluate('idx===2&&total===4')
    p.click('#roundOpen')
    p.click('#roundReplay')
    assert p.evaluate('idx===0&&total===0&&!roundTrail.steps.length')
    choose(p,1)
    p.click('#roundOpen')
    assert p.locator('#roundSteps li').count()==1
    assert p.inner_text('#roundScore')=='١'
    assert 'طريق طويل' not in p.inner_text('#roundSteps')
    assert 'مختصر' in p.inner_text('#roundSteps')
    assert p.evaluate('JSON.stringify(project)')==before
    p.click('#roundReplay')
    assert p.evaluate("""()=>{
      for(let i=0;i<202;i++)recordStep(0,1,2,1)
      const ok=validTrail(roundTrail)&&roundTrail.steps.length===200&&roundTrail.count===202
      start()
      return ok&&!validTrail({count:1,returns:0,steps:[[0,999,2,1]]})
    }""")
    p.set_viewport_size({'width':1240,'height':860})


def test_report():
    with editor() as (p,_):
        p.evaluate("""()=>{
          project.scenes=[scene(['البداية','',0,[['طريق طويل',5,1],['مختصر',1,2]]]),
          scene(['الممر','',0,[['عبور',-1,2]]]),scene(['الوصول'])]
          idx=0;render()
        }""")
        enable(p)
        p.select_option('#gameResults','off')
        p.evaluate('play(true)')
        choose(p,1)
        assert not p.locator('#roundOpen').count()
        p.evaluate('play(false);openTab(3)')
        p.select_option('#gameResults','on')
        accept_saved(p)
        play_both(p,report_path)
    print('PASS report • opt-in, layout, fresh paths, 200-step cap, restart, export',flush=True)


def test_phone(apk,raw,station,rewards):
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
        def load(raw):
            with p.expect_file_chooser() as f:
                p.click('#open')
            f.value.set_files({'name':'round.json','mimeType':'application/json','buffer':raw.encode()})
            p.wait_for_function("document.querySelector('#status').textContent.includes('تم فتح')")
        load(raw)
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
        p.click('#exit')
        extended=json.loads(station)
        extended['scenes'][2]['puzzles'][0]['hint2']='تذكّر الشمس'
        load(json.dumps(extended))
        frame=launch()
        enter_cave(frame)
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.picked?.length===2")
        frame=restart()
        choose(frame)
        solve(frame,'111')
        assert frame.evaluate('idx===1')
        choose(frame)
        choose(frame)
        solve(frame,'111')
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.errors?.[0]?.[1]===2")
        frame=restart()
        choose(frame)
        choose(frame)
        assert 'تذكّر الشمس' in frame.inner_text('#puzzleHints') and left(frame)==1
        solve(frame)
        assert frame.evaluate('idx===3&&total===15')
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.total===15")
        frame=restart()
        frame.click('#roundOpen')
        assert frame.inner_text('#roundScore')=='١٥'
        assert frame.inner_text('#roundErrors')=='٢'
        assert frame.locator('#roundSteps li').count()==7
        assert frame.inner_text('#roundCount')=='٥'
        assert 'عودة بعد نفاد' in frame.inner_text('#roundSteps')
        frame.click('#roundReplay')
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.trail?.count===0")
        p.click('#exit')
        load(rewards)
        frame=launch()
        choose(frame)
        solve(frame)
        p.wait_for_function("JSON.parse(localStorage.getItem(markKey('project')))?.point.total===5")
        frame=restart()
        assert frame.evaluate('total===5&&claimed.size===1&&validStation(gameStation)')
        choose(frame)
        solve(frame)
        assert frame.evaluate('total===5')
    print('PASS APK assets • attempts, station, hints, awards and round results survive restart',flush=True)


if __name__=='__main__':
    raw=test_limits()
    station=test_station()
    test_hints()
    rewards=test_rewards()
    test_report()
    if len(sys.argv)>1:
        test_phone(sys.argv[1],raw,station,rewards)
