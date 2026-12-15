import {quality} from './quality.js'
import {model} from './model.js'
import {place} from './places.js'
import {reef} from './reef.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import * as T from 'three'
import {lamp,fence,gifts} from './london.js'
import {chest,chair,desk} from './interior.js'
import {theater,radialMap} from './theater.js'
window.makeStage=()=>{
 const renderer=new T.WebGLRenderer({antialias:true}),canvas=renderer.domElement
 renderer.shadowMap.enabled=true
 renderer.shadowMap.type=T.PCFSoftShadowMap
 renderer.shadowMap.autoUpdate=false
 const resolution=quality(renderer)
 let lastDrawEnd=null
 function setQuality(mode){if(resolution.select(mode))paint()}
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(19,1.875,.1,350)
 let pending=null,dirty=false,inView=true,draws=0
 function visible(){return !document.hidden&&inView&&canvas.isConnected}
 function requestPaint(){
  if(pending!==null||!dirty||!visible())return
  // Slow, isolated edits do not measure animation throughput.
  if(lastDrawEnd===null||performance.now()-lastDrawEnd>40)resolution.reset()
  pending=requestAnimationFrame(now=>{
   pending=null
   if(!visible())return
   dirty=false
   resolution.sample(now)
   renderer.render(scene,cam)
   lastDrawEnd=performance.now()
   draws++
   canvas.dispatchEvent(new Event('painted'))
  })
 }
 function paint(){dirty=true;requestPaint()}
 function visibility(){
  resolution.reset()
  if(visible())requestPaint()
  else if(pending!==null){cancelAnimationFrame(pending);pending=null}
 }
 document.addEventListener('visibilitychange',visibility)
 if(window.IntersectionObserver){
  const observer=new IntersectionObserver(entries=>{
   inView=entries.at(-1).isIntersecting
   visibility()
  })
  observer.observe(canvas)
 }
 function shadowPaint(){renderer.shadowMap.needsUpdate=true;paint()}
 const stage=theater(scene,shadows=>shadows?shadowPaint():paint())
 let sea,activePlace=null
 const loadedPlaces=new Map()
 const decor=new T.Group();scene.add(decor)
 // Keep the first five slots stable for existing projects.
 const contact=radialMap([[0,1],[.4,.86],[.62,.57],[.8,.2],[1,0]])
 const catalog=[
  [lamp,'الفانوس الأيسر',-19,-4,0,3,2.5],[lamp,'الفانوس الأيمن',19,-5,0,3,2.5],
  [fence,'السياج الأيسر',-23,-7,12,11,2],[fence,'السياج الأيمن',23,-8,-12,11,2],
  [chest,'الصندوق',-14,6,10,8,5],[chair,'الكرسي الوثير',11,4,-27,8,6],
  [desk,'مكتب الحسابات',-11,2,9,15,8],[gifts,'هدايا العيد',17,6,-12,7,5]
 ]
 let props=[]
 const stageProps=catalog.map(([make,name,x,z,yaw,w,d],i)=>{
  const group=new T.Group()
  const shade=new T.Mesh(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({
   color:0x100707,transparent:true,map:contact,opacity:.83,depthWrite:false}))
  shade.rotation.x=-Math.PI/2;shade.position.y=.022
  shade.raycast=()=>{}
  decor.add(group,shade)
  return {group,shade,make,base:new T.Vector3(x,0,z),yaw,id:'prop-'+i,name,hidden:i>=5}
 })
 function setProp(p){
  const {group,data}=p
  if(p.make&&!data.hidden){
   if(!group.children.length)group.add(p.make())
  }
  group.position.set((data.x-50)*.65,data.lift,(data.y-81)*1.6)
  group.rotation.y=data.yaw*Math.PI/180
  group.scale.setScalar(data.size/50)
  group.visible=!data.hidden
  if(p.shade){
   const shadow=p.shade
   shadow.visible=group.visible
   shadow.position.set(group.position.x,.022,group.position.z)
   shadow.scale.copy(group.scale)
   shadow.rotation.z=group.rotation.y
   shadow.material.opacity=.83/(1+Math.max(data.lift,0))
   shadowPaint()
  }
 }
 function furniture(s){
  if(!props.length)return []
  const field=decor.visible?'furniture':activePlace?'items_'+canvas.dataset.world:'fish'
  if(!Array.isArray(s[field]))s[field]=[]
  const values=s[field]
  return props.map((p,i)=>{
   const old=values[i]||{}
   const num=(k,f)=>Number.isFinite(old[k])?old[k]:f
   const data={id:p.id,name:p.name,x:num('x',50+p.base.x/.65),y:num('y',81+p.base.z/1.6),
    size:num('size',(p.scale||1)*50),lift:num('lift',p.base.y),yaw:num('yaw',p.yaw),hidden:old.hidden??!!p.hidden}
   values[i]=p.data=data
   setProp(p)
   return data
  })
 }
 const cast=new Map(),shadowMap=radialMap([[0,1],[.42,.65],[1,0]])
 let castUnit=.36
 function scaleCast(percent){
  const unit=.36*percent/100,ratio=unit/castUnit
  if(ratio===1)return
  for(const c of cast.values()){
   const {card,shade}=c
   card.position.y+=card.scale.y*(ratio-1)/2
   card.scale.x*=ratio;card.scale.y*=ratio
   if(c.obj)card.scale.z*=ratio
   shade.scale.x*=ratio
  }
  castUnit=unit
  paint()
 }
 function actors(list,percent=100){
  castUnit=.36*percent/100
  select(null)
  const ids=new Set(list.map(p=>p.id))
  for(const [id,c] of cast)if(!ids.has(id)||list.find(a=>a.id===id).obj!==c.obj){
   scene.remove(c.group)
   c.card.material.map?.dispose()
   for(const o of c.group.children){o.material.dispose();o.geometry.dispose()}
   cast.delete(id)
  }
  for(const a of list){
   if(!cast.has(a.id)){
    const group=new T.Group()
    const card=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({transparent:true,alphaTest:.04,side:T.DoubleSide}))
    if(a.obj){
     card.geometry.dispose();card.material.dispose()
     card.geometry=model(a.obj)
     card.material=new T.MeshStandardMaterial({color:0xffb260,side:T.DoubleSide,flatShading:true})
    }
    const shade=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({color:0x0a0605,map:shadowMap,transparent:true,opacity:.9,depthWrite:false}))
    shade.rotation.x=-Math.PI/2;shade.position.y=.04
    group.add(card,shade);scene.add(group)
    cast.set(a.id,{group,card,shade,obj:a.obj,aspect:a.obj?1:undefined})
   }
   const c=cast.get(a.id),{card,group,shade}=c
   if(!a.obj&&c.src!==a.src){
    c.src=a.src;card.visible=false;card.material.map?.dispose()
    let texture=new T.TextureLoader().load(a.src,tex=>{
     if(c.src!==a.src||cast.get(a.id)!==c){tex.dispose();return}
     card.visible=true;c.aspect=tex.image.width/tex.image.height;card.scale.x=card.scale.y*c.aspect
     shade.scale.x=card.scale.x*1.4;paint()
    })
    texture.colorSpace=T.SRGBColorSpace;card.material.map=texture;card.material.needsUpdate=true
   }
   if(a.obj)card.material.color.set(/^#[0-9a-f]{6}$/i.test(a.tint)?a.tint:0xffb260)
   c.data=a;c.previousPose=null
   const z=Math.max(-14,Math.min(16,(a.y-81)*1.6))
   const h=a.size*castUnit
   group.position.set((a.x-50)*.65,0,z)
   card.scale.set(h*(c.aspect||.5),h,card.material.isMeshStandardMaterial?h:1);card.position.y=h/2+(+a.lift||0);group.rotation.y=(+a.yaw||0)*Math.PI/180
   shade.material.opacity=.9/(1+(+a.lift||0))
   shade.scale.set(card.scale.x*1.4,2,1)
  }
  paint()
 }
 const ray=new T.Raycaster(),ground=new T.Plane(new T.Vector3(0,1,0),0)
 const pixel=document.createElement('canvas');pixel.width=pixel.height=1
 const context=pixel.getContext('2d',{willReadFrequently:true})
 const marker=new T.Mesh(new T.RingGeometry(1.6,1.8,48),new T.MeshBasicMaterial({color:0xffdb84,side:T.DoubleSide}))
 marker.rotation.x=-Math.PI/2;marker.visible=false;scene.add(marker)
 let selected=null,grab=null,listener=()=>{}
 function select(c){
  selected=c
  marker.visible=!!c
  if(c)marker.position.set(c.group.position.x,.09,c.group.position.z)
  listener(c?.data||null);paint()
 }
 function change(key,value){
  if(!selected)return
  const {group,data,card,aspect,shade}=selected
  selected.previousPose=null
  data[key]=value
  if(!card){
   setProp(selected)
   select(selected)
   return
  }
  if(key==='x'||key==='y'){
   group.position.x=(data.x-50)*.65
   group.position.z=(data.y-81)*1.6
   select(selected);return
  }
  group.rotation.y=(+data.yaw||0)*Math.PI/180
  const h=data.size*castUnit
  card.scale.set(h*(aspect||.5),h,card.material.isMeshStandardMaterial?h:1);card.position.y=h/2+(+data.lift||0)
  shade.scale.x=card.scale.x*1.4
  shade.material.opacity=.9/(1+(+data.lift||0))
  paint()
 }
 function pointer(e){
  const box=canvas.getBoundingClientRect()
  cam.updateMatrixWorld();scene.updateMatrixWorld()
  ray.setFromCamera(new T.Vector2(2*(e.clientX-box.left)/box.width-1,1-2*(e.clientY-box.top)/box.height),cam)
 }
 function pick(){
  const cards=[...cast.values()].filter(c=>c.card.visible)
  const candidates=props.filter(p=>p.group.visible)
  for(const hit of ray.intersectObjects([...cards.map(c=>c.card),...candidates.map(c=>c.group)],true)){
   if(!cards.some(c=>c.card===hit.object)){
    if(!hit.object.isMesh||hit.object.material?.blending===T.AdditiveBlending)continue
    let node=hit.object
    while(node&&!candidates.some(p=>p.group===node))node=node.parent
    if(node)return candidates.find(p=>p.group===node)
    continue
   }
   if(!hit.object.material.map)return cards.find(c=>c.card===hit.object)
   const image=hit.object.material.map.image
   context.clearRect(0,0,1,1)
   context.drawImage(image,Math.floor(hit.uv.x*image.width),Math.floor((1-hit.uv.y)*image.height),1,1,0,0,1,1)
   if(context.getImageData(0,0,1,1).data[3]>18)return cards.find(c=>c.card===hit.object)
  }
 }
 canvas.addEventListener('pointerdown',e=>{
  if(!e.isPrimary||e.button!==0||grab)return
  pointer(e)
  const c=pick()
  select(c)
  if(!c)return
  const plane=ground.clone()
  plane.constant=-Math.max(0,Math.min(cam.position.y-1,c.card?.position.y??c.group.position.y+2))
  const hit=ray.ray.intersectPlane(plane,new T.Vector3())
  if(!hit)return
  grab={x:e.clientX,y:e.clientY,id:e.pointerId,plane,offset:c.group.position.clone().sub(hit)}
  orbit.enabled=false;canvas.setPointerCapture(e.pointerId);e.stopImmediatePropagation()
 },true)
 canvas.addEventListener('pointermove',e=>{
  if(!grab||e.pointerId!==grab.id)return
  pointer(e)
  const hit=ray.ray.intersectPlane(grab.plane,new T.Vector3())
  if(!hit)return
  hit.add(grab.offset)
  if(Math.hypot(e.clientX-grab.x,e.clientY-grab.y)>6)grab.dragged=true
  selected.previousPose=null
  const {group,data}=selected
  group.position.x=T.MathUtils.clamp(hit.x,-30,30)
  group.position.z=T.MathUtils.clamp(hit.z,-12.8,16)
  data.x=50+group.position.x/.65;data.y=81+group.position.z/1.6
  if(selected.shade&&!selected.card)setProp(selected)
  select(selected)
 },true)
 function end(e){
  if(grab?.id!==e.pointerId)return
  const tap=e.type==='pointerup'&&!grab.dragged&&Math.hypot(e.clientX-grab.x,e.clientY-grab.y)<=6&&selected?.data.id==='base-actor'
  grab=null;orbit.enabled=true;canvas.dispatchEvent(new Event('moved'))
  if(tap)canvas.dispatchEvent(new Event('heroTap'))
 }
 for(const name of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(name,end,true)
 const orbit=new OrbitControls(cam,canvas)
 orbit.minDistance=8;orbit.maxDistance=154;orbit.maxPolarAngle=Math.PI*.49
 orbit.target.set(0,11,0)
 orbit.addEventListener('change',view)
 function view(){
  cam.updateProjectionMatrix();stage.adapt(cam,false)
  canvas.dataset.angle=Math.round(orbit.getAzimuthalAngle()*180/Math.PI)
  canvas.dataset.distance=orbit.getDistance().toFixed(1)
  paint()
 }
 function preset(id){
  const views={front:[0,.088,106,10.3],wide:[0,.153,128,9.1],left:[-.53,.23,102,9.1],
   side:[.53,.23,102,9.1],stage:[0,.185,75,8]}
  if(id==='chair'){
   const seat=stageProps[5]
   if(!decor.visible||!seat.group.visible)return
   const unit=Math.max(.55,seat.group.scale.y)
   orbit.target.copy(seat.group.position)
   orbit.target.y+=4*unit
   const a=seat.group.rotation.y+.68
   cam.position.set(Math.sin(a)*33,8,Math.cos(a)*33).multiplyScalar(unit).add(orbit.target)
  }else if(Object.hasOwn(views,id)&&(canvas.dataset.world==='stage'||!canvas.dataset.world)){
   const [angle,tilt,r,y]=views[id]
   orbit.target.set(0,y,0)
   cam.position.setFromSphericalCoords(r,Math.PI/2-tilt,angle).add(orbit.target)
  }else{
   orbit.target.set(0,id==='inside'?7:11,0)
   cam.position.fromArray(({front:[0,20,107],side:[65,30,68],top:[0,96,1],inside:[0,10,32]})[id]||[0,20,107])
  }
  orbit.update();view()
 }
 function step(f){cam.position.sub(orbit.target).multiplyScalar(f).add(orbit.target);orbit.update()}
 function snapshot(){
  return {eye:cam.position.toArray(),target:orbit.target.toArray()}
 }
 function recall(v){
  if(![v?.eye,v?.target].every(arr=>Array.isArray(arr)&&arr.length===3&&arr.every(n=>Number.isFinite(n)&&Math.abs(n)<500)))return preset('front')
  cam.position.fromArray(v.eye);orbit.target.fromArray(v.target)
  if(orbit.target.distanceTo(cam.position)<1)return preset('front')
  orbit.update();view()
 }
 preset('front')
 function lighting(s){
  const settings=s.lighting||{}
  const read=(key,d,min,max)=>Number.isFinite(settings[key])?T.MathUtils.clamp(settings[key],min,max):d
  stage.light(['sunset','night','day','work'][s.rig]||'sunset')
  const power=read('power',100,10,180)
  stage.highlight(!!s.spot,-8,6)
  stage.tune({power,gel:/^#[a-f0-9]{6}$/i.test(settings.gel)?settings.gel:null,
    azimuth:read('azimuth',null,-180,180),spotX:read('spotX',-8,-27,27),spotZ:read('spotZ',6,-14,16),
    brightness:read('brightness',null,0,100)})
  for(const c of cast.values())if(!c.obj)c.card.material.color.setScalar(Math.min(1.25,power/100))
  paint()
 }
 function frame(id,a){
  const c=cast.get(id)
  if(!c)return
  // Repeated end poses during a longer narration need no further GPU work.
  const prev=c.previousPose
  if(prev&&prev.x===a.x&&prev.y===a.y&&prev.yaw===a.yaw&&prev.lift===a.lift&&prev.size===a.size)return
  c.previousPose={...a}
  const h=a.size*castUnit
  c.group.position.set((a.x-50)*.65,0,Math.max(-14,Math.min(16,(a.y-81)*1.6)))
  c.group.rotation.y=a.yaw*Math.PI/180
  c.card.position.y=h/2+a.lift
  c.card.scale.set(h*(c.aspect||.5),h,c.obj?h:1)
  c.shade.scale.x=c.card.scale.x*1.4
  c.shade.material.opacity=.9/(1+a.lift)
  paint()
 }
 // Match the screen-relative decision rectangles to the actor's projected feet.
 function foot(id){
  const actor=cast.get(id)
  if(!actor)return null
  cam.updateMatrixWorld()
  const point=actor.group.position.clone()
  point.y=actor.card.position.y-actor.card.scale.y/2
  point.project(cam)
  if(point.z< -1||point.z>1)return null
  return {x:50*(point.x+1),y:50*(1-point.y)}
 }
 return {canvas,setQuality,drawCount:()=>draws,foot,frame,snapshot,recall,actors,scaleCast,lighting,furniture,change,choose(id){select(cast.get(id)||props.find(p=>p.id===id))},listen(fn){listener=fn},preset,step,show(src,light,close,showProps,spot,world,amount,custom){
  props=[]
  if(activePlace)activePlace.root.visible=false
  activePlace=null
  if(!custom){
   if(!loadedPlaces.has(world))loadedPlaces.set(world,place(world))
   activePlace=loadedPlaces.get(world)
   if(activePlace){
    if(!activePlace.root.parent)scene.add(activePlace.root)
    activePlace.root.visible=true
    props=activePlace.items
    activePlace.adjust?.(Math.max(0,Math.min(100,Number(amount??50))))
   }
  }
  canvas.dataset.built=String(!!activePlace)
  if(world==='sea'&&!custom){
   if(!sea){sea=reef();scene.add(sea)}
   sea.visible=true
   props=sea.userData.setCount(amount??50)
  }else if(sea)sea.visible=false
  canvas.dataset.reef=String(!!sea?.visible)
  stage.world(world);canvas.dataset.world=world
  showProps=showProps&&world==='stage'
  if(showProps)props=stageProps
  orbit.maxDistance=world==='stage'?154:96
  orbit.update()
  stage.curtain(src);stage.light(light);cam.zoom=close?1.25:1;decor.visible=showProps;stage.highlight(spot,-8,6);view()
 }}
}
