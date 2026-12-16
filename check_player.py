"""Standalone player controls and payload preservation on disk and on export."""
from pathlib import Path
from test_download import read_download
from build_story import audience_source,payload
from playwright.sync_api import sync_playwright
import json
studio=Path('Studio.html').read_text()
story=Path('Story.html').read_text()
raw=payload(story)
assert story==audience_source(studio).replace('id="payload">null','id="payload">'+raw)
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page()
 p.set_default_timeout(9000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.context.set_offline(True)
 p.set_content(studio)
 assert p.locator('#quick').is_visible() and p.locator('#tutorialStart').is_visible(),errors
 def export():
  with p.expect_download() as d:p.evaluate('exportStory()')
  return read_download(d.value).decode('utf-8')
 regular=export()
 p.evaluate("project=reference();Object.assign(current(),{world:'stage',motion:0,y:81});render()")
 stage=export()
 for html in [regular,story,stage]:
  assert not any(s in html for s in ['function edit(){','function packProject(', 'function exportStory(','function openPractice(','id="loadFile"'])
  p.goto('about:blank')
  p.set_content(html)
  assert p.evaluate('playing&&!!fixed'),errors
  assert not p.locator('#quick,#loadFile,#strip,#tools,#props,#saveShot,#run,#courseModal,.edit').count()
  assert p.evaluate('document.title.includes(project.name)')
  p.keyboard.press('Escape')
  if html==stage:
   p.click('#toggle')
   assert p.locator('#castPicker').is_visible(),errors
   p.select_option('#castPicker','base-actor')
   p.locator('[data-pose=yaw]').fill('23')
   assert p.evaluate('current().yaw===23')
   p.locator('#angles button').nth(1).click()
   assert abs(int(p.locator('#sky canvas').get_attribute('data-angle')))>20
   p.click('#toggle')
  if html==story:
   assert p.evaluate('fixed')==json.loads(raw)
  else:
   for i in [0,0,1]:p.locator('#actions button').nth(i).click()
   assert p.evaluate('idx===4&&total===3')
  assert not errors,errors
 print('PASS editor controls excluded, standalone payload, offline decisions, camera and actor')
 b.close()
