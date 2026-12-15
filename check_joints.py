"""Joint editing and reversible export, including a cast member of Last Chime."""
from check_cutout import editor,upload
from pathlib import Path
import json,base64

def actor(p):
    src=p.evaluate("""()=>{
      const c=document.createElement('canvas');c.width=200;c.height=320
      const g=c.getContext('2d')
      for(const [x,y,w,h] of [[80,10,40,65],[60,74,80,122],[38,95,124,15],[38,98,14,103],[148,98,14,103],[62,182,25,120],[113,182,25,120]])g.fillRect(x,y,w,h)
      return c.toDataURL()
    }""")
    upload(p,'#addCast',src)
    p.click('#cast details summary')
    p.click('#cast .jointOpen')
    p.click('#jointEstimate')
    return src

def move(p,index,x,y):
    p.select_option('#jointPick',str(index))
    c=p.locator('#jointCanvas');c.scroll_into_view_if_needed()
    b=c.bounding_box()
    p.mouse.click(b['x']+x*b['width'],b['y']+y*b['height'])

def player(p):
    with p.expect_download() as d:p.evaluate('exportStory()')
    html=Path(d.value.path()).read_text()
    assert 'function jointSheet' not in html and 'function outlineJoints' not in html
    p.goto('about:blank');p.set_content(html)
    assert p.evaluate('playing')
    return html

if __name__=='__main__':
    with editor() as (p,_):
        actor(p)
        assert p.locator('#jointPick option').count()==13
        assert '13' in p.inner_text('#jointStatus')
        p.click('#jointDelete');p.click('#jointUndo')
        move(p,3,.145,.565);p.check('#jointShow')
        p.click('#jointApply')
        assert p.evaluate("current().cast[0].rigging.frames[0].every(p=>p?.score>=.6)")
        assert p.evaluate("current().cast[0].rigging.frames[0][3].score===1")
        assert p.evaluate("!validRig({show:true,aspect:1,frames:[Array(13).fill({x:.4,y:.3,score:.55})]})")
        assert p.evaluate("outlineJoints(new Uint8Array(4*70*70).fill(255),70,70).every(v=>v===null)")
        p.locator('.jointLayer').wait_for()
        with p.expect_download() as d:p.evaluate('saveFile()')
        saved=json.loads(Path(d.value.path()).read_text())
        assert saved['scenes'][0]['cast'][0]['rigging']['frames'][0][3]['score']==1
        player(p)
        p.locator('.jointLayer').wait_for()
        assert p.evaluate("document.querySelector('.jointLayer').getContext('2d').getImageData(0,0,480,768).data.some(v=>v)")
    with editor() as (p,_):
        book=json.loads(Path('LastChime/LastChime.lantern').read_text())
        pic=book['project']['scenes'][0]['cast'][0]['src']['file']
        p.set_viewport_size({'width':390,'height':844})
        p.click('#tabs button:nth-child(2)')
        p.set_input_files('[data-media=hero]',dict(name='y.webp',mimeType='image/webp',buffer=base64.b64decode(book['files'][pic].split(',')[1])))
        p.click('#editor .jointOpen');p.click('#jointEstimate')
        assert 'تم تحديد' in p.inner_text('#jointStatus')
        p.click('#jointApply')
        assert p.evaluate("!!current().rigging")
        player(p)
        assert p.evaluate("!current().rigging&&!document.querySelector('.jointLayer')")
    print('PASS silhouettes, rejected weak points, Younes mobile, manual correction, author privacy and offline display')
