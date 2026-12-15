const fs=require('fs'),bundle=require('esbuild')
const render=(src)=>bundle.buildSync({stdin:{contents:src,resolveDir:__dirname},bundle:true,
 write:false, minify:true, legalComments:'inline', target:'es2021'}).outputFiles[0].text
const stage=fs.readFileSync('../stage/stage.js','utf8')
 .replaceAll("from './","from '../stage/")
 .replace("const stage=theater(", "const troupe=chimeWorld(scene,canvas,paint);const stage=theater(")
 .replace("renderer.render(scene,cam)", "troupe.frame(now);renderer.render(scene,cam)")
 .replace("  paint()\n }\n const ray=", "  troupe.attach(cast);paint()\n }\n const ray=")
if(!stage.includes("troupe.attach(cast)"))throw Error("Stage API changed")
fs.writeFileSync('work/engine.js',render("import {chimeWorld} from './puppets.js'\n"+stage))
fs.writeFileSync('work/headshots.js',render(`
 import {puppet} from './puppets.js'
 import * as T from 'three'
 const r=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
 const cam=new T.OrthographicCamera(-5.9,5.9,5.9,-5.9,.1,90)
 cam.position.set(1,7.25,36);cam.lookAt(0,5,0)
 const portraits={}
 for(const role of 'yntmsb'){
  const stage=new T.Scene()
  stage.add(new T.HemisphereLight(0xfff0e4,0x9c6f98,1.95))
  for(const [x,y,z,c,i]of [[-6,9,7,0xffdfc2,2.27],[5,6,3,0xe2f5ff,1.13],[3,6,-5,0xffdc85,3.7]]){
   const light=new T.DirectionalLight(c,i);light.position.set(x,y,z);stage.add(light)
  }
  const p=puppet(role)
  stage.add(p.root)
  p.root.rotation.y=-.21
  p.animate(1.2,.54,.21,0)
  r.setSize(360,360);r.render(stage,cam)
  portraits[role]=r.domElement.toDataURL('image/webp',.91)
  if(role==='y'){
   r.setSize(940,940);p.root.rotation.y=.32;p.animate(1.9,1,.32,0)
   r.render(stage,cam);portraits.cover=r.domElement.toDataURL('image/webp',.97)
  }
 }
 window.portraits=portraits
`))
