from check_joints import editor,player
from check_smoothing import sequence

def check(p):
    assert p.evaluate("""()=>{
     const [a,b]=current().cast.map(o=>o.rigging)
     const len=(u,v,aspect)=>Math.hypot((v.x-u.x)*aspect,v.y-u.y)
     const original=b.frames[0]
     return b.frames.length===3 && b.frames[1][3].x>original[3].x &&
       b.frames.every(f=>[1,2].every(k=>Math.abs(len(f[k],f[k+1],b.aspect)-len(original[k],original[k+1],b.aspect))<1e-8))
    }""")

with editor() as (p,_):
    sequence(p)
    p.evaluate("""()=>{
      const a=current().cast[0],b=structuredClone(a)
      b.id='second';b.name='نور';b.x=80
      b.rigging.frames=b.rigging.frames.slice(0,1)
      const f=b.rigging.frames[0]
      f[1]={x:.5,y:.52,score:1};f[2]={x:.46,y:.57,score:1};f[3]={x:.47,y:.63,score:1}
      current().cast.push(b);render()
    }""")
    assert p.evaluate("""()=>{
      const [a,b]=current().cast.map(o=>structuredClone(o.rigging))
      b.aspect=2
      const f=b.frames[0],r=transferRig(a,b,f,[1]),l=t=>Math.hypot(2*(t[2].x-t[3].x),t[2].y-t[3].y)
      if(!r.frames.every(t=>Math.abs(l(t)-l(f))<1e-9))return false
      for(const frame of a.frames)frame[2]=null
      try{transferRig(a,b,f,[1]);return false}catch{return b.frames.length===1}
    }""")
    p.locator('#cast details summary').nth(1).click()
    p.locator('#cast .jointOpen').nth(1).click()
    p.click('#transferRig summary')
    p.click('#rigTrial')
    assert '3' in p.inner_text('#rigReport')
    p.click('#jointUndo')
    assert p.inner_text('#jointIndex')=='1 / 1'
    p.click('#rigTrial');p.click('#jointApply')
    check(p);player(p);check(p)
    assert p.locator('.jointLayer').count()==2
print('PASS arm directions, aspect correction, preserved bone lengths, missing data and undo in editor and export')
