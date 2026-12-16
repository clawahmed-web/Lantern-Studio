import * as T from 'three'
const builders={}
export function place(name){
 if(!Object.hasOwn(builders,name))return null
 const root=new T.Group(),items=[],materials=new Map()
 function shape(parent,geometry,color,x,y,z,glow=false){
  const key=color+':'+glow
  if(!materials.has(key))materials.set(key,glow?new T.MeshBasicMaterial({color}):new T.MeshStandardMaterial({color,roughness:.84,flatShading:true}))
  const mesh=new T.Mesh(geometry,materials.get(key))
  mesh.position.set(x,y,z);parent.add(mesh);return mesh
 }
 const cube=new T.BoxGeometry(1,1,1)
 function box(parent,color,x,y,z,w,h,d,glow=false){
  const mesh=shape(parent,cube,color,x,y,z,glow)
  mesh.scale.set(w,h,d);return mesh
 }
 function item(label,x,y,z,yaw=0){
  const group=new T.Group();group.position.set(x,y,z);root.add(group)
  items.push({name:label,group,base:group.position.clone(),id:'prop-'+name+'-'+items.length,yaw})
  return group
 }
 const adjust=builders[name]({root,item,shape,box})
 return {root,items,adjust}
}
builders.cave=({root,item,shape})=>{
 const gem=new T.CylinderGeometry(.85,1.25,5,6),tip=new T.ConeGeometry(.85,1.7,6)
 const rock=new T.DodecahedronGeometry(1)
 const gems=new Set()
 for(let i=0;i<48;i++){
  const a=i*2.4,r=32+i%6*3
  if(Math.cos(a)>0 || Math.abs(Math.sin(a))<.37)continue
  const m=shape(root,rock,[0x18223f,0x2a3760,0x30526a][i%3],r*Math.sin(a),0,r*Math.cos(a))
  m.scale.set(6,6+i%8*2,7);m.rotation.y=a
 }
 for(let i=0;i<8;i++){
  const g=item('بلّورة '+(i+1),(i%2?-1:1)*(14+i*1.2),0,-11+Math.floor(i/2)*8,i*17)
  for(let j=-1;j<=1;j++){
   const cluster=new T.Group();g.add(cluster)
   cluster.rotation.z=j*.44;cluster.scale.setScalar(j===0?1.4:.82)
   const color=[0x3bccff,0x8873f3,0x37debd][(i+j+1)%3]
   for(const [geo,h] of [[gem,2.5],[tip,5.85]]){
    const m=shape(cluster,geo,color,-j,h,0)
    m.material.emissive.set(color);gems.add(m.material)
   }
  }
 }
 return v=>{for(const mat of gems)mat.emissiveIntensity=v/100}
}
builders.space=({root,item,shape})=>{
 const ball=new T.SphereGeometry(1,32,20)
 const moons=[]
 for(const [i,[x,y,z,r,c]] of [[-17,15,-6,6,0xe69b53],[18,10,-9,4,0x48b9cf],[9,21,-12,2,0xe26454]].entries()){
  const g=item('كوكب '+(i+1),x,y,z)
  shape(g,ball,c,0,0,0).scale.setScalar(r)
  if(!i)for(const [a,b,color] of [[1.2,1.46,0xffce91],[1.52,1.61,0xffebbd]]){
   const ring=shape(g,new T.RingGeometry(r*a,r*b,80),color,0,0,0,true)
   ring.material.side=T.DoubleSide;ring.rotation.set(1.19,.28,.2)
  }
  const moon=shape(g,ball,0xdad5ff,0,0,0)
  moon.scale.setScalar(r*.21);moons.push({moon,r,i})
 }
 const stars=[]
 for(let i=0;i<850;i++)stars.push(Math.cos(i*2.4)*68,(i*71%127)*.48,Math.sin(i*2.4)*68)
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(stars,3))
 root.add(new T.Points(geo,new T.PointsMaterial({color:0xfffaff,size:.21})))
 return v=>moons.forEach(({moon,r,i})=>{
  const d=r*1.7+v*.06,a=i?2.6:-.7
  moon.position.set(d*Math.cos(a),d*Math.sin(a),0)
 })
}
builders.city=({item,box})=>{
 const blocks=[]
 for(let i=0;i<8;i++){
  const x=(i%2?-1:1)*(7+6*Math.floor(i/2))
  const g=item('برج '+(i+1),x,0,i<6?-12:1)
  const block=new T.Group();g.add(block);blocks.push(block)
  box(block,[0x344165,0x6e4b77,0x304363][i%3],0,8,0,5,16,5)
  box(block,0x9994a9,0,16,0,5.25,.4,5.25)
  box(block,0x292b48,0,1,2.52,1.6,2,.1)
  for(let j=0;j<4;j++){
   const face=new T.Group();block.add(face);face.rotation.y=j*Math.PI/2
   for(let k=0;k<6;k++)box(face,(k+i+j)%3?0xffcb85:0x878cba,0,3+k*2.2,2.51,3.8,.75,.08,true)
  }
 }
 return v=>blocks.forEach((b,i)=>b.scale.y=.92+.5*Math.sin(i*4+v*.05))
}
builders.room=({item,shape,box})=>{
 const g=item('أريكة',-9,0,-7),sofa=new T.Group()
 g.add(sofa)
 box(sofa,0xa54d39,0,3,-2,14,6,1.4)
 for(const x of [-6.4,6.4])box(sofa,0xb85635,x,2,0,1.6,4,6)
 for(const x of [-3,3]){
  box(sofa,0xe79362,x,1.6,.2,6,1.8,4.8)
  box(sofa,0xffb785,x,4,-1,5.8,3.2,1.3).rotation.x=-.15
 }
 const table=item('طاولة',12,0,1)
 box(table,0xaa7447,0,3,0,9,.55,5)
 for(const x of [-4,4])for(const z of [-2,2])box(table,0x643926,x,1.5,z,.5,3,.5)
 const lamp=item('مصباح أرضي',-20,0,-8)
 shape(lamp,new T.CylinderGeometry(1.5,2,.5),0xc09959,0,.25,0)
 box(lamp,0xc09959,0,5,0,.3,10,.3)
 shape(lamp,new T.CylinderGeometry(1.5,3,4,24),0xffda8a,0,10,0,true)
 const shelf=item('مكتبة',17,0,-10)
 for(const x of [-5,5])box(shelf,0xab744a,x,6,0,.5,12,3)
 for(let j=0;j<=4;j++){
  box(shelf,0xc99659,0,3*j,0,10,.4,3)
  if(j<4)for(let i=0;i<9;i++)box(shelf,[0xcd6348,0x3fa19a,0xe9b867][(i+j)%3],i-4,3*j+1.2,0,.9,2,2)
 }
 return v=>sofa.position.x=(v-50)*.16
}
builders.street=({root,item,box,shape})=>{
 const road=new T.Group();root.add(road)
 box(road,0x303143,0,.04,0,22,.08,66)
 for(let i=-5;i<=5;i++)box(road,0xffdd93,0,.1,i*6,.35,.05,3,true)
 for(const side of [-1,1]){
  box(road,0xbc9883,side*13,.22,0,4,.44,66)
  for(let j=0;j<3;j++){
   const g=item('فانوس '+(j+1+(side>0?3:0)),side*13,.44,j*11-12)
   box(g,0x292438,0,5,0,.45,10,.45)
   box(g,0x41344b,0,.75,0,1.3,1.5,1.3)
   box(g,0xffdf88,0,11,0,1.5,2,1.5,true)
   shape(g,new T.ConeGeometry(1.7,1.5,4),0x41344b,0,12.75,0).rotation.y=Math.PI/4
  }
 }
 return v=>road.rotation.y=(v-50)*.003
}
