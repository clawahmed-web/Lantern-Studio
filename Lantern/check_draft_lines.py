from check_drafts import studio,preview,download,player
with studio('مشهد: ليل\nنور: ضوء بعيد\nAlex: الهروب\nنور: نهاية غير منشورة') as p:
    p.click('#draftCast summary');p.click('#distribute')
    p.click('#draftDialogue summary');p.click('#draftPropose')
    assert p.locator('.draftLine').first.input_value()=='ضوء بعيد'
    p.locator('.draftLine').first.fill('سننتظر <هنا>')
    p.locator('.lineUp').last.click()
    assert preview(p).text_content('#dialog').startswith('Alex — الهروب')
    p.locator('.omitActor').last.click()
    assert p.locator('.draftLine').count()==1
    assert p.locator('.draftLine').first.input_value()=='سننتظر <هنا>'
    p.locator('.draftLine').first.fill(' ')
    p.click('#draftPreview')
    assert 'أكمل' in p.text_content('.draftResult') and not p.locator('#draftBoard iframe').count()
    p.locator('.draftLine').first.fill('سننتظر <هنا>')
    html=download(p)
    assert all(word not in html for word in ['الهروب','نهاية غير منشورة','ضوء بعيد'])
    assert 'نهاية غير منشورة' in p.evaluate('project.scriptDraft')
    player(p,html)
    assert p.text_content('#dialog')=='نور — سننتظر <هنا>'
    assert p.evaluate('current().cast.length===1&&current().lines.length===1')
print('PASS script-sourced dialogue, ordering, removed speaker, validation and offline captions')
