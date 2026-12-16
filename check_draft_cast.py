from check_drafts import studio,preview,download,player
from math import isclose
with studio('مشهد: مكان مجهول\nنور: عُد\nAlex: Going\nنور: انتظر') as p:
    p.keyboard.press('Escape')
    p.wait_for_function("!$('draftBoard')")
    p.evaluate("""()=>{
      current().cast=[{name:'الأصل',id:'npc',x:8,y:74,size:12,src:avatar.replace('ce5039','599922')}]
      persist()
    }""")
    p.click('#splitDraft');p.click('#draftCast summary')
    p.click('#distribute')
    assert p.locator('.draftPerson').count()==2
    p.locator('.actorSource').first.select_option('0')
    f=preview(p)
    people=f.evaluate('current().cast')
    assert isclose(people[0]['x'],100/3) and isclose(people[1]['x'],200/3)
    assert '599922' in people[0]['src'] and '599922' not in people[1]['src']
    assert p.evaluate("current().cast[0].x===8&&current().cast[0].size===12")
    html=download(p)
    p.locator('.omitActor').first.click()
    assert preview(p).evaluate("current().cast.length===1&&current().cast[0].x===50")
    player(p,html)
    assert p.locator('#sky .actor').count()==2
    assert [a['name'] for a in p.evaluate('current().cast')]==['نور','Alex']
    assert '599922' in p.locator('#sky .actor').first.get_attribute('src')
print('PASS one-third spacing, individual asset, exclusion and independent offline cast')
