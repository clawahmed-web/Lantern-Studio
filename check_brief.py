"""Test author-only notes, explicit insertion, persistence and offline playback."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(reduced_motion='reduce')
 p.context.set_offline(True)
 p.set_default_timeout(8000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('dialog',lambda d:d.accept())
 p.set_content(Path('Studio.html').read_text())
 original=p.evaluate('JSON.stringify(project.scenes)')
 p.click('#briefPanel summary')
 for key,text in [('hero','نور'),('goal','تشغيل المنارة'),('obstacle','غياب البطارية <test>')]:
  p.fill('#brief-'+key,'  ')
  p.click('#previewBrief')
  assert p.evaluate('document.activeElement.id')=='brief-'+key
  assert p.is_hidden('#addBrief')
  p.fill('#brief-'+key,text)
 p.click('#previewBrief')
 assert 'غياب البطارية <test>' in p.text_content('#briefResult')
 assert not p.locator('#briefResult test').count()
 p.fill('#brief-obstacle','مسودة داخلية 321')
 assert p.is_hidden('#addBrief')
 with p.expect_download() as d:p.evaluate('exportStory()')
 private=Path(d.value.path()).read_text()
 assert 'مسودة داخلية 321' not in private and 'function briefPanel' not in private
 with p.expect_download() as d:p.evaluate('saveFile()')
 saved=Path(d.value.path())
 assert json.loads(saved.read_text())['brief']['obstacle']=='مسودة داخلية 321'
 p.set_input_files('#loadFile',dict(name='story.json',mimeType='application/json',buffer=saved.read_bytes()))
 p.wait_for_function("!$('briefPanel').open")
 p.click('#briefPanel summary')
 assert p.input_value('#brief-obstacle')=='مسودة داخلية 321'
 p.fill('#brief-obstacle','تعطّل البوصلة')
 p.click('#previewBrief')
 text=p.text_content('#briefResult')
 assert p.evaluate('JSON.stringify(project.scenes)')==original
 p.click('#addBrief')
 assert p.evaluate('idx===7&&current().text')==text
 assert p.evaluate('JSON.stringify(project.scenes.slice(0,7))')==original
 p.click('#undoEdit')
 assert p.evaluate('project.scenes.length')==7
 p.click('#redoEdit')
 p.evaluate('project.scenes[0].choices[0][2]=7')
 with p.expect_download() as d:p.evaluate('exportStory()')
 public=Path(d.value.path()).read_text()
 for html,choice in [(private,False),(public,True)]:
  p.goto('about:blank')
  p.set_content(html)
  assert p.evaluate("playing && !fixed.brief && !document.querySelector('#briefPanel')")
  p.locator('#actions button').first.click()
  if choice:assert p.text_content('#dialog')==text
  else:assert p.evaluate('idx===1')
 assert not errors,errors
 print('PASS draft validation, JSON reload, privacy, original text, undo and offline story decision')
 b.close()
