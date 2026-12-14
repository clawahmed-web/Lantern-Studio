import * as T from 'three'
import {theater} from './theater.js'
window.makeStage=()=>{
 const renderer=new T.WebGLRenderer({antialias:true}),canvas=renderer.domElement
 renderer.setSize(1440,768,false)
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(19,1.875,.1,350)
 let pending=false,zoom=1
 function paint(){if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;renderer.render(scene,cam)})}}
 const stage=theater(scene,paint)
 const decor=new T.Group();scene.add(decor)
 function obj(geo,x,y,z,color,lit=false){
 const m=new T.Mesh(geo,lit?new T.MeshBasicMaterial({color}):new T.MeshStandardMaterial({color}));decor.add(m);m.position.set(x,y,z);return m}
 const box=(x,y,z,w,h,d,c)=>obj(new T.BoxGeometry(w,h,d),x,y,z,c)
 const rod=(x,y,z,r,b,h,c)=>obj(new T.CylinderGeometry(r,b,h,12),x,y,z,c)
 for(const sign of [-1,1]){
 const x=sign*16,c=0x372932,g=0xbc8047
 rod(x,4,1,.17,.26,8,c);rod(x,.6,1,.42,.75,1.2,c)
 for(let y of [1,2,7,7.6])rod(x,y,1,.32,.32,.14,g)
 rod(x,8,1,.85,.38,.6,c)
 obj(new T.CylinderGeometry(1,.67,2,6),x,9.25,1,0xffda8e,true)
 rod(x,10.6,1,.2,1.4,.8,c);rod(x,11.2,1,.06,.22,.55,g)
 for(let j=0;j<6;j++){let a=j*Math.PI/3;rod(x+.82*Math.sin(a),9.28,1+.82*Math.cos(a),.05,.05,2,c)}
 let light=new T.PointLight(0xffae50,78,17);light.position.set(x,9,2.6);decor.add(light)
 for(let j=0;j<6;j++){let u=sign*(12+j*3);box(u,1.6,-10,.3,3.2,.3,c);box(u,3.1,-10,3,.22,.4,g);box(u,1,-10,3,.19,.28,c)}
 for(let j=0;j<2;j++){let u=sign*(19+j*2),z=7-j*3;box(u,1.45,z,3,2.9,3,0x794122)
 for(let y of [.28,2.65])box(u,y,z,3.15,.34,3.14,0xbb7742)
 box(u,1.45,z+1.53,.32,3.5,.2,0xbb7742).rotation.z=.8}
 }
 function view(){cam.position.set(0,20,107);cam.lookAt(0,11,0);cam.zoom=zoom;cam.updateProjectionMatrix();stage.adapt(cam,false);paint()}
 view()
 return {canvas,show(src,light,close,props,spot){stage.curtain(src);stage.light(light);zoom=close?1.25:1;decor.visible=props;stage.highlight(spot,-8,6);view()},light(v){stage.light(v)},zoom(){zoom=zoom===1?1.28:1;view();return zoom},props(){decor.visible=!decor.visible;paint()},spot(v){stage.highlight(v,-8,6)}}
}
