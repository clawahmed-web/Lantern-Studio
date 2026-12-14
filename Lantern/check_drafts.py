"""Real draft previews and independent exports, with no remote access."""
from pathlib import Path
from contextlib import contextmanager
from shutil import which
from playwright.sync_api import sync_playwright

@contextmanager
def studio(script, phone=False):
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox','--enable-unsafe-swiftshader'])
        c=b.new_context(offline=True,reduced_motion='reduce',viewport={'width':390,'height':844} if phone else {'width':1280,'height':880})
        issues=[]
        c.on('request',lambda r:issues.append(r.url[:65]) if r.url.startswith(('https:','http:')) else None)
        c.on('weberror',lambda e:issues.append(str(e.error)))
        p=c.new_page()
        p.set_default_timeout(15000)
        p.set_content(Path('Studio.html').read_text())
        if phone:p.evaluate('panel(true)')
        p.click('#scriptPanel summary')
        p.fill('#scriptText',script)
        p.click('#splitDraft')
        yield p
        assert not issues,issues
        b.close()

def select(p,n):
    p.locator('.draftTab').nth(n).click()

def preview(p):
    p.click('#draftPreview')
    f=p.locator('#draftBoard iframe').element_handle().content_frame()
    f.wait_for_function('playing&&!!fixed')
    return f

def download(p,selector='#draftDownload'):
    with p.expect_download() as d:p.click(selector)
    return Path(d.value.path()).read_text()

def player(p,html):
    assert not any(x in html for x in ('scriptDraft','function draftWorkspace','id="draftBoard"','function scriptPanel'))
    p.goto('about:blank')
    p.set_content(html)
    assert p.evaluate('!!fixed&&playing&&!navigator.onLine')

def main():
    raw='ملاحظة غير منشورة\n\nمشهد ١: كهف\nنور: انظر\nرحلة 🌠\n\n  جملة <tag>  \n\nScene 2: City\nAlex: Hi\nINT. Home\nالمكان: البحر\nالختام'
    with studio(raw,phone=True) as p:
        assert p.locator('.draftTab').count()==5
        select(p,1)
        assert p.locator('.draftParagraph').count()==2
        p.locator('.draftParagraph button').last.click()
        p.wait_for_function("!$('draftBoard')")
        assert p.evaluate("()=>{let t=$('scriptText');return t.value.slice(t.selectionStart,t.selectionEnd)}")=='  جملة <tag>  '
        p.click('#splitDraft')
        select(p,3)
        assert 'بلا نص' in p.text_content('.draftBlocks')
        select(p,1)
        text=preview(p).text_content('#dialog')
        assert text=='نور: انظر\nرحلة 🌠\n\n  جملة <tag>  ',text
        html=download(p)
        assert 'ملاحظة غير منشورة' not in html
        assert p.evaluate('project.scenes.length===7&&project.scriptDraft')==raw
        player(p,html)
        assert p.text_content('#dialog')==text and p.evaluate('project.scenes.length')==1
        assert not p.locator('#dialog tag').count()
    print('PASS Arabic and English headings, source offsets, phone review, protected source and offline HTML')
if __name__=='__main__':main()
