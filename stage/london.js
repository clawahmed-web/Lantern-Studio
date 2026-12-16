import * as T from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const {sin,cos,PI}=Math
const v=(...p)=>new T.Vector3(...p)
const finish=(color,roughness=.64,metalness=.05)=>new T.MeshStandardMaterial({color,roughness,metalness})
const iron=finish(0x282a2a,.36,.47), edge=finish(0x504538,.31,.51)
const brass=finish(0xc89248,.31,.57), snow=finish(0xeaf3ff,.87,0)
const axis=v(0,1,0)

// All fittings with a common finish share a single draw call.
function workshop(name) {
  const batches=new Map()
  let placement=new T.Matrix4()
  function locate(x,y,z,yaw=0) {
    placement.makeRotationY(yaw).setPosition(x,y,z)
  }
  function add(mat,g,x=0,y=0,z=0) {
    g.translate(x,y,z).applyMatrix4(placement)
    if(!batches.has(mat)) batches.set(mat,[])
    batches.get(mat).push(g.index?g.toNonIndexed():g)
  }
  function block(m,x,y,z,w,h,d,r=0) {
    add(m,r?new RoundedBoxGeometry(w,h,d,1,r):new T.BoxGeometry(w,h,d),x,y,z)
  }
  function oval(m,x,y,z,a,b=a,c=a,n=10) {
    add(m,new T.SphereGeometry(1,n,6).scale(a,b,c),x,y,z)
  }
  function turned(m,x,z,profile,n=20,angle=0) {
    add(m,new T.LatheGeometry(profile.map(([y,r])=>new T.Vector2(r,y)),n,angle),x,0,z)
  }
  function rod(m,p,q,r,s=r,n=8) {
    const a=v(...p), b=v(...q), delta=b.clone().sub(a)
    const geo=new T.CylinderGeometry(s,r,delta.length(),n)
    geo.applyQuaternion(new T.Quaternion().setFromUnitVectors(axis,delta.normalize()))
    add(m,geo,...a.lerp(b,.5).toArray())
  }
  function curve(m,points,r) {
    const path=new T.CatmullRomCurve3(points.map(p=>v(...p)))
    add(m,new T.TubeGeometry(path,points.length*3,r,6))
  }
  function build() {
    const group=new T.Group()
    group.name=name
    for(const [mat,list] of batches) {
      const mesh=new T.Mesh(mergeGeometries(list),mat)
      mesh.castShadow=mesh.receiveShadow=!mat.isMeshBasicMaterial
      group.add(mesh)
    }
    return group
  }
  return {locate,add,block,oval,turned,rod,curve,build}
}

// Map the glass per pane, with brighter light at the gas mantle.
function texture(fn) {
  const data=new Uint8Array(128*128*4)
  for(let i=0;i<128*128;i++) data.set(fn((i%128-63.5)/64,((i>>7)-63.5)/64),4*i)
  const map=new T.DataTexture(data,128,128)
  map.magFilter=map.minFilter=T.LinearFilter
  map.colorSpace=T.SRGBColorSpace
  map.needsUpdate=true
  return map
}
const glassMap=texture((x,y)=>{
  const core=Math.exp(-2.3*x*x-1.8*(y+.19)**2)
  const flame=Math.exp(-32*x*x-7*(y+.17)**2)
  return [255,126+99*core+28*flame,25+119*core+105*flame,255]
})
glassMap.wrapS=T.RepeatWrapping
glassMap.repeat.x=4
const panes=new T.MeshBasicMaterial({map:glassMap,toneMapped:false})
const haloMap=texture((x,y)=>[255,255,255,255*Math.max(0,1-Math.hypot(x,y))**2.5])

export function lamp() {
  const {block,oval,turned,curve,rod,add,build}=workshop('Gas lantern')
  // Stepped cast footing and tapered, reeded shaft.
  block(iron,0,.155,0,1.65,.31,1.65,.06)
  turned(iron,0,0,[[.25,.8],[.4,.8],[.45,.73],[.5,.73],[.57,.65],[.65,.62],[.74,.54],
    [1,.51],[2.74,.44],[2.9,.49],[3,.49],[3.07,.43],[3.22,.39],[3.37,.27],
    [3.55,.25],[9.52,.185],[9.58,.27],[9.98,.28],[10.03,.21],[10.25,.21],
    [10.38,.33],[10.6,.27],[10.8,.4],[11.04,.62],[11.13,.62],[11.13,0]],28)
  for(let i=0;i<12;i++){
    const x=sin(i*PI/6), z=cos(i*PI/6)
    rod(edge,[.51*x,.83,.51*z],[.45*x,2.8,.45*z],.049,.035)
    rod(iron,[.25*x,3.57,.25*z],[.18*x,9.55,.18*z],.032,.023)
    oval(brass,.5*x,.8,.5*z,.054)
    oval(snow,.84*x,.156,.82*z,.29+.18*cos(i*5),.12+.036*sin(i),.41)
  }
  for(const [y,r,b] of [[.55,.68,0],[.79,.57,1],[2.74,.49,0],[3,.49,1],[3.47,.3,0],[3.58,.29,1],[9.53,.29,1],[10,.3,1],[10.38,.34,0],[10.58,.32,1],[11.01,.62,1]]) {
    turned(b?brass:edge,0,0,[[y-.07,r*.83],[y-.038,r],[y+.034,r],[y+.06,r*.83]])
  }
  for(const s of [-1,1]) {
    rod(iron,[0,9.77,0],[1.48*s,9.77,0],.1,.083)
    oval(brass,1.49*s,9.77,0,.135)
    oval(snow,.97*s,9.86,0,.54,.051,.085)
    curve(iron,[[.22*s,8.82,0],[.57*s,9.28,0],[.98*s,9.62,0],[1.13*s,9.43,0],[.99*s,9.36,0]],.053)
    curve(edge,[[.23*s,10.14,0],[.47*s,10.45,0],[.72*s,10.61,0],[.78*s,10.83,0],[.65*s,10.95,0]],.048)
  }
  // Square tapered lantern. Radii here describe the corners of the frame.
  const frame=(m,profile)=>turned(m,0,0,profile,4,PI/4)
  frame(iron,[[10.91,.48],[11.15,1.17],[11.27,1.17],[11.32,1.05],[11.32,0]])
  frame(brass,[[11.18,1.18],[11.22,1.18]])
  add(panes,new T.CylinderGeometry(1.49,1.04,2.38,4,1,true,PI/4),0,12.49,0)
  for(const s of [-1,1]) for(const t of [-1,1]){
    rod(iron,[s*.74,11.27,t*.74],[s*1.07,13.76,t*1.07],.084,.099)
    oval(brass,s*1.09,13.91,t*1.09,.09,.18,.09)
    oval(snow,s*.73,11.32,t*.74,.17,.063,.12)
    curve(edge,[[.74*s,13.72,1.09*t],[.88*s,13.42,1.06*t],[1.04*s,13.25,1.03*t]],.036)
    curve(edge,[[1.09*s,13.72,.74*t],[1.06*s,13.42,.88*t],[1.03*s,13.25,1.04*t]],.036)
  }
  frame(edge,[[13.31,1.455],[13.36,1.47]])
  frame(iron,[[13.61,0],[13.61,1.56],[13.71,1.62],[13.76,1.8],[13.9,1.8],[13.99,1.46],[14.69,.47],[14.69,0]])
  frame(brass,[[13.77,1.813],[13.81,1.813]])
  frame(snow,[[13.86,1.81],[13.95,1.83],[14.05,1.52],[14.78,.49],[14.78,0]])
  turned(iron,0,0,[[14.64,.39],[14.9,.39],[14.94,.49],[15.04,.49],[15.18,.13],[15.28,.09]])
  oval(snow,0,15.065,0,.518,.105,.518)
  oval(brass,0,15.36,0,.143,.17,.143)
  rod(edge,[0,15.41,0],[0,15.7,0],.095,.001)
  const group=build()
  const halo=new T.Sprite(new T.SpriteMaterial({map:haloMap,color:0xff962e,opacity:.66,
    blending:T.AdditiveBlending,depthWrite:false,transparent:true,toneMapped:false}))
  halo.position.y=12.4
  halo.scale.set(8,8,1)
  halo.raycast=()=>{}
  halo.onBeforeRender=()=>{
    const t=performance.now()*.001
    halo.material.opacity=.65+.035*sin(6.7*t)+.023*sin(15.2*t)
  }
  group.add(halo)
  return group
}

export function fence() {
  const {block,turned,add,oval,build}=workshop('Snowy railings')
  const mortar=finish(0x64574b,.96),stone=finish(0x726456,.79)
  const brick=[0x884332,0x69392d,0x935241,0x743b33].map(c=>finish(c,.87))
  block(mortar,0,.39,0,8.96,.78,.755)
  for(let row=0;row<3;row++) {
    for(let i=0;i<9+(row%2);i++){
      const left=Math.max(-4.5,i-4.5-(row%2)*.5)
      const right=Math.min(4.5,i-3.5-(row%2)*.5)
      block(brick[(i*7+row*2+i*row*3)%4],(left+right)*.5,.13+.26*row,0,right-left-.022,.24,.82,.024)
    }
  }
  block(stone,0,.86,0,9,.19,1.04,.043)
  block(snow,0,.987,0,8.98,.125,1.035,.058)
  for(const x of [-4.19,4.19]) {
    block(iron,x,2.57,0,.32,3.34,.32,.035)
    for(const y of [1.19,3.53,4.2]){
      block(edge,x,y,0,.455,.14,.455,.027)
      block(brass,x,y+.066,0,.425,.034,.425)
    }
    turned(iron,x,0,[[4.2,.22],[4.34,.28],[4.43,.28],[4.49,.13],[4.57,.12]])
    oval(edge,x,4.72,0,.217,.274,.217)
    oval(snow,x,4.929,0,.193,.108,.202)
    oval(snow,x,1.009,0,.302,.171,.465)
  }
  for(const y of [1.37,3.45,4.13]){
    block(iron,0,y,0,8.39,.13,.19,.022)
    block(snow,0,y+.081,0,8.33,.054,.202,.022)
  }
  for(let i=-6;i<=6;i++){
    const x=.596*i
    block(iron,x,2.66,0,.098,3.35,.098)
    for(const y of [1.5,3.29,4.25]) block(edge,x,y,0,.155,.133,.155,.018)
    turned(iron,x,0,[[4.28,.063],[4.37,.092],[4.46,.152],[4.57,.116],[4.84,0]],6)
    oval(brass,x,4.36,0,.09,.047,.091)
    if(i<6) {
      add(iron,new T.TorusGeometry(.273,.039,6,18),x+.298,3.79,0)
      oval(snow,x+.297,1.039,.239,.393,.082+.047*cos(i*4),.263)
    }
  }
  return build()
}

export function gifts() {
  const {block,oval,rod,add,locate,build}=workshop('Christmas parcels')
  const red=finish(0xa61d2b,.49),green=finish(0x114f41,.41),cream=finish(0xf1d097)
  const gold=finish(0xffbf52,.32,.37),ruby=finish(0xcd2538,.33),leaf=finish(0x276338,.5)
  leaf.side=ruby.side=gold.side=T.DoubleSide

  function holly(x,y,z,s) {
    for(const angle of [-.67,.17,.93]) {
      const shape=new T.Shape()
      shape.moveTo(0,0)
      for(const sign of [1,-1]){
        const points=[[0,0],[.29,.22],[.6,.25],[1,0]]
        if(sign<0)points.reverse()
        for(let i=1;i<4;i++){
          const [a,b]=points[i-1], [c,d]=points[i]
          shape.quadraticCurveTo((a+c)/2,sign*((b+d)/2-.119),c,d*sign)
        }
      }
      add(leaf,new T.ShapeGeometry(shape,4).scale(s,s,1).rotateZ(angle).rotateX(-.3),x,y,z)
      rod(green,[x,y,z],[x+.82*s*cos(angle),y+.78*s*sin(angle),z-.24*s*sin(angle)],.015,.006)
    }
    for(const dx of [-1,1])oval(ruby,x+dx*s*.15,y,z+.039,.144*s)
    oval(ruby,x,y+.19*s,z+.08,.138*s)
  }

  function parcel(x,y,z,yaw,w,h,d,paper,ribbon) {
    locate(x,y,z,yaw)
    const s=w*.244
    block(paper,0,h*.5,0,w,h,d,.033)
    block(paper,0,h-.113,0,w+.054,.225,d+.054,.019)
    block(ribbon,0,h-.185,0,w+.06,.033,d+.06)
    for(const side of [-1,1]){
      block(ribbon,0,h*.5,side*(d/2+.015),s*.44,h,.048,.009)
      block(ribbon,side*(w/2+.015),h*.5,0,.049,h,s*.42,.011)
      block(ribbon,0,h*.5+side*(h*.5-.005),0,w+.063,.039,s*.42,.009)
      block(ribbon,0,h*.5+side*(h*.5-.008),0,s*.44,.063,d+.066,.01)
      // Repeating gilt diamonds across the face of each parcel.
      for(let i=-3;i<=3;i++) if(i)
        for(let j=1;j<5;j++){
          const px=i*w/7.4+((j%2)-.5)*.075
          add(ribbon,new T.BoxGeometry(.054,.054,.011).rotateZ(PI/4),px,(h-.2)*j/5,side*d/2)
        }
      // Satin loops folded into the knot.
      const path=new T.CatmullRomCurve3([[0,.19],[.43,.6],[.91,.72],[1.04,.42],[.81,.18],[.28,.12],[0,.16]]
        .map(([px,py])=>v(side*s*px,h+s*py,s*px*.094)))
      const vertices=[], faces=[]
      path.getPoints(20).forEach(({x,y,z},i)=>{
        vertices.push(x,y,z-.156*s,x,y,z+.156*s)
        const k=i*2
        if(i)faces.push(k-2,k-1,k,k,k-1,k+1)
      })
      const strip=new T.BufferGeometry()
      strip.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
      strip.setAttribute("uv",new T.Float32BufferAttribute(new Float32Array(vertices.length*2/3),2))
      strip.setIndex(faces)
      strip.computeVertexNormals()
      add(ribbon,strip)
      add(ribbon,new T.BoxGeometry(.29*s,.03,.99*s).rotateY(side*.7),side*.35*s,h+.05,.41*s)
    }
    block(ribbon,0,h+s*.21,0,.39*s,.388*s,.466*s,.064)
    holly(-.099,h-.34,d*.5+.113,.32*w)
  }
  parcel(-.94,.024,-.16,.035,2.91,1.58,2.23,red,gold)
  parcel(-.98,1.64,-.18,-.14,2.31,1.39,1.76,green,gold)
  parcel(1.51,.024,.43,-.11,1.82,1.82,1.87,cream,ruby)
  return build()
}
