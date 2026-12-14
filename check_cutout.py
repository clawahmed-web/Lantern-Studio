"""Synthetic test image with a detached island, uncertain edge and foreground."""
import json
from pathlib import Path
from contextlib import contextmanager
from playwright.sync_api import sync_playwright
from shutil import which

@contextmanager
def editor():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
        p=b.new_page(viewport={'width':1240,'height':860},reduced_motion='reduce')
        p.set_default_timeout(12000)
        p.context.set_offline(True)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content(Path('Studio.html').read_text())
        p.evaluate('tab=1;edit()')
        src=p.evaluate("""()=>{
          const c=document.createElement('canvas');c.width=100;c.height=80
          const g=c.getContext('2d')
          g.fillStyle='#00ff00';g.fillRect(0,0,100,80)
          g.fillStyle='#00cd00';g.fillRect(24,10,52,60)
          g.fillStyle='#c42e1e';g.fillRect(25,11,50,58)
          g.fillStyle='#00ff00';g.fillRect(45,35,10,10)
          return c.toDataURL()
        }""")
        yield p,src
        assert not errors,errors
        b.close()

def upload(p,selector,src):
    import base64
    p.set_input_files(selector,dict(name='demo.png',mimeType='image/png',buffer=base64.b64decode(src.split(',')[1])))

def sample(p,x,y):
    p.locator('#cutCanvas').scroll_into_view_if_needed()
    r=p.locator('#cutCanvas').bounding_box()
    p.mouse.click(r['x']+r['width']*(x+.5)/100,r['y']+r['height']*(y+.5)/80)

def values(p,src,points):
    return p.evaluate("""async([src,points])=>{
      const img=new Image();img.src=src;await img.decode()
      const c=document.createElement('canvas');c.width=100;c.height=80
      const g=c.getContext('2d');g.drawImage(img,0,0)
      return points.map(([x,y])=>g.getImageData(x,y,1,1).data[3])
    }""",[src,points])

def export(p,src):
    with p.expect_download() as d:p.evaluate('exportStory()')
    html=Path(d.value.path()).read_text()
    assert src not in html and 'function maskEditor' not in html
    return html

def main():
    with editor() as (p,src):
        upload(p,'#addCast',src)
        p.click('#cast details summary')
        p.click('.cutOpen')
        sample(p,2,2)
        assert not p.text_content('#cutCount').endswith('• 0')
        assert p.evaluate("Array.from($('cutCanvas').getContext('2d').getImageData(24,45,1,1).data)")==[255,140,16,220]
        p.select_option('#cutBackdrop','dark')
        p.select_option('#cutMode','keep')
        sample(p,5,6)
        p.select_option('#cutMode','erase')
        sample(p,35,30)
        p.click('#cutApply')
        actor=p.evaluate('current().cast[0]')
        pts=[[0,0],[5,6],[35,30],[50,40],[24,45],[30,15]]
        assert actor['cutSource']==src
        assert values(p,actor['src'],pts)==[0,255,0,255,0,255]
        with p.expect_download() as d:p.evaluate('saveFile()')
        saved=json.loads(Path(d.value.path()).read_text())
        assert saved['scenes'][0]['cast'][0]['cutSource']==src
        html=export(p,src)
        p.click('#cast details summary')
        p.click('.cutRestore')
        assert p.evaluate('current().cast[0].src')==src
        p.goto('about:blank');p.set_content(html)
        assert p.evaluate("playing&&!current().cast[0].cutSource")
        assert values(p,p.get_attribute('#sky .actor','src'),pts)==[0,255,0,255,0,255]
        assert not p.locator('#maskSheet,.cutOpen').count()
    print('PASS connected fill, uncertainty, correction strokes, JSON, restore, original excluded from offline PNG player')
if __name__=='__main__':main()
