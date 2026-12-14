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
