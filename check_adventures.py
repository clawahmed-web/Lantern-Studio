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


if __name__=='__main__':
    options=(next((a for a in sys.argv if a.endswith('.apk')),None),'--write' in sys.argv)
    template('street','Street','قبل رفع الستار',street,*options)
