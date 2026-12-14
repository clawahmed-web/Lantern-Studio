"""Scene-to-set matching, saved sets and fallback. Exercise an exported scene."""
from check_drafts import studio,select,preview,download,player
import json
from pathlib import Path
with studio('مشهد: شارع المدينة\nمرحبا\nScene 2: Outer space\nHi\nالمشهد ٣: الأفق البعيد\nسطر خاص') as p:
    assert 'الشارع' in p.text_content('#draftSetInfo')
    select(p,1)
    assert 'الفضاء' in p.text_content('#draftSetInfo')
    select(p,2)
    assert 'لوحة فارغة' in p.text_content('#draftSetInfo')
    p.select_option('#draftSet','room')
    assert preview(p).evaluate("current().world==='room'")
    p.keyboard.press('Escape')
    p.wait_for_function("!$('draftBoard')")
    with p.expect_download() as d:p.evaluate('saveFile()')
    data=json.loads(Path(d.value.path()).read_text())
    assert data['scriptBoard']['items']['2']['place']=='room'
    p.evaluate("""()=>{
     project=decodeProject(encodeProject(project))
     project.places=[{name:'شارع المدينة',data:{world:'sea',theme:2,bg:'',param:72,renderPrivate:'note-99'}}]
     edit()
    }""")
    p.click('#scriptPanel summary')
    p.click('#splitDraft')
    select(p,2)
    assert p.input_value('#draftSet')=='room'
    select(p,0)
    assert 'شارع المدينة' in p.text_content('#draftSetInfo')
    assert preview(p).evaluate("current().world==='sea'&&current().param===72")
    html=download(p)
    assert not any(x in html for x in ['note-99','scriptBoard','سطر خاص'])
    assert p.evaluate("project.scenes.length===7")
    player(p,html)
    assert p.evaluate("current().world==='sea'&&current().theme===2&&!project.places")
    assert p.text_content('#dialog')=='مرحبا'
print('PASS Arabic, English, empty set, override, project reload and saved place in isolated export')
