from check_drafts import studio,select,preview,download,player
with studio('مشهد: المسرح\nنور: هنا\nمشهد: المدينة\nعادت\nScene: Stage\nنور: وجدتها!') as p:
    assert 'عامة' in p.text_content('#shotHint')
    f=preview(p)
    f.wait_for_function('stage3?.drawCount()>0')
    assert f.evaluate("current().camera.eye[2]===126.5")
    select(p,2)
    assert 'متوسطة' in p.text_content('#shotHint')
    p.select_option('#draftSet','blank')
    assert p.is_disabled('#draftShot')
    p.select_option('#draftSet','room')
    assert 'عامة' in p.text_content('#shotHint')
    p.select_option('#draftSet','stage')
    assert 'متوسطة' in p.text_content('#shotHint')
    p.select_option('#draftShot','wide')
    select(p,0);select(p,2)
    assert p.input_value('#draftShot')=='wide'
    p.select_option('#draftShot','')
    html=download(p)
    player(p,html)
    p.wait_for_function('stage3?.drawCount()>0')
    assert p.evaluate("current().camera.eye[2]===71&&current().world==='stage'")
    assert float(p.get_attribute('#sky canvas','data-distance'))<73
    assert p.text_content('#dialog')=='نور: وجدتها!'
print('PASS first visit, dialogue return, override, blank fallback and real cameras offline')
