"""Render the character cards once with the story's real Three.js puppets."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from shutil import which
import json
with sync_playwright() as tool:
    b=tool.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox','--enable-unsafe-swiftshader'])
    p=b.new_page()
    p.on('pageerror',lambda e:print(e))
    p.add_script_tag(path='work/headshots.js')
    data=p.evaluate('portraits')
    assert len(data)==7
    Path('work/cards.json').write_text(json.dumps(data))
    p.set_viewport_size({'width':900,'height':600})
    p.evaluate("""()=>{document.body.style='background:#142438;margin:0;display:grid;grid-template-columns:repeat(3,1fr)';for(let role of 'yntmsb'){const m=document.createElement('img');m.src=portraits[role];m.width=300;document.body.append(m)}}""")
    p.screenshot(path='work/review.png')
    b.close()
