from check_joints import actor,move,player,editor

def sequence(p):
    actor(p)
    move(p,3,.15,.57)
    p.click('#jointAdd');move(p,3,.45,.2)
    p.click('#jointAdd');move(p,3,.15,.57)
    p.fill('#jointSmooth','100')
    p.select_option('#jointGap','250')
    p.check('#jointShow')
    p.click('#jointPreview')
    p.wait_for_function("$('jointStatus').textContent.includes('انتهت')")
    p.click('#jointApply')

def verify(p):
    assert p.evaluate("""()=>{
     const r=current().cast[0].rigging,f=i=>poseSample(r,i)[3]
     if(Math.abs(f(250).x-.3)>.01||Math.abs(f(125).x-.225)>.01||r.frames[1][3].x<.43)return false
     const x=structuredClone(r)
     for(const frame of x.frames)frame[3]=null
     if(poseSample(x,125)[3]!==null||poseSample(x,250)[3]!==null)return false
     const g=document.querySelector('.jointLayer')
     const data=()=>g.toDataURL()
     poseAt(current(),0,0);const initial=data()
     poseAt(current(),.25,0);const half=data()
     poseAt(current(),.5,0)
     return initial!==half&&data()!==half&&validRig(r)
    }""")
if __name__=='__main__':
    with editor() as (p,_):
        sequence(p)
        verify(p)
        player(p)
        verify(p)
    print('PASS three-frame hand smoothing, untouched originals, missing measurements, timed overlay, editor + offline export')
