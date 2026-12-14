"""Exercise mask edge coverage and foreground colour through an offline export."""
from check_cutout import editor, sample, values, upload, export


def main():
    with editor() as (p,src):
        assert p.evaluate("""()=>{
          for (const [w,h] of [[1,1],[2,3],[7,4],[37,19]]){
           const mask=Uint8Array.from({length:w*h},(_,i)=>i%3?1:0)
           const pixels=Uint8ClampedArray.from({length:w*h*4},(_,j)=>(j*7+19)%256)
           for(let r=1;r<=8;r++){
            const dst=softenCut(pixels,mask,w,h,r)
            if(dst.some((v,k)=>k%4===3&&v>pixels[k]))return false
            if(dst.some((v,k)=>pixels[k]!==((k*7+19)%256)))return false
           }
          }
          return true
        }""")
        p.set_viewport_size({'width':390,'height':844})
        p.click("#tabs button:nth-child(2)")
        upload(p,'input[data-media=hero]',src)
        p.click('#editor .cutOpen')
        sample(p,2,2)
        p.uncheck('#cutReview')
        assert p.input_value('#cutSoft')=='0'
        read="Array.from($('cutCanvas').getContext('2d').getImageData(24,40,1,1).data)"
        assert p.evaluate(read)[3]==0
        p.fill('#cutSoft','2')
        red,green,blue,alpha=p.evaluate(read)
        assert red>185 and green<60 and blue<50 and alpha==102
        p.fill('#cutSoft','0')
        assert p.evaluate(read)[3]==0
        p.fill('#cutSoft','2')
        p.select_option('#cutMode','erase')
        sample(p,26,23)
        p.select_option('#cutMode','keep')
        sample(p,24,53)
        p.click('#cutApply')
        pts=[[x,40] for x in (20,23,24,25,26,27,30,50)]+[[26,23],[24,53]]
        expected=[0,51,102,153,204,255,255,255,0,255]
        result=p.evaluate('current().hero')
        assert values(p,result,pts)==expected
        assert p.evaluate('current().cutSource')==src
        assert p.get_attribute('#hero','src')==result
        html=export(p,src)
        assert 'function softenCut' not in html
        p.click('#editor .cutOpen')
        p.locator('#maskSheet').get_by_text('إلغاء',exact=True).click()
        assert p.evaluate('current().hero')==result
        p.click('#editor .cutRestore')
        assert p.evaluate('current().hero')==src
        p.goto('about:blank')
        p.set_content(html)
        assert p.evaluate('playing&&!current().cutSource')
        assert values(p,p.get_attribute('#hero','src'),pts)==expected
    print('PASS offline mobile editor and player, soft alpha, RGB spill, partial alpha, manual overrides, cancel and original restore')


if __name__=='__main__':
    main()
