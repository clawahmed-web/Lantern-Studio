from check_drafts import studio,download,player
from pathlib import Path
import json
raw='مشهد: مقدمة\nالبداية\nمشهد: خاص\nخاص-٣١٢\nمشهد: ختام\nأضأنا الطريق'
with studio(raw,phone=True) as p:
    initial=p.evaluate('JSON.stringify(project.scenes)')
    p.click('#approveDrafts')
    p.locator('.acceptRow input').nth(2).check()
    p.click('#reviewSelection')
    assert p.locator('#selectionReport details').count()==2
    chosen=download(p,'#downloadSelection')
    assert 'خاص-٣١٢' not in chosen
    p.check('#connectDrafts')
    p.once('dialog',lambda d:d.dismiss())
    p.click('#addSelection')
    assert p.evaluate('JSON.stringify(project.scenes)')==initial
    p.once('dialog',lambda d:d.accept())
    p.click('#addSelection')
    assert p.evaluate('idx===7&&project.scenes.length===9&&current().choices[0][2]===8')
    p.click('#undoEdit')
    assert p.evaluate('JSON.stringify(project.scenes)')==initial
    p.click('#redoEdit')
    assert p.evaluate('project.scenes[0].choices.at(-1)[2]===7')
    with p.expect_download() as d:p.evaluate('saveFile()')
    saved=json.loads(Path(d.value.path()).read_text())
    assert saved['scriptDraft']==raw and saved['scenes'][7]['choices'][0][2]==saved['scenes'][8]['sceneId']
    with p.expect_download() as d:p.evaluate('exportStory()')
    html=Path(d.value.path()).read_text()
    assert 'خاص-٣١٢' not in html
    player(p,chosen)
    p.locator('#actions button').first.click()
    assert p.evaluate('idx===1') and p.text_content('#dialog')=='أضأنا الطريق'
    player(p,html)
    p.locator('#actions button').last.click()
    assert p.evaluate('idx===7')
    p.locator('#actions button').first.click()
    assert p.evaluate('idx===8&&!current().choices.length')
with studio(raw) as p:
    p.click('#draftRoutes summary');p.click('#suggestRoutes')
    p.click('#approveDrafts');p.click('#reviewSelection')
    assert 'مستبعد' in p.text_content('#selectionReport') and not p.locator('#addSelection').count()
    p.get_by_text('تحديد الكل',exact=True).click()
    p.click('#reviewSelection')
    assert p.is_visible('#addSelection')
    p.locator('.acceptRow input').nth(1).uncheck()
    assert not p.locator('#addSelection').count()
with studio('''مشهد: شارع
نور: اهلا
سليم: مرحبًا
Scene: Home
end
مشهد: بحر
تمام''') as p:
    p.click('#draftCast summary');p.click('#distribute')
    p.click('#draftDialogue summary');p.click('#draftPropose')
    p.locator('.draftLine').first.fill('أضئ المصباح')
    p.click('#draftRoutes summary');p.click('#suggestRoutes')
    p.locator('.scriptTool').last.select_option('take')
    p.locator('.scriptItem').last.fill('مصباح')
    p.click('#approveDrafts')
    p.get_by_text('تحديد الكل',exact=True).click()
    p.click('#reviewSelection')
    p.check('#connectDrafts')
    p.once('dialog',lambda d:d.accept())
    p.click('#addSelection')
    assert p.evaluate('project.scenes.length===10')
    with p.expect_download() as d:p.evaluate('saveFile()')
    data=Path(d.value.path()).read_bytes()
    p.once('dialog',lambda d:d.accept())
    p.set_input_files('#loadFile',dict(name='test.json',mimeType='application/json',buffer=data))
    p.wait_for_function('idx===0&&project.scenes.length===10')
    with p.expect_download() as d:p.evaluate('exportStory()')
    html=Path(d.value.path()).read_text()
    player(p,html)
    p.locator('#actions button').last.click()
    p.wait_for_function("stage3?.drawCount()>0")
    assert p.evaluate("current().cast.length===2&&current().world==='street'&&current().camera.eye[2]===95")
    assert 'أضئ المصباح' in p.text_content('#dialog')
    p.locator('#actions button').last.click()
    assert p.evaluate("idx===9&&bag.has('مصباح')&&current().world==='sea'")
with studio(raw) as p:
    p.keyboard.press('Escape')
    p.wait_for_function("!$('draftBoard')")
    p.click('#tutorialStart')
    p.click('[data-lesson="2"]')
    p.click('#tryLesson')
    f=p.locator('#practiceModal iframe').element_handle().content_frame()
    f.click('#scriptPanel summary')
    f.click('#splitDraft')
    f.locator('.draftTab').nth(1).click()
    f.click('#approveDrafts');f.click('#reviewSelection')
    p.once('dialog',lambda d:d.accept())
    f.click('#addSelection')
    assert f.evaluate('course[2].check(current())&&idx===7')
    assert p.evaluate('project.scenes.length===7&&project.scriptDraft')==raw
print('PASS selected-only review, refusal, insert, undo, stable links, rejected targets and private text exclusion')
