"""Exercise the authoring UI, saved project and a standalone game entirely offline."""
from check_cutout import editor
from check_joints import player
from pathlib import Path


def unlock_panel(p):
    p.evaluate('openTab(3)')
    if not p.evaluate("document.querySelector('#gamePanel').open"):
        p.click('#gamePanel summary')


def enable(p):
    unlock_panel(p)
    p.select_option('#walkSpeed','24')
    assert p.evaluate('current().walkSpeed===24')
    p.click('#gameHelp summary')
    assert 'WASD' in p.inner_text('#gameHelp')


def accept_saved(p):
    with p.expect_download() as d:
        p.evaluate('saveFile()')
    raw = Path(d.value.path()).read_text()
    p.evaluate('raw=>{project=readProject(raw);idx=0;render()}', raw)
    assert p.evaluate("current().walkSpeed===24")
    assert p.evaluate("""()=>{
       const bad=structuredClone(project)
       bad.scenes[0].walkSpeed=-1
       try{validateProject(bad);return false}catch{return true}
    }""")


def movement(p):
    p.wait_for_selector('#gamePad')
    origin=p.evaluate('JSON.stringify(project)')
    assert p.evaluate("""()=>{
      const mag=(x,y)=>Math.hypot(...walkVector(x,y,24,.05))
      return Math.abs(mag(1,1)-mag(1,0))<1e-8 && mag(0,0)===0 &&
        Math.abs(walkVector(1,0,24,.05)[0]*2-walkVector(1,0,24,.025)[0]*4)<1e-8
    }""")
    p.keyboard.down('ArrowRight')
    p.wait_for_function('controller.body.x>current().x+1')
    p.keyboard.up('ArrowRight')
    x=p.evaluate('controller.body.x')
    assert p.evaluate("parseFloat(document.querySelector('#hero').style.left)")>35
    p.wait_for_timeout(95)
    assert p.evaluate('controller.body.x')==x
    p.keyboard.down('w')
    p.wait_for_function('controller.body.y<current().y')
    p.evaluate("window.dispatchEvent(new Event('blur'))")
    p.keyboard.up('w')
    assert not p.locator('#gamePad .pressed').count()
    p.set_viewport_size({'width':390,'height':844})
    assert p.evaluate("""()=>[...document.querySelectorAll('#gamePad button')].every(b=>{
     const r=b.getBoundingClientRect()
     return r.width>=48&&r.height>=48&&document.elementFromPoint(r.x+24,r.y+24)===b
    })""")
    button=p.locator('#gamePad button').first.bounding_box()
    p.mouse.move(button['x']+24,button['y']+24)
    p.mouse.down()
    p.wait_for_function('controller.body.x<'+str(x))
    p.mouse.up()
    session=p.context.new_cdp_session(p)
    session.send('Emulation.setTouchEmulationEnabled',{'enabled':True,'maxTouchPoints':2})
    x=p.evaluate('controller.body.x')
    session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':button['x']+24,'y':button['y']+24}]})
    session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    p.wait_for_function('controller.body.x<'+str(x))
    session.detach()
    assert p.evaluate('JSON.stringify(project)')==origin
    p.evaluate('start()')
    assert p.evaluate('controller.body.x===current().x&&controller.body.y===current().y')
    p.locator('#actions button').first.click()
    assert p.evaluate("idx===1 && !controller && !document.querySelector('#gamePad')")
    p.set_viewport_size({'width':1240,'height':860})


def play_both(p, check):
    p.evaluate('play(true)')
    check(p)
    p.evaluate('play(false)')
    assert p.evaluate("!controller&&!document.querySelector('#gamePad')")
    html=player(p)
    assert 'function gamePanel' not in html and 'const gameGuide' not in html
    check(p)


def test_movement():
    with editor() as (p,_):
        assert p.evaluate('current().walkSpeed==null')
        enable(p)
        accept_saved(p)
        play_both(p,movement)
    with editor() as (p,_):
        p.evaluate("Object.assign(current(),{world:'stage',y:81,walkSpeed:24});play(true)")
        assert p.evaluate("!!stage3?.canvas.isConnected")
        feet=p.evaluate("stage3.foot('base-actor')")
        assert feet and 0<feet['x']<100 and 0<feet['y']<100
        p.keyboard.down('a')
        p.wait_for_function('controller.body.x<34')
        p.keyboard.up('a')
        assert p.evaluate("current().x===35 && current().y===81")
        p.evaluate("play(false)")
        assert p.evaluate("current().x===35 && current().y===81")
    print('PASS movement • author, keys, direction pad, reset, 3D stage and export',flush=True)


def test_portal():
    with editor() as (p,_):
        unlock_panel(p)
        p.locator('.zoneToggle').first.click()
        p.locator('.zoneEntry').first.select_option('enter')
        p.locator('[data-zone="0x"]').fill('40')
        p.locator('[data-zone="0y"]').fill('78')
        assert p.evaluate('current().walkSpeed===24')
        accept_saved(p)
        def verify(p):
            assert p.locator('.portal').count()==1
            p.keyboard.down('ArrowRight')
            p.wait_for_function('idx===1')
            p.keyboard.up('ArrowRight')
            assert p.evaluate('total===2&&!controller')
            p.evaluate("""()=>{
                project.scenes[0].keyModes=['need']
                window.hits=0
                const choose=chooseScene
                chooseScene=(...args)=>{hits++;choose(...args)}
                start()
            }""")
            p.keyboard.down('ArrowRight')
            p.wait_for_function('controller.body.x>50')
            p.keyboard.up('ArrowRight')
            assert p.evaluate('hits===1&&idx===0&&total===0')
            p.keyboard.down('ArrowLeft')
            p.wait_for_function('controller.body.x<36')
            p.keyboard.up('ArrowLeft')
            p.keyboard.down('ArrowRight')
            p.wait_for_function('hits===2')
            p.keyboard.up('ArrowRight')
            assert p.evaluate('idx===0&&total===0')
            p.evaluate("delete project.scenes[0].keyModes")
        play_both(p,verify)
    print('PASS portals • entry, re-entry, locked route, reward, save, export',flush=True)


def test_pickups():
    with editor() as (p,_):
        p.evaluate("""()=>{
            project.scenes=[scene(['A','',0,[['open',2,1]]]),scene(['B','',0,[['back',0,0]]])]
            render()
        }""")
        enable(p)
        p.click('#lootPanel summary')
        p.fill('#lootName','بوصلة')
        p.select_option('#lootIcon','compass')
        p.click('#addLoot')
        p.locator('[data-loot-axis="0y"]').fill('88')
        p.fill('#lootName','بوصلة')
        p.click('#addLoot')
        assert p.locator('.loot').count()==1
        p.fill('.toolName','بوصلة')
        p.select_option('.toolAction','use')
        accept_saved(p)
        assert p.evaluate("current().pickups[0].y===88")
        def verify(p):
            pick=p.locator('#actions button').first
            pick.click()
            assert p.evaluate('idx===0&&!bag.size')
            p.keyboard.down('ArrowRight')
            p.wait_for_function("bag.has('بوصلة')")
            p.keyboard.up('ArrowRight')
            assert p.evaluate('bag.size===1&&takenLoot.size===1') and not p.locator('.loot').count()
            pick.click()
            assert p.evaluate('idx===1&&total===2&&!bag.size')
            pick.click()
            assert p.evaluate('idx===0&&!bag.size') and not p.locator('.loot').count()
            p.evaluate('start()')
            assert p.evaluate('!takenLoot.size')
            p.click('.loot')
            assert p.evaluate("bag.has('بوصلة')&&bag.size===1")
        play_both(p,verify)
    print('PASS loot • walk, collect by click, consume, no duplicate, reset, export',flush=True)


def test_puzzle():
    with editor() as (p,_):
        enable(p)
        p.locator('.puzzleSetup summary').first.click()
        p.locator('.togglePuzzle').first.click()
        p.fill('.puzzlePrompt','رتّب المرسى')
        p.fill('.puzzleGoal','١٤٢')
        assert p.evaluate("current().puzzles[0].goal==='142'")
        p.fill('.puzzleGoal','90')
        assert p.evaluate("current().puzzles[0].goal==='142'")
        accept_saved(p)
        def verify(p):
            p.set_viewport_size({'width':390,'height':844})
            first=p.locator('#actions button').first
            first.click()
            assert p.is_disabled('#tryPuzzle')
            p.keyboard.press('1')
            p.keyboard.press('Escape')
            assert p.evaluate("idx===0 && total===0 && !document.querySelector('#gamePuzzle')")
            first.click()
            assert p.evaluate("document.querySelector('#gamePuzzle').scrollWidth<=document.querySelector('#gamePuzzle').clientWidth")
            for k in '241':
                p.click('[data-symbol="'+k+'"]')
            p.click('#tryPuzzle')
            assert p.evaluate('idx===0&&total===0') and p.is_disabled('#tryPuzzle')
            assert 'مختلف' in p.inner_text('#puzzleFeedback')
            for k in ['1','4','3','Backspace','2']:
                p.keyboard.press(k)
            p.click('#tryPuzzle')
            assert p.evaluate("idx===1&&total===2&&!document.querySelector('#gamePuzzle')")
            p.set_viewport_size({'width':1240,'height':860})
        play_both(p,verify)
    print('PASS puzzle • reversed order, correction, escape, keyboard, touch controls, export',flush=True)


def harbor_path(p):
    keyboard=(p.page if hasattr(p,"page") else p).keyboard
    go=p.locator('#actions button')
    assert p.locator('#gamePad').count()==1 and p.is_visible('.loot')
    go.first.click()
    assert p.evaluate('idx===1&&!bag.size')
    assert go.first.is_hidden() and go.last.is_visible()
    p.evaluate('chooseScene(current(),current().choices[0])')
    assert p.evaluate('idx===1&&!document.querySelector("#gamePuzzle")')
    go.last.click()
    keyboard.down('ArrowRight')
    p.wait_for_function('idx===1')
    keyboard.up('ArrowRight')
    assert p.evaluate('idx===1&&bag.has("بوصلة")')
    assert go.first.is_visible()
    go.first.click()
    for k in '142':
        keyboard.press(k)
    p.click('#tryPuzzle')
    assert p.evaluate('idx===2&&total===5')
    p.evaluate('start()')
    assert p.evaluate('!bag.size&&total===0&&idx===0')


def test_replies():
    with editor() as (p,_):
        enable(p)
        p.click('#lootPanel summary')
        p.fill('#lootName','بوصلة')
        p.click('#addLoot')
        p.locator('.toolName').first.fill('بوصلة')
        p.locator('.toolAction').first.select_option('need')
        p.locator('.revealReply').first.check()
        p.locator('.zoneToggle').first.click()
        accept_saved(p)
        def verify(p):
            first=p.locator('#actions button').first
            assert first.is_hidden() and p.is_hidden('.zone')
            p.click('.loot')
            assert first.is_visible() and p.is_visible('.zone')
            first.click()
            assert p.evaluate('idx===1&&total===2')
            p.evaluate('start()')
            assert first.is_hidden()
        play_both(p,verify)
    with editor() as (p,_):
        unlock_panel(p)
        saved=p.evaluate('JSON.stringify(project)')
        p.click('#harborDemo')
        f=p.locator('#practiceModal iframe').element_handle().content_frame()
        f.wait_for_selector('#gamePanel')
        f.evaluate('play(true)')
        harbor_path(f)
        f.evaluate('play(false)')
        p.click('#exitPractice')
        assert p.evaluate('JSON.stringify(project)')==saved
        p.evaluate('project=harborGame();idx=0;render()')
        html=player(p)
        assert 'function harborGame' not in html
        harbor_path(p)
    print('PASS replies • hidden paths, inventory, isolated practice and playable export',flush=True)


def export_harbor():
    private=Path('private')
    private.mkdir(exist_ok=True)
    with editor() as (p,_):
        p.evaluate('project=harborGame();idx=0;render()')
        with p.expect_download() as d:
            p.evaluate('saveFile()')
        (private/'Harbor.json').write_bytes(Path(d.value.path()).read_bytes())
        html=player(p)
        harbor_path(p)
        (private/'Harbor.html').write_text(html)
        p.set_viewport_size({'width':1152,'height':680})
        p.screenshot(path=str(private/'Harbor.png'))
if __name__=='__main__':
    test_movement()
    test_portal()
    test_pickups()
    test_puzzle()
    test_replies()
