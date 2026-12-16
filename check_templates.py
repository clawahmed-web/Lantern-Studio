"""Launch editable lesson copies offline, then replay their exports and APK imports."""
from pathlib import Path
from test_download import read_download
import sys

from check_android import HOME, packaged
from check_cutout import editor
from check_game import unlock_panel
from check_round import choose


def picture(p):
    assert p.evaluate("""async()=>{
      const image=document.querySelector('#bg')
      await image.decode()
      return image.naturalWidth===900 && image.naturalHeight===480
    }""")


def museum(p):
    picture(p)
    assert p.locator('.zone').count()==3
    assert p.evaluate('idx===0&&bag.size===0&&total===0')
    for step, (room, stamps, clue) in enumerate([
        (2,1,'الزاويتين'),(2,1,'الزاويتين'),(0,2,'الطيف'),(1,3,'البؤرة')
    ]):
        if step%2:
            choose(p,room)
        else:
            p.locator('.zone').nth(room).click()
        picture(p)
        assert clue in p.inner_text('#dialog')
        assert p.evaluate('[idx,total,bag.size]')==[room+1,stamps,stamps]
        choose(p)
        assert p.evaluate('idx')==(4 if stamps==3 else 0)
    p.click('#roundOpen')
    assert p.inner_text('#roundScore')=='٣'
    assert p.inner_text('#roundCount')=='٨'
    p.click('#roundReplay')
    assert p.evaluate('idx===0&&total===0&&bag.size===0&&claimed.size===0')
    for room in (1,0,2):
        choose(p,room)
        choose(p)
    assert p.evaluate('idx===4&&total===3')


def classroom(p):
    def answer(index,expected,clue,points,zone=True):
        if zone:
            p.locator('.zone').nth(index).click()
        else:
            choose(p,index)
        picture(p)
        assert p.evaluate('[idx,total]')==[expected,points]
        assert clue in p.inner_text('#dialog')
    picture(p)
    assert p.evaluate("current().hero.startsWith('data:image/svg+xml')&&!current().hide")
    for index,clue in [(0,'قطعتين'),(2,'الخضرا')]:
        answer(index,index//2+1,clue,0)
        choose(p)
        assert p.evaluate('idx===0&&total===0')
    answer(1,3,'نصّين',1,False)
    for index,clue in [(1,'الكبيرة'),(2,'نص اللوح')]:
        answer(index,index+3,clue,1)
        choose(p)
        assert p.evaluate('idx===3&&total===1')
    answer(0,6,'قطعتين',2)
    p.click('#roundOpen')
    assert p.inner_text('#roundScore')=='٢'
    p.click('#roundReplay')
    assert p.evaluate('idx===0&&total===0')
    answer(1,3,'نصّين',1)
    answer(0,6,'قطعتين',2,False)


def book(p):
    picture(p)
    links=p.locator('#dialog .wordLink')
    assert links.all_text_contents()==['رُقعةً','المرفأ']
    # Tap the unmarked word يارا and verify that the page stays put.
    p.evaluate("""()=>{
      const node=document.querySelector('#dialog').firstChild
      const range=document.createRange()
      const start=node.textContent.indexOf('يارا')
      range.setStart(node,start)
      range.setEnd(node,start+4)
      const rect=range.getBoundingClientRect()
      document.elementFromPoint(rect.x+2,rect.y+3).click()
    }""")
    assert p.evaluate("idx===0&&!$('wordCard')")
    links.first.click()
    assert 'قطعة صغيرة' in p.inner_text('#wordCard')
    p.click('#wordCard button')
    assert p.evaluate('idx===0&&total===0&&roundTrail.count===0')
    links.last.press('Enter')
    assert 'السفن' in p.inner_text('#wordCard')
    p.locator('#wordCard button').press('Escape')
    p.wait_for_selector('#wordCard',state='detached')
    for n,term in [(1,'لشِراع'),(0,'المنارة')]:
        choose(p,n)
        picture(p)
        assert term in links.all_text_contents()
        links.last.click()
        p.click('#wordCard button')
        choose(p)
        assert p.evaluate('idx===3') and links.all_text_contents()==['رسا']
        p.evaluate('start()')


def test_glossary():
    with editor() as (p,_):
        p.evaluate('project=livingBook();idx=0;render();openTab(0)')
        p.click('#glossaryPanel summary')
        def add(term,definition):
            p.fill('#wordTerm',term)
            p.fill('#wordMeaning',definition)
            p.click('#wordSave')
        add('أكثر من كلمة','مرفوض')
        assert p.evaluate('current().glossary.length')==2
        add('رُقْعة','تغيير')
        assert p.evaluate('current().glossary.length')==2
        add('يارا','<b>بطلة القصة</b>')
        p.locator('.wordLink').first.click()
        assert p.inner_text('#wordCard p')=='<b>بطلة القصة</b>' and not p.locator('#wordCard b').count()
        p.click('#wordCard button')
        p.get_by_role('button',name='حذف يارا',exact=True).click()
        assert p.evaluate("""()=>{
          const bad=structuredClone(project)
          bad.scenes[0].glossary.push(['رقعة','duplicate'])
          try{validateProject(bad);return false}catch{return true}
        }""")
        saved=download(p,p,'saveFile()')
        p.evaluate("raw=>{project=readProject(raw);idx=0;render()}",saved.decode())
        assert p.evaluate("current().glossary.length===2&&current().glossary[0][1]==='تغيير'")
        p.evaluate("""()=>{
          current().choices.length=1
          current().autoSeconds=1
          play(true)
        }""")
        p.locator('.wordLink').first.click()
        p.wait_for_timeout(1150)
        assert p.evaluate("idx===0&&$('wordCard').open")
        assert 'تغيير' in p.inner_text('#wordCard')
        p.click('#wordCard button')
        p.wait_for_function('idx===1',timeout=4000)
    print('PASS glossary • save, update, delete, plain text, validation and timed scenes',flush=True)


def library(p):
    picture(p)
    assert p.evaluate('idx===0')
    for shelf,names in enumerate([['خيط من ضوء','رسائل النجوم'],['قطار الواحة','مدينة الماء']]):
        p.locator('.zone').nth(shelf).click()
        for book_index,name in enumerate(names):
            assert p.locator('#actions button').all_text_contents()==names+['كل الرفوف']
            assert p.locator('.zone').all_text_contents()==names
            assert p.evaluate('idx')==shelf+1
            if book_index:
                choose(p,book_index)
            else:
                p.locator('.zone').first.click()
            picture(p)
            assert p.evaluate('current().name')==name
            assert 'مقتطف' in p.inner_text('#dialog')
            choose(p,1)
        choose(p,2)
        assert p.evaluate('idx===0')
        choose(p,shelf)
        choose(p,1)
        choose(p,0)
        assert p.evaluate('!current().choices.length&&bag.size===1&&bag.has('+repr(names[1])+')')
        p.evaluate('start()')
        assert p.evaluate('idx===0&&bag.size===0')


def download(page,frame,command):
    with page.expect_download() as ready:
        frame.evaluate(command)
    return read_download(ready.value)


def apk_preview(page,apk,name,raw,test):
    assets=packaged(apk)
    page.set_viewport_size({'width':360,'height':740})
    def serve(route):
        url=route.request.url
        assert url.startswith(HOME)
        path=url[len(HOME):]
        mime={'html':'text/html','css':'text/css','js':'application/javascript',
              'lantern':'application/json'}[path.split('.')[-1]]
        route.fulfill(body=assets[path],content_type=mime+';charset=utf-8')
    page.route('**/*',serve)
    page.goto(HOME+'index.html')
    with page.expect_file_chooser() as f:
        page.click('#open')
    f.value.set_files({'name':name+'.json','mimeType':'application/json','buffer':raw})
    page.wait_for_function("document.querySelector('#status').textContent.includes('تم فتح')")
    page.click('#play')
    f=page.locator('#theater iframe').element_handle().content_frame()
    f.wait_for_selector('#actions button')
    test(f)
    print('PASS APK assets •',name,flush=True)


def template(button,name,title,test,apk=None,write=False):
    with editor() as (p,_):
        unlock_panel(p)
        p.click('#gameHelp summary')
        assert title in p.inner_text('#gameHelp')
        original=p.evaluate('JSON.stringify(project)')
        p.click('#'+button+'Demo')
        f=p.locator('#practiceModal iframe').element_handle().content_frame()
        f.wait_for_selector('#gamePanel')
        assert f.evaluate('project.name')==title
        raw=download(p,f,'saveFile()')
        f.evaluate('raw=>{project=readProject(raw);idx=0;render()}',raw.decode())
        f.evaluate('play(true)')
        test(f)
        f.evaluate('play(false)')
        html=download(p,f,'exportStory()')
        for helper in [b'museumGame',b'classroomGame',b'livingBook',b'glossaryPanel',b'libraryGame']:
            assert b'function '+helper not in html
        p.click('#exitPractice')
        assert p.evaluate('JSON.stringify(project)')==original
        p.goto('about:blank')
        p.set_viewport_size({'width':1152,'height':680})
        p.set_content(html.decode())
        assert p.evaluate('playing&&!!fixed')
        picture(p)
        if write:
            base=Path('private')
            base.mkdir(exist_ok=True)
            (base/(name+'.html')).write_bytes(html)
            (base/(name+'.json')).write_bytes(raw)
            p.screenshot(path=str(base/(name+'.png')))
        test(p)
        print('PASS',name,'• isolated editor copy, save, offline HTML, replay',flush=True)
        if apk:
            apk_preview(p,apk,name,raw,test)


if __name__=='__main__':
    options=(next((a for a in sys.argv if a.endswith('.apk')),None),'--write' in sys.argv)
    template('museum','Museum','متحف الضوء',museum,*options)
    template('class','Classroom','فصل الكسور',classroom,*options)
    test_glossary()
    template('book','Book','رسالة من البحر',book,*options)
    template('library','Library','مكتبة الحيّ',library,*options)
