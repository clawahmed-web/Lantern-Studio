"""Exact round trips in the editor, sandboxed practice, JSON and standalone player."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from build_story import payload
import json
text='نور  ٢ < ٣ & 4 > 1\nChapter <b>5</b> "a" &amp; $& $$\u2028one\u2029two 🏮\n</script> <!--author-->حكاية<!--/author-->'
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(8000)
 p.context.set_offline(True)
 p.set_content(Path('Studio.html').read_text())
 p.fill('#editor textarea',text)
 p.evaluate("t=>{project.name=t;current().choices[0][0]=t;render()}",text)
 def verify(frame):
  assert frame.locator('#dialog').text_content()==text
  assert frame.locator('#dialog b').count()==0
  assert frame.locator('#actions button').first.text_content()==text
  assert frame.evaluate("getComputedStyle($('dialog')).whiteSpace==='pre-wrap'")
  assert frame.evaluate('project.name')==text
 verify(p)
 p.click('#practiceCopy')
 frame=p.locator('#practiceModal iframe').element_handle().content_frame()
 frame.wait_for_selector('#resetExercise')
 verify(frame)
 with p.expect_download() as d:frame.evaluate('saveFile()')
 assert json.loads(Path(d.value.path()).read_text())['scenes'][0]['text']==text
 with p.expect_download() as d:frame.evaluate('exportStory()')
 practice_html=Path(d.value.path()).read_text()
 p.click('#exitPractice')
 with p.expect_download() as d:p.evaluate('exportStory()')
 html=Path(d.value.path()).read_text()
 for page in [practice_html,html]:
  raw=payload(page)
  assert not any(c in raw for c in '<>&\u2028\u2029')
  assert json.loads(raw)['scenes'][0]['text']==text
  p.goto('about:blank')
  p.set_content(page)
  verify(p)
  p.locator('#actions button').first.click()
  assert p.evaluate('idx===1&&playing')
 for broken in ['null','[','{}']:
  p.goto('about:blank')
  p.set_content(html.replace(payload(html),broken,1))
  assert p.evaluate('protectLocal&&!playing&&!document.querySelector("#actions button")')
  assert p.locator('#sky').text_content()
 assert not errors,errors
 print('PASS literal Arabic/English whitespace, separators, markup, practice export and damaged payload')
 b.close()
