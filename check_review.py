from check_joints import editor,player
from check_smoothing import sequence
with editor() as (p,_):
    sequence(p)
    p.evaluate("""()=>{
      const r=current().cast[0].rigging
      for(const f of r.frames)for(const pos of f)if(pos)pos.score=1
      r.frames[1][3]=null;r.frames[2][6].score=.69
      const s=project.scenes[1]
      s.sound=practiceTone(440);s.soundSeconds=4
      s.phones=Array.from({length:28},(_,i)=>({unit:'k',form:'teeth',at:i/10}))
      tab=4;render()
    }""")
    def panel():
        p.locator('#humanReview summary').click()
        p.wait_for_selector('#reviewRows button')
    panel()
    rows=p.locator('#reviewRows button')
    assert rows.count()==25
    assert '30' in p.inner_text('#reviewCount')
    p.get_by_text('عرض ٢٥ موضعًا آخر').click()
    assert rows.count()==30 and '2.700' in rows.last.inner_text()
    p.select_option('#reviewLimit','60')
    assert '29' in p.inner_text('#reviewCount')
    assert '0.250' in rows.first.inner_text()
    rows.first.click()
    assert p.input_value('#jointPick')=='3'
    assert p.inner_text('#jointIndex')=='2 / 3'
    p.click('#jointApply')
    p.evaluate('openTab(4)');panel()
    rows.nth(4).click()
    assert p.input_value('#phoneTime')=='0.2'
    p.select_option('#phoneForm','open');p.click('#phoneSave')
    p.evaluate('openTab(4)');panel()
    assert '29' in p.inner_text('#reviewCount')
    html=player(p)
    assert 'function reviewItems' not in html and 'humanReview' not in html
    p.evaluate('idx=1;render()')
    assert p.evaluate("lipCue(current(),.2).form==='open'")
print('PASS all low-confidence events, timestamps, thresholds, pagination, jump and correction retained in export')
