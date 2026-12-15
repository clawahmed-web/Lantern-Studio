// Original tabletop cast for Last Chime. All dimensions use ten units per puppet.
import * as T from 'three'
const tau=2*Math.PI
const round=new T.SphereGeometry(1,24,16),gem=new T.DodecahedronGeometry(1)
const band=new T.TorusGeometry(1,.102,10,36)
const materials=new Map()
function material(c) {
 if(!materials.has(c)){
  const glow=typeof c==='string'
  materials.set(c,glow?new T.MeshBasicMaterial({color:c}):new T.MeshStandardMaterial({
   color:c,roughness:.65,metalness:c===gold?.32:.02}))
 }
 return materials.get(c)
}
function group(p,x=0,y=0,z=0){
 const g=new T.Group();g.position.set(x,y,z);p.add(g);return g
}
function piece(parent,geometry,c,x,y,z,a=1,b=a,d=a){
 const mesh=new T.Mesh(geometry,material(c))
 mesh.position.set(x,y,z);mesh.scale.set(a,b,d);parent.add(mesh)
 return mesh
}
const ball=(p,...args)=>piece(p,round,...args)
const ring=(p,c,x,y,z,r)=>piece(p,band,c,x,y,z,r)
const stone=(p,...args)=>piece(p,gem,...args)
const gold=0xffb735,honey=0xe2811e,coal=0x24192c,choco=0x401f25,white=0xffeed3,teal=0x087c81,mint=0x4cbdb2,copper=0xc16134
function dial(p,x,y,z,r){
 const g=group(p,x,y,z);g.scale.setScalar(r)
 ball(g,honey,0,0,0,1.12,1.12,.32)
 ball(g,0xfff1ba,0,0,.25,1,1,.14)
 ring(g,gold,0,0,.34,1)
 for(let i=0;i<12;i++){
  const t=tau*i/12
  ball(g,choco,.81*Math.sin(t),.81*Math.cos(t),.34,.038,.095,.035).rotation.z=-t
 }
 for(let i of [-.57,1.01])ball(g,coal,.31*Math.sin(i),.31*Math.cos(i),.41,.049,.39,.036).rotation.z=-i
 ball(g,0xd65138,0,0,.46,.105)
 return g
}
export function puppet(role){
 const root=new T.Group(),body=group(root),face=group(body),eyes=[],arms=[],legs=[]
 let mouth,prop
 const old=role==='n',person=old||role==='y',bird=role==='t',oct=role==='m',star=role==='b'
 const skin=old?0xbc714c:0xe59960
 function expression(dx,y,z,r,blush){
  for(const s of [-1,1]){
   const eye=group(face,s*dx,y,z)
   ball(eye,coal,0,0,0,r*.8,1.16*r,r*.52)
   ball(eye,'#fffbef',-.18*r,.34*r,.51*r,.235*r)
   eyes.push(eye)
   if(blush)ball(face,blush,s*dx*1.44,y-.46,z-.32,.34,.17,.13)
  }
  mouth=group(face,0,y-.76,z+.17)
  ball(mouth,0x531d2e,0,0,0,.32,.36,.12)
  ball(mouth,0xf57d78,0,-.15,.076,.21,.13,.067)
 }
 if(person){
  const hair=old?0xefe3d7:choco,coat=old?0x2d5873:0xf1802e,trim=old?0x892f45:teal
  for(const s of [-1,1]){
   const leg=group(body,.64*s,2.68,0)
   ball(leg,0x273047,0,-.88,0,.52,1.36,.54)
   ball(leg,0x683832,0,-2.1,.15,.61,.47,.93)
   ball(leg,coal,0,-2.45,.14,.62,.2,.95)
   ball(leg,0x87452e,0,-1.65,0,.59,.25,.62)
   legs.push(leg)
  }
  ball(body,coat,0,3.72,0,1.68,1.87,1.23)
  ball(body,0x512a26,0,2.77,0,1.51,.31,1.18)
  ball(body,gold,0,2.78,1.13,.33,.25,.11)
  for(let i=0;i<3;i++)ball(body,gold,0,3.36+.49*i,1.22,.109)
  for(const s of [-1,1]){
   const arm=group(body,1.35*s,4.9,0)
   ball(arm,coat,0,-.9,0,.55,1.29,.59)
   ball(arm,trim,0,-1.72,0,.56,.29,.55)
   ball(arm,skin,0,-2.21,.04,.51,.61,.53)
   ball(arm,skin,-s*.34,-2.06,.29,.25,.34,.26)
   arms.push(arm)
  }
  ball(body,trim,-.83,4,1.07,.43,1.43,.2).rotation.z=-.28
  ball(body,trim,0,5.27,0,1.67,.56,1.45)
  ball(body,old?0xbb4e48:mint,0,5.57,0,1.57,.37,1.38)
  if(!old)dial(body,.91,4.01,1.13,.57)
  else ball(body,gold,-.88,4.47,1.24,.19)
  face.position.y=7.35
  ball(face,skin,0,0,0,2.17,1.94,1.91)
  for(const s of [-1,1]){
   ball(face,skin,s*2.08,-.26,.08,.42,.56,.47)
   ball(face,hair,s*1.8,.61,.12,.46,.99,1.14)
   ball(face,hair,s*.86,.38,1.71,.49,.12,.095).rotation.z=.13*s
   if(old)ring(face,gold,s*.84,-.17,1.87,.68)
  }
  expression(.84,-.16,1.765,.29,0xe17a5f)
  ball(face,skin,0,-.46,1.93,.29,.235,.26)
  if(old){
   ball(face,hair,0,.74,-.67,2.2,1.63,1.53)
   for(const s of [-1,1]){
    ball(face,hair,.53*s,-.75,1.94,.69,.25,.36).rotation.z=-s*.21
    ball(face,hair,s*1.43,1.27,.7,.74,.63,.64)
   }
   mouth.position.y=-1.15
   ball(face,0x21415d,0,1.86,0,1.96,.74,1.81)
   ball(face,0x932f39,0,1.56,0,1.99,.31,1.86)
   ball(face,gold,0,2.53,0,.24)
  }else{
   ball(face,choco,0,.66,-.61,2.23,1.57,1.62)
   for(const s of [-1,0,1])ball(face,hair,s*1.07,.97,1.3,.84,.47,.54).rotation.z=.36
   ball(face,teal,0,1.64,0,2.23,.98,2.07)
   ball(face,0x774129,0,1.48,0,2.32,.37,2.13)
   for(const s of [-1,1]){
    ball(face,0x1f4050,s*.83,1.52,2,.69,.65,.26)
    ring(face,gold,s*.83,1.52,2.19,.67)
    ball(face,'#b2f5f5',s*.83-.18,1.74,2.24,.26,.08,.04).rotation.z=.44
   }
  }
 } else if(bird){
  ball(body,copper,0,3.15,0,2.53,2.8,2.09)
  dial(body,0,3.02,1.82,1.56)
  face.position.y=6.61
  ball(face,0x285365,0,0,0,3.41,2.94,2.6)
  for(const s of [-1,1]){
   stone(face,teal,2.21*s,2.02,0,.83,1.59,.98).rotation.z=-s*.58
   ball(face,white,s*1.36,.13,1.99,1.38,1.4,.66)
   ring(face,gold,s*1.36,.13,2.55,1.26)
   let wing=group(body,s*2.17,4.57,0)
   for(let j=0;j<3;j++)ball(wing,[teal,mint,0x27727f][j],s*j*.55,-1.42+j*.13,j*.02,.69,2.03-j*.28,.7)
   arms.push(wing)
   ball(body,gold,1.19*s,.53,.28,.87,.47,.9)
  }
  expression(1.34,.17,2.67,.63)
  stone(face,gold,0,-.63,2.88,.66,.57,.55)
  mouth.position.y=-1.11
 } else if(oct){
  face.position.y=5.91
  ball(face,0xe24d61,0,0,0,3.92,3.64,3.29)
  ball(face,0xff8668,0,-.79,.53,3.81,2.75,2.95)
  for(let i=0;i<8;i++){
   let a=tau*i/8+.4,t=group(body,1.92*Math.sin(a),3.27,1.86*Math.cos(a))
   t.rotation.y=a
   for(let j=0;j<6;j++)ball(t,j===5?0xfba071:0xea5668,0,-j*.62+j*j*.033,j*j*.087,1.02-j*.095)
   legs.push(t)
  }
  expression(1.47,-.52,3.24,.51,0xe74d59)
  for(const s of [-1,1])ball(face,choco,s*1.42,.6,3.02,.69,.145,.17).rotation.z=.17*s
  ball(face,0x234679,.49,3.14,0,2.52,.64,2.11)
  ball(face,white,.49,3.62,0,1.87,.54,1.63)
  ring(face,gold,.49,3.36,1.98,.39)
 } else if(star){
  let outline=new T.Shape()
  for(let i=0;i<10;i++){
   const x=Math.sin(i*Math.PI/5)*(i%2?2.8:5),y=Math.cos(i*Math.PI/5)*(i%2?2.8:5)
   if(i)outline.lineTo(x,y);else outline.moveTo(x,y)
  }
  outline.closePath()
  face.position.y=4.89
  piece(face,new T.ExtrudeGeometry(outline,{depth:1.45,bevelThickness:.55,bevelSize:.38,bevelSegments:6}),gold,0,0,-.72)
  ball(face,0xffcf55,0,.05,.72,2.99,2.81,1.28)
  expression(1.07,.04,1.87,.45,0xee7850)
  prop=piece(face,new T.TorusGeometry(4.71,.102,12,64),'#ffeb9c',0,2.6,0);prop.rotation.x=1.36
 } else{
  stone(body,0x335b89,0,3,0,2.66,2.81,2.39)
  face.position.y=6.7
  stone(face,0x5889a1,0,0,0,3.97,3.53,3.29)
  stone(face,0x213556,0,-.18,2.35,2.98,2.02,1.02)
  expression(1.23,-.04,3.32,.52)
  for(const eye of eyes)eye.children[0].material=material('#8cfbf0')
  for(const s of [-1,1]){
   stone(body,0x304d75,s*1.49,.95,0,1.4,1,1.75)
   const arm=group(body,s*2.75,4.12,0)
   stone(arm,0x6b9db7,0,-1,0,1.45,1.86,1.45)
   stone(arm,0x3ebbb1,0,-2.46,0,1.12,.78,1)
   arms.push(arm)
   stone(face,0x35e6cb,s*1.77,2.52,0,.71,1.62,.68).rotation.z=-s*.46
  }
  stone(body,'#63f3df',0,3.1,2.16,.67,.93,.57)
 }
 const phase=role.charCodeAt(0)*.74
 function animate(t,talking=0,jaw=0,moving=0,gesture=''){
  const u=t+phase,w=Math.sin(9.3*t),breathe=Math.sin(2.54*u)
  const level=person?.07:.21
  body.position.y=level*(1+breathe)+moving*Math.abs(w)*.18
  face.rotation.x=.045*breathe+.085*talking*Math.sin(t*7)
  face.rotation.z=.04*Math.sin(u*2)+.082*talking*Math.cos(t*3)
  if(star)prop.rotation.z=u*.42
  for(const eye of eyes)eye.scale.y=Math.min(1,.09+Math.abs((u%3.62)-1.81)*10)
  mouth.scale.y=.14+jaw*1.05
  mouth.scale.x=.98-.17*jaw
  arms.forEach((arm,i)=>{
   const dir=i?1:-1
   const wave=talking*(.76+.4*Math.sin(t*5))
   arm.rotation.x=dir*.65*moving*w-(i?wave*.56:.08)
   arm.rotation.z=dir*(bird?.91+Math.sin(t*7)*.64:.22+.06*breathe+(i?wave:.12))
  })
  legs.forEach((leg,i)=>{
   if(oct)leg.rotation.x=Math.sin(i+3*t)*.29
   else leg.rotation.x=(i?-.63:.63)*moving*w
  })
  body.rotation.z=gesture==='laugh'&&role==='y'?.21*Math.sin(7*t)*moving:0
 }
 animate(0)
 return {root,animate}
}

export function chimeWorld(scene,canvas,paint){
 const cache=new Map()
 let active=[],next=0
 const effects=group(scene)
 const dust=new Float32Array(3*126)
 for(let i=0;i<126;i++)dust.set([Math.sin(i*153)*28,1+(i*53%109)*.18,Math.cos(i*7)*15],3*i)
 const geometry=new T.BufferGeometry()
 geometry.setAttribute('position',new T.BufferAttribute(dust,3))
 const sparks=new T.Points(geometry,new T.PointsMaterial({color:0xffd98b,size:.105,opacity:.62,transparent:true}))
 effects.add(sparks)
 const workshop=group(effects)
 const plank=new T.BoxGeometry(1,1,1)
 for(let i=-12;i<=12;i++){
  const x=3*i
  piece(workshop,plank,i%2?0x17354c:0x193a4a,x,12,-14,3,28,.45)
  piece(workshop,plank,0x553431,x,2.35,-13.5,2.91,4.7,.53)
  piece(workshop,plank,0x976a3c,x,4.65,-13.1,3,.2,.18)
  piece(workshop,plank,0x1d4551,x-1.47,13.5,-13.7,.095,17,.12)
 }
 for(const side of [-1,1]){
  for(let i=0;i<3;i++){
   const x=(10+i*5.8)*side,y=11+Math.sin(i*4+side)*3
   dial(workshop,x,y,-12.5,1.37+.38*i)
   ball(workshop,honey,x,y+4,-12.6,.066,4,.066)
  }
 }
 for(let i=-11;i<=11;i++){
  ball(workshop,'#ffdc83',i*2.1,16+1.47*Math.cos(i*.5),-11,.16)
 }
 const clock=dial(workshop,0,11,-12,4.2)
 const pendulum=group(workshop,0,7,-11.45)
 ball(pendulum,gold,0,-1.98,0,.094,2.24,.095)
 ball(pendulum,honey,0,-4,0,.8,.8,.22)
 const bell=group(effects,0,13,-2)
 const profile=[[0,.9],[.6,.86],[.8,.62],[1.03,.2],[1.2,-.7],[1.65,-1.06],[1.68,-1.26],[0,-1.26]]
 piece(bell,new T.LatheGeometry(profile.map(([x,y])=>new T.Vector2(x,y)),36),gold,0,0,0,1.65)
 ring(bell,honey,0,1.9,0,.58);ball(bell,honey,0,-2.18,0,.69)
 ball(bell,choco,0,5.2,0,.08,3,.08)
 function attach(cast){
  active=[]
  for(const p of cache.values())p.root.visible=false
  for(const c of cast.values()){
   const role=c.data.chimeRole
   if(!'yntmsb'.includes(role)||role?.length!==1||c.data.obj)continue
   if(!cache.has(role)){
    const p=puppet(role);cache.set(role,p);scene.add(p.root)
   }
   const p=cache.get(role)
   c.card.material.colorWrite=c.card.material.depthWrite=false
   p.root.visible=true
   active.push({c,p,role})
  }
  effects.visible=!!active.length
  workshop.visible=canvas.dataset.world==='room'
  bell.visible=canvas.dataset.world==='stage'
 }
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
 function frame(now){
  const state=window.chimeMotion?.()||{}
  const t=reduced?0:now*.001
  for(const {c,p,role} of active){
   const h=c.card.scale.y,who=role===state.who
   p.root.position.copy(c.group.position);p.root.position.y=c.card.position.y-h/2
   p.root.scale.setScalar(h*.1)
   c.shade.scale.set(h*.75,h*.36,1)
   p.root.rotation.y=c.group.rotation.y
   p.animate(t,who?1:0,who?state.jaw:0,!reduced&&state.walk&&role==='y'?1:0,state.name)
  }
  sparks.rotation.y=t*.043
  if(workshop.visible)pendulum.rotation.z=.27*Math.sin(t*3)
  if(bell.visible)bell.rotation.z=state.name==='dawn'||state.name==='chorus'?.45*Math.cos(3.9*t):.045*Math.sin(t*2)
 }
 function tick(now){
  if(active.length&&canvas.isConnected&&!document.hidden&&!reduced&&now>next){paint();next=now+40}
  requestAnimationFrame(tick)
 }
 effects.visible=false
 requestAnimationFrame(tick)
 return {attach,frame}
}
