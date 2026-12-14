from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(6000)
 p.set_content(Path('Studio.html').read_text())
 p.click('#openExamples')
 p.click('[data-example=port]')
 f=p.locator('#practiceModal iframe').element_handle().content_frame()
 def verify(page):
  assert '0 من 2' in page.text_content('#endingScore')
  for route,count in [([0,0,1],1),([0,0,1],1),([1,1,1,1],2)]:
   for i in route:page.locator('#actions button').nth(i).click()
   assert str(count)+' من 2' in page.text_content('#endingScore')
   assert ('✓' in page.text_content('#endingHint'))==(count==2)
   page.locator('#actions button').first.click()
 verify(f)
 f.click('#run')
 with p.expect_download() as d:f.evaluate('exportStory()')
 p.goto('about:blank')
 p.set_content(Path(d.value.path()).read_text())
 verify(p)
 assert not errors,errors
 print('PASS endings')
