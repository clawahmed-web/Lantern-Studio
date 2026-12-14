import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'

const {PI, sin, cos, abs, exp, pow, max}=Math
const V=(...v)=>new T.Vector3(...v)
const sides=[-1,1]
const group=(parent,x=0,y=0,z=0)=>{
  const g=new T.Group()
  g.position.set(x,y,z)
  if(parent)parent.add(g)
  return g
}

function patina(kind){
  const n=256, data=new Uint8Array(n*n*4)
  let seed=548
  const random=()=> (seed=Math.imul(48271,seed)>>>0)/4294967296
  const values=Array.from({length:n*n},random)
  const noise=(x,y,k)=>{
    const X=Math.floor(x*k), Y=Math.floor(y*k),u=x*k-X,v=y*k-Y
    const get=(i,j)=>values[(i&(k-1))+n*(j&(k-1))]
    return ((1-u)*get(X,Y)+u*get(X+1,Y))*(1-v)+((1-u)*get(X,Y+1)+u*get(X+1,Y+1))*v
  }
  for(let j=0,p=0;j<n;j++)for(let i=0;i<n;i++){
    const x=i/n,y=j/n,t=noise(x,y,4),v=y+.053*t+.018*noise(x,y,8)
    const a=noise(x,y,32),b=noise(x,y,128)
    let s=kind==='wood'?
      149+45*t+22*noise(x,y,8)+32*noise(x,v*8,16)+13*sin(2*PI*(27*v+2*noise(x,v,4)))+12*random():
      152+33*t+17*a+25*b+22*random()+15*noise(x,y,8)
    for(let q=0;q<3;q++)data[p++]=Math.min(255,s)
    data[p++]=255
  }
  const map=new T.DataTexture(data,n,n)
  map.wrapS=map.wrapT=T.RepeatWrapping
  map.magFilter=T.LinearFilter
  map.generateMipmaps=true
  map.minFilter=T.LinearMipMapLinearFilter
  map.colorSpace=T.SRGBColorSpace
  map.needsUpdate=true
  return map
}

const grain=patina('wood'),hide=patina('hide')
const material=(color,map=null,roughness=.6,metalness=0)=>new T.MeshStandardMaterial({
  color,map,roughness,metalness,...(map?{bumpMap:map,bumpScale:.023}:{})
})
const walnut=material(0x794124,grain,.39), bevel=material(0xa05b32,grain,.38)
const ebony=material(0x3f1d13,grain,.48),brass=material(0xe0a34c,hide,.33,.48)
const gilt=material(0xffcb69,null,.37,.38), bronze=material(0x8a5729,hide,.42,.45)
const black=material(0x140d0a),pages=material(0xe5bf82,grain,.8)
const oxblood=material(0x8a2621,hide,.53), seam=material(0x521a13,hide,.42)
const green=material(0x244e3b,hide,.67), brown=material(0x60351e,hide,.58)
const strap=material(0x99562a,hide,.5)

function mesh(g,geo,m,x=0,y=0,z=0){
  const o=new T.Mesh(geo,m)
  o.position.set(x,y,z)
  g.add(o)
  return o
}
function box(g,m,x,y,z,w,h,d,r=0,steps=1){
  return mesh(g,r?new RoundedBoxGeometry(w,h,d,steps,r):new T.BoxGeometry(w,h,d),m,x,y,z)
}
function orb(g,m,x,y,z,w,h=w,d=w,n=8){
  const o=mesh(g,new T.SphereGeometry(1,n,max(4,n/2)),m,x,y,z)
  o.scale.set(w,h,d)
  return o
}
function turn(g,m,x,y,z,profile,n=18){
  return mesh(g,new T.LatheGeometry(profile.map(([r,h])=>new T.Vector2(r,h)),n),m,x,y,z)
}
function ring(g,m,x,y,z,r,t,horizontal=false){
  const o=mesh(g,new T.TorusGeometry(r,t,6,24),m,x,y,z)
  if(horizontal)o.rotation.x=PI/2
  return o
}
function cord(g,m,points,r,segments=24){
  return mesh(g,new T.TubeGeometry(new T.CatmullRomCurve3(points.map(a=>V(...a))),segments,r,7),m)
}
function panel(g,m,points,x,y,z,depth,lip=.02){
  const shape=new T.Shape(points.map(([x,y])=>new T.Vector2(x,y)))
  return mesh(g,new T.ExtrudeGeometry(shape,{depth,bevelSegments:1,bevelSize:lip,bevelThickness:lip}),m,x,y,z)
}
function batch(g){
  g.updateMatrixWorld(true)
  const parts=new Map(),extras=[]
  g.traverse(o=>{
    if(o.isMesh){
      const geom=o.geometry
      if(!geom.index)geom.setIndex(Array.from({length:geom.attributes.position.count},(_,i)=>i))
      geom.applyMatrix4(o.matrixWorld)
      if(!parts.has(o.material))parts.set(o.material,[])
      parts.get(o.material).push(geom)
    }
    if(o.isLight||o.isSprite)extras.push(o)
  })
  for(const o of extras)g.attach(o)
  g.clear()
  for(const [m,list] of parts){
    const obj=mesh(g,mergeGeometries(list),m)
    obj.castShadow=obj.receiveShadow=!m.isMeshBasicMaterial
  }
  if(extras.length)g.add(...extras)
  return g
}

function leg(g,x,z,len,scale=1){
  const frame=group(g,x,0,z)
  frame.scale.set(scale,len/3.25,scale)
  const profile=[[0,0],[.16,0],[.16,.06],[.21,.1],[.205,.19],[.155,.26],[.13,.33],[.17,.38],
    [.17,.43],[.139,.48],[.18,1.1],[.215,1.62],[.25,1.82],[.285,1.9],[.277,1.97],[.23,2],
    [.22,2.1],[.31,2.19],[.36,2.4],[.34,2.51],[.24,2.66],[.29,2.74],[.31,2.81],[.235,2.9],[.23,3.25],[0,3.25]]
  turn(frame,walnut,0,0,0,profile)
  for(const [h,r] of [[.07,.18],[.42,.163],[1.94,.277],[2.09,.22],[2.78,.30]])ring(frame,brass,0,h,0,r,.027,true)
  for(let i=0;i<12;i++){
    const a=i*PI/6
    const flute=orb(frame,bevel,.184*sin(a),1.24,.184*cos(a),.038,.57,.034,7)
    flute.rotation.order='YXZ'
    flute.rotation.y=a
    flute.rotation.x=.09
  }
  box(frame,ebony,0,3.105,0,.61,.34,.61,.045)
}
function pull(g,x,y,z){
  orb(g,bronze,x,y,z,.24,.18,.06)
  orb(g,gilt,x,y,z+.055,.125,.12,.065)
  ring(g,brass,x,y-.155,z+.126,.161,.034)
  orb(g,brass,x,y,z+.155,.079)
}
function book(g,m,x,y,z,w,h,d,a){
  const b=group(g,x,y,z)
  b.rotation.y=a
  for(const h0 of [.035,h-.035])box(b,m,0,h0,0,w,.07,d,.022)
  box(b,pages,0,h/2,-.035,w-.12,h-.085,d-.13)
  box(b,m,0,h/2,d/2-.062,w,h,.155,.073)
  for(const t of [-.44,-.36,.36,.44])box(b,brass,t*w,h/2,d/2-.061,.041,h+.014,.17,.014)
  box(b,ebony,0,h/2,d/2+.018,w*.48,h*.68,.015)
  for(let i=-1;i<=1;i++)box(b,gilt,0,h/2+h*.18*i,d/2+.028,w*(i===0?.36:.21),.013,.008)
}
function ledgerPage(){
  if(typeof document==='undefined')return material(0xf9e4b2)
  const c=document.createElement('canvas')
  c.width=512;c.height=512
  const ctx=c.getContext('2d'),shade=ctx.createLinearGradient(0,0,512,0)
  shade.addColorStop(0,'#dfbd85');shade.addColorStop(.34,'#f7dfb1');shade.addColorStop(.48,'#dec398')
  shade.addColorStop(.5,'#ae8d62');shade.addColorStop(.54,'#e9ca96');shade.addColorStop(.83,'#f7e2b1');shade.addColorStop(1,'#ddbb88')
  ctx.fillStyle=shade;ctx.fillRect(0,0,512,512)
  ctx.fillStyle='#76523d';ctx.font='italic bold 21px Georgia,serif'
  ctx.fillText('Scrooge & Marley',34,48)
  ctx.fillText('December 1843',291,48)
  for(const side of [0,256]){
    ctx.fillStyle='#ad7958'
    for(const col of [22,169,206,232])ctx.fillRect(side+col,65,.9,417)
    ctx.font='italic 13px Georgia,serif'
    for(let j=0;j<23;j++){
      ctx.fillStyle='#bb9975';ctx.fillRect(side+20,66+j*18,213,.8)
      if(j>(side?7:20))continue
      ctx.fillStyle='#715440'
      ctx.fillText(['Mr. J. Fenwick','Received','London & Co.','Postage','Goods on account','Mr. A. Hill','Balance'][j%7],side+28,80+j*18)
      ctx.fillText(String(13*j%87+2),side+176,80+j*18)
      ctx.fillText(String(3*j%12),side+210,80+j*18)
    }
  }
  const map=new T.CanvasTexture(c)
  map.colorSpace=T.SRGBColorSpace;map.anisotropy=4
  return material(0xffffff,map,.8)
}
function ledger(g){
  const b=group(g,.07,5.035,-.16)
  b.rotation.y=PI-.11
  box(b,brown,0,.055,0,3.99,.11,2.79,.04)
  box(b,pages,0,.15,0,3.84,.112,2.68)
  const geo=new T.PlaneGeometry(3.85,2.68,36,2)
  geo.rotateX(-PI/2)
  const pos=geo.attributes.position
  for(let i=0;i<pos.count;i++){
    const t=abs(pos.getX(i))/1.925
    pos.setY(i,.011+.083*sin(PI*pow(t,.68)))
  }
  geo.computeVertexNormals()
  mesh(b,geo,ledgerPage(),0,.206,0)
  box(b,oxblood,.053,.223,1.355,.069,.01,.426).rotation.y=-.18
}
function ink(g){
  const pot=group(g,2.39,5.03,.69)
  turn(pot,black,0,0,0,[[0,0],[.29,0],[.325,.06],[.316,.337],[.18,.45],[.17,.55],[.13,.55],[.13,.42],[0,.42]],8)
  for(const [r,y] of [[.32,.07],[.17,.51],[.183,.56]])ring(pot,brass,0,y,0,r,.023,true)
  const quill=group(pot,0,.48,0)
  quill.rotation.z=-.51
  quill.rotation.x=.23
  const feather=material(0xdad2b7,hide)
  for(const sign of sides){
    const outline=[[0,.59]]
    for(let i=0;i<=34;i++){
      const t=i/34
      const width=pow(sin(t*PI),.78)*(1-.57*t)*.275*(i%5===2?.69:1)
      outline.push([.18*t*t+sign*width,.65+t*1.96])
    }
    for(let i=10;i>=0;i--)outline.push([.18*(i/10)**2,.65+i*.19])
    panel(quill,feather,outline,0,0,-.006,.012,.001)
  }
  cord(quill,pages,[[0,0,.02],[0,.68,.02],[.045,1.64,.023],[.18,2.61,.023]],.022)
}
function candle(g){
  const x=-3.65,z=.01,b=group(g,x,5.03,z)
  turn(b,brass,0,0,0,[[0,0],[.59,0],[.63,.047],[.63,.11],[.58,.15],[.39,.18],[.3,.245],[.31,.3],[.2,.37],
    [.17,.43],[.23,.54],[.18,.64],[.108,.73],[.134,1.07],[.19,1.16],[.15,1.22],[.38,1.26],[.41,1.35],[.35,1.36],
    [.27,1.31],[.205,1.33],[.202,1.58],[.24,1.61],[.24,1.66],[0,1.66]],24)
  for(const [r,y] of [[.61,.116],[.293,.278],[.181,1.167],[.39,1.34],[.223,1.655]])ring(b,gilt,0,y,0,r,.021,true)
  const wax=material(0xffdd9f)
  wax.emissive.set(0x6e3810)
  turn(b,wax,0,1.65,0,[[0,0],[.176,0],[.176,1.17],[.184,1.24],[.14,1.22],[.1,1.185],[0,1.18]])
  for(let j=0;j<10;j++)orb(b,wax,.167*cos(j*2.4),2.81,.167*sin(j*2.4),.027,.1+.19*sin(j)**6,.031)
  box(b,black,0,2.9,0,.027,.16,.026)
  const glow=new T.MeshBasicMaterial({color:0xfff4ac})
  turn(b,glow,0,2.94,0,[[0,0],[.072,.05],[.099,.14],[.082,.25],[0,.527]],12).rotation.z=.115
  const n=64,pixels=new Uint8Array(n*n*4)
  for(let i=0;i<n*n;i++){
    const r=Math.hypot(i%n-31.5,Math.floor(i/n)-31.5)/32
    pixels.set([255,156,52,Math.round(247*max(0,1-r)**3.6)],i*4)
  }
  const map=new T.DataTexture(pixels,n,n)
  map.magFilter=T.LinearFilter;map.needsUpdate=true
  const halo=new T.Sprite(new T.SpriteMaterial({map,transparent:true,blending:T.AdditiveBlending,depthWrite:false}))
  halo.scale.set(3.2,3.6,1);halo.position.set(0,3.13,0)
  const light=new T.PointLight(0xffa23f,8,8,1.8)
  light.position.set(.08,3.12,.16)
  b.add(halo,light)
  g.userData.flame=light
}

export function desk(){
  const g=group()
  for(const side of sides){
    for(const front of sides)leg(g,side*4.57,front*1.95,3.34)
    box(g,walnut,side*4.67,3.96,0,.48,1.35,4.39,.065)
    box(g,bevel,side*4.905,4,0,.08,.97,3.36,.04)
    box(g,walnut,side*4.953,4,0,.05,.79,3.13,.025)
    const face=group(g)
    if(side<0)face.rotation.y=PI
    box(face,ebony,0,4,2.025,9.67,1.37,.52,.052)
    for(const s of [-1,0,1]){
      const x=3.195*s,w=s?2.66:3.61
      box(face,walnut,x,4,2.304,w,1.13,.118,.055)
      box(face,bevel,x,4,2.371,w-.22,.904,.064,.03)
      box(face,walnut,x,4,2.411,w-.37,.758,.057,.026)
      if(s)pull(face,x,4.07,2.45)
      else{
        for(const p of sides)pull(face,x+.99*p,4.07,2.45)
        orb(face,brass,0,4.08,2.458,.098,.134,.025)
        box(face,black,0,4.07,2.484,.047,.129,.012)
      }
    }
    for(const p of sides){
      panel(face,walnut,[[0,0],[p*1.67,0],[p*1.55,-.12],[p*1.06,-.16],[p*.66,-.39],[p*.45,-.76],[0,-.77]],-4.67*p,3.34,1.905,.163)
      cord(face,bevel,[[-3.16*p,3.296,2.115],[-3.77*p,3.22,2.115],[-4.08*p,3,2.115],[-4.3*p,2.671,2.115]],.052,12)
    }
  }
  for(const [h,w,d,t,m] of [[3.31,9.95,4.73,.14,bevel],[4.63,10.21,4.96,.18,bevel],[4.754,10.52,5.12,.105,ebony],
    [4.814,10.68,5.23,.06,brass],[4.91,11,5.5,.18,walnut],[5.008,9.9,4.63,.023,brass],[5.021,9.76,4.49,.018,green]]){
    box(g,m,0,h,0,w,t,d,Math.min(t*.46,.06))
  }
  ledger(g);ink(g);candle(g)
  book(g,brown,3.71,5.034,-.48,2.16,.452,1.53,.1)
  book(g,oxblood,3.79,5.486,-.48,2.06,.364,1.42,-.082)
  book(g,green,3.74,5.85,-.46,1.87,.45,1.33,.142)
  book(g,oxblood,-3.03,5.035,1.63,2.08,.3,1.13,-.077)
  return batch(g)
}

export function chair(){
  const g=group()
  for(const s of sides){
    for(const d of sides)leg(g,s*1.87,d*1.62,1.68,1.03)
    box(g,walnut,s*1.93,1.79,0,.42,.52,3.8,.08)
  }
  box(g,walnut,0,1.83,0,4.53,.57,4.04,.115)
  box(g,bevel,0,1.79,2.005,4.38,.23,.109,.045)
  box(g,oxblood,0,2.46,.18,4.07,.87,3.96,.397,4)
  for(const y of [2.24,2.677])cord(g,seam,[[-1.94,y,.46],[-1.94,y,1.68],[-1.78,y,2],[-1.49,y,2.095],[1.49,y,2.095],[1.78,y,2],[1.94,y,1.68],[1.94,y,.46]],.034,36)

  const back=group(g,0,2.34,-1.32)
  back.rotation.x=-.114
  box(back,walnut,0,2.54,-.155,4.46,5.36,.69,.32,4)
  box(back,oxblood,0,2.62,.116,4.28,5.21,.46,.223,3)
  // Pinched diamond quilting along the backrest
  const panelGeo=new T.PlaneGeometry(4,5,56,70)
  const positions=panelGeo.attributes.position
  const fabric=(x,y)=>{
    const a=x/1.04,b=y/1.49
    const t=abs(sin(PI*(a+b))*sin(PI*(a-b)))
    return .394+.203*t**.45-.061*exp(-16*t)
  }
  for(let i=0;i<positions.count;i++){
    const x=positions.getX(i),y=positions.getY(i)
    positions.setZ(i,fabric(x,y))
  }
  panelGeo.computeVertexNormals()
  mesh(back,panelGeo,oxblood,0,2.63,0)
  for(let i=-3;i<=3;i++)for(let j=-3;j<=3;j++)if((i+j)%2===0){
    orb(back,seam,i*.52,j*.745+2.63,.382,.089,.089,.069)
    orb(back,brass,i*.52,j*.745+2.63,.444,.053,.053,.023)
  }
  for(const s of sides){
    box(back,oxblood,s*2.025,2.648,.388,.496,5.239,.61,.24,3)
    const wing=group(back,s*2.058,0,0)
    wing.rotation.y=.12*s
    const silhouette=[[.06,.08],[1.41,.08],[1.22,1.52],[.99,2],[1.1,2.55],[1.54,3.16],[1.64,3.86],[1.48,4.53],[.87,5.03],[.14,5.1]]
    const w=panel(wing,oxblood,silhouette,0,0,0,.28,.127)
    w.rotation.y=-PI/2
    w.position.x=.14
    const curve=silhouette.map(([z,y])=>[0,y,z+.119])
    cord(wing,seam,curve,.051,35)
    const nailLine=new T.CatmullRomCurve3(curve.map(p=>V(...p)))
    for(let i=8;i<30;i++){
      const p=nailLine.getPointAt(i/30)
      orb(wing,brass,0,p.y,p.z+.047,.052)
    }
    const arm=group(g,s*2.005,0,0)
    box(arm,oxblood,0,2.97,.02,.67,1.96,3.88,.323,3)
    box(arm,oxblood,0,3.891,.128,1.091,1.09,4.065,.535,4)
    orb(arm,oxblood,0,3.892,1.926,.525,.523,.316,20)
    ring(arm,seam,0,3.9,2.125,.405,.051)
    ring(arm,bevel,0,3.9,2.184,.319,.061)
    orb(arm,seam,0,3.9,2.23,.211,.211,.066)
    orb(arm,brass,0,3.9,2.289,.074)
    box(arm,walnut,0,2.759,1.983,.432,1.43,.346,.145,2)
    for(let i=0;i<7;i++)orb(arm,brass,0,2.18+i*.179,2.168,.045)
    box(back,walnut,s*2.188,2.647,-.179,.295,5.17,.46,.131,2)
  }
  for(const [m,z,y,r] of [[walnut,.01,5.27,.157],[bevel,.167,5.33,.075],[oxblood,.381,5.095,.288],[seam,.538,5.194,.042]]){
    cord(back,m,[[-2.18,y-.31,z],[-2,y,z],[-1.43,y+.012,z],[0,y+.35,z],[1.43,y+.012,z],[2,y,z],[2.18,y-.31,z]],r,40)
  }
  for(const s of sides){
    cord(back,bevel,[[0,5.58,.142],[s*.35,5.786,.151],[s*.702,5.702,.154],[s*1.251,5.432,.15]],.088)
  }
  orb(back,walnut,0,5.716,.151,.26,.24,.128)
  orb(back,brass,0,5.716,.263,.147,.151,.063)
  return batch(g)
}

export function chest(){
  const g=group()
  box(g,brown,0,1.133,0,5.76,2.243,3.21,.095,2)
  box(g,ebony,0,.116,0,5.804,.232,3.263,.078)
  box(g,ebony,0,2.249,0,5.791,.123,3.245,.027)
  function lid(m,x,w,h) {
    const outline=[[-1.595,2.298],[1.595,2.298]]
    for(let i=0;i<=16;i++){
      const t=i/8-1
      outline.push([-1.595*t,3.093-.537*t*t+h])
    }
    panel(g,m,outline,x-w/2,0,0,w,.029).rotation.y=PI/2
  }
  lid(brown,0,5.69,0)
  for(const s of sides){
    const face=group(g)
    if(s<0)face.rotation.y=PI
    for(const [y,h] of [[.271,.235],[2.097,.199],[2.431,.233]]){
      box(face,strap,0,y,1.618,5.702,h,.071,.023)
      for(let i=-8;i<=8;i++)orb(face,bronze,i*.319,y,1.663,.035,.035,.019,7)
    }
    for(const d of sides){
      box(face,strap,d*2.719,1.27,1.614,.302,2.546,.091,.034)
      box(face,strap,d*1.684,1.32,1.653,.367,2.53,.089,.031)
      for(const y of [.332,1.919,2.451])orb(face,brass,d*1.684,y,1.702,.065,.062,.03)
      for(const y of [.237,2.021,2.454]){
        box(face,brass,d*2.674,y,1.66,.478,.316,.088,.03)
        box(face,brass,d*2.877,y,1.414,.088,.316,.484,.027)
        for(const p of sides)orb(face,bronze,d*2.674+p*.133,y,1.714,.049,.049,.021)
      }
    }
    lid(strap,s*1.684,.331,.055)
    lid(bronze,s*2.708,.219,.031)
    const end=group(g)
    end.rotation.y=s*PI/2
    for(const y of [.285,2.116,2.439])box(end,strap,0,y,2.881,3.218,.204,.08,.027)
    for(const d of sides){
      box(end,bronze,.557*d,1.47,2.956,.301,.427,.132,.05)
      orb(end,gilt,.557*d,1.47,3.029,.081)
      box(g,bronze,s*1.675,2.204,-1.691,.47,.67,.08,.03)
    }
    cord(end,brass,[[-.55,1.47,3.022],[-.59,1.17,3.092],[-.38,1.033,3.139],[.38,1.033,3.139],[.59,1.17,3.092],[.55,1.47,3.022]],.072)
    const buckle=group(g,s*1.684,1.398,1.762)
    for(const d of sides){
      box(buckle,brass,d*.217,0,0,.061,.496,.084,.025)
      box(buckle,brass,0,d*.221,0,.431,.061,.084,.026)
    }
    box(buckle,brass,0,.125,.024,.051,.327,.048,.014)
  }
  box(g,bronze,0,2.15,1.681,.736,.915,.099,.038)
  box(g,brass,0,2.13,1.776,.367,.926,.112,.042)
  for(const s of sides)for(const y of [1.825,2.443])orb(g,brass,s*.296,y,1.738,.046)
  ring(g,gilt,0,1.919,1.948,.209,.064)
  box(g,bronze,0,1.87,1.92,.132,.128,.391,.042)
  box(g,brass,0,1.45,1.97,.754,.727,.253,.084,2)
  box(g,gilt,0,1.45,2.087,.605,.608,.051,.019)
  orb(g,black,0,1.527,2.124,.087,.087,.024)
  panel(g,black,[[-.036,.02],[.036,.02],[.068,-.165],[-.068,-.165]],0,1.474,2.119,.014,.004)
  return batch(g)
}
