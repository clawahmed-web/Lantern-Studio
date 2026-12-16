"""Transcript names stay with the editor. Test an explicitly chosen speaker."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(reduced_motion='reduce')
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.context.set_offline(True)
 p.set_default_timeout(8000)
 p.set_content(Path('Studio.html').read_text())
 p.click('#scriptPanel summary')
 p.fill('#scriptText','12:45\nمشهد 2: بحر\nhttps://example.com\nنور:  ')
 p.click('#scanSpeakers')
 assert not p.locator('.speakerHit').count()
 text='مشهد: كهف\n  نور  أحمد : مرحبًا\nAlex: Line A\nنور أحمد： مرحبًا\nalex: Line B\nملاحظة داخلية 441\n<script>: no'
 p.fill('#scriptText',text)
 p.click('#scanSpeakers')
 assert p.locator('.speakerHit').all_text_contents()==['نور أحمد • 2','Alex • 2']
 p.locator('.speakerHit').nth(1).click()
 assert p.evaluate("()=>{const t=$('scriptText');return t.value.slice(t.selectionStart,t.selectionEnd)}")=='Alex: Line A'
 with p.expect_download() as d:p.evaluate('saveFile()')
 assert json.loads(Path(d.value.path()).read_text())['scriptDraft']==text
 p.locator('#tabs button').nth(2).click()
 p.click('#addLine')
 assert p.locator('#suggestedNames option').evaluate_all('o=>o.map(x=>x.value)')==['نور أحمد','Alex']
 p.fill('input[list=suggestedNames]','نور أحمد')
 p.fill('#dialogueEditor textarea','أهلا')
 with p.expect_download() as d:p.evaluate('exportStory()')
 html=Path(d.value.path()).read_text()
 assert all(x not in html for x in ['ملاحظة داخلية 441','scriptDraft','function scriptPanel','Line A'])
 p.goto('about:blank')
 p.set_content(html)
 assert p.evaluate('playing && !!fixed')
 assert p.text_content('#dialog')=='نور أحمد — أهلا'
 p.locator('#actions button').first.click()
 assert p.evaluate('idx===1')
 assert not errors,errors
 b.close()
 print('PASS Arabic and English speakers, duplicate merging, first occurrence, saved draft and offline dialogue')
