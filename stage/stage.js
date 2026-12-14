import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import * as T from 'three'
import {lamp,fence} from './london.js'
import {chest} from './interior.js'
import {theater,radialMap} from './theater.js'
window.makeStage=()=>{
 const renderer=new T.WebGLRenderer({antialias:true}),canvas=renderer.domElement
 renderer.setSize(1440,768,false)
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(19,1.875,.1,350)
 let pending=false,zoom=1
 function paint(){if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;renderer.render(scene,cam)})}}
 const stage=theater(scene,paint)
 const decor=new T.Group();scene.add(decor)
 for(const [make,x,z,yaw] of [[lamp,-19,-4,0],[lamp,19,-5,0],[fence,-23,-7,12],[fence,23,-8,-12],[chest,-14,6,10]]){
  const prop=make();prop.position.set(x,0,z);prop.rotation.y=yaw*Math.PI/180;decor.add(prop)
 }
 const cast=new Map(),shadowMap=radialMap([[0,1],[.42,.65],[1,0]])
 function actors(list){
  const ids=new Set(list.map(p=>p.id))
  for(const [id,c] of cast)if(!ids.has(id)){
   scene.remove(c.group)
   c.card.material.map?.dispose()
   for(const o of c.group.children){o.material.dispose();o.geometry.dispose()}
   cast.delete(id)
  }
  for(const a of list){
   if(!cast.has(a.id)){
    const group=new T.Group()
    const card=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({transparent:true,alphaTest:.04,side:T.DoubleSide}))
    const shade=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({color:0x0a0605,map:shadowMap,transparent:true,opacity:.9,depthWrite:false}))
    shade.rotation.x=-Math.PI/2;shade.position.y=.04
    group.add(card,shade);scene.add(group)
    cast.set(a.id,{group,card,shade})
   }
   const c=cast.get(a.id),{card,group,shade}=c
   if(c.src!==a.src){
    c.src=a.src;card.visible=false;card.material.map?.dispose()
    let texture=new T.TextureLoader().load(a.src,tex=>{
     if(c.src!==a.src||cast.get(a.id)!==c){tex.dispose();return}
     card.visible=true;c.aspect=tex.image.width/tex.image.height;card.scale.x=card.scale.y*c.aspect
     shade.scale.x=card.scale.x*1.4;paint()
    })
    texture.colorSpace=T.SRGBColorSpace;card.material.map=texture;card.material.needsUpdate=true
   }
   const z=Math.max(-14,Math.min(16,(a.y-81)*1.6))
   const h=a.size*.36
   group.position.set((a.x-50)*.65,0,z)
   card.scale.set(h*(c.aspect||.5),h,1);card.position.y=h/2
   shade.scale.set(card.scale.x*1.4,2,1)
  }
  paint()
 }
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
  orbit.target.set(0,id==='inside'?7:11,0)
  cam.position.fromArray(({front:[0,20,107],side:[65,30,68],top:[0,96,1],inside:[0,10,32]})[id])
  orbit.update();view()
 }
 function step(f){cam.position.sub(orbit.target).multiplyScalar(f).add(orbit.target);orbit.update()}
 preset('front')
 return {canvas,actors,preset,step,show(src,light,close,props,spot){
  stage.curtain(src);stage.light(light);cam.zoom=close?1.25:1;decor.visible=props;stage.highlight(spot,-8,6);view()
 }}
}
