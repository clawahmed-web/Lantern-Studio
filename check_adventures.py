"""Playable route checks shared by the editor, exported adventure and APK reader."""
import sys

from check_round import choose, solve
from check_templates import picture, template


def street(p):
    def at(index,targets):
        picture(p)
        assert p.evaluate('idx')==index
        assert p.evaluate('current().choices.map(c=>c[2])')==targets
        assert p.locator('.zone').count()==len(targets)
    at(0,[1,2])
    assert p.evaluate("""()=>{
      const box=$('bg').getBoundingClientRect()
      document.elementFromPoint(box.x+box.width*.5,box.y+box.height*.23).click()
      return idx===0 && roundTrail.count===0
    }""")
    p.locator('.zone').last.click()
    at(2,[0])
    choose(p)
    at(0,[1,2])
    p.locator('.zone').first.click()
    at(1,[3,0])
    choose(p,1)
    at(0,[1,2])
    choose(p)
    p.locator('.zone').first.click()
    at(3,[])
    p.click('#roundOpen')
    assert p.inner_text('#roundCount')=='٦'
    p.click('#roundReplay')
    at(0,[1,2])


def escape(p):
    def locked(n):
        p.locator('.zone').last.click()
        assert p.evaluate('[idx,total,bag.size]')==[1,n,n]
        assert 'مقفول' in p.inner_text('#title')
        choose(p)
    def collect(index,code,count):
        p.locator('.zone').nth(index).click()
        solve(p,code)
        assert p.evaluate('[idx,total,bag.size,claimed.size]')==[0,count,count,count]
    picture(p)
    locked(0)
    collect(1,'421',1)
    locked(1)
    collect(0,'123',2)
    collect(1,'421',2)
    locked(2)
    choose(p,2)
    for _ in range(3):
        solve(p,'111')
    assert 'الشمس في النص' in p.inner_text('#puzzleHints')
    solve(p,'111')
    assert p.is_visible('#stationStatus')
    assert p.evaluate('total===2&&bag.size===2&&claimed.size===2')
    collect(2,'312',3)
    choose(p,3)
    picture(p)
    assert p.evaluate('idx===2')
    p.click('#roundOpen')
    assert p.inner_text('#roundScore')=='٣'
    assert p.inner_text('#roundErrors')=='٤'
    p.click('#roundReplay')
    locked(0)
    for count,(key,answer) in enumerate([(2,'312'),(0,'123'),(1,'421')],1):
        collect(key,answer,count)
    p.locator('.zone').last.click()
    assert p.evaluate('idx===2&&total===3')


if __name__=='__main__':
    options=(next((a for a in sys.argv if a.endswith('.apk')),None),'--write' in sys.argv)
    template('street','Street','قبل رفع الستار',street,*options)
    template('escape','Escape','مفاتيح البحّار',escape,*options)
