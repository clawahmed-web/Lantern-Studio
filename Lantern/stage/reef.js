import * as T from 'three'
export function reef(){
 const root=new T.Group()
 const mats=new Map()
 function add(parent,geometry,color,x,y,z){
  if(!mats.has(color))mats.set(color,new T.MeshStandardMaterial({color,roughness:.82,flatShading:true}))
  const mesh=new T.Mesh(geometry,mats.get(color))
  mesh.position.set(x,y,z);parent.add(mesh);return mesh
 }
 const stone=new T.DodecahedronGeometry(1,0)
 const stem=new T.CylinderGeometry(.11,.3,1,6)
 const globe=new T.IcosahedronGeometry(1,1)
 for(let i=0;i<32;i++){
  const a=i*2.39996,r=23+i%7*2.7,x=Math.sin(a)*r,z=Math.cos(a)*r
  if(z>12&&Math.abs(x)<15)continue
  const rock=add(root,stone,[0x155572,0x166478,0x0b394e][i%3],x,.3,z)
  rock.scale.set(3+i%4,1+i%5,2+i%3);rock.rotation.y=a
  const coral=new T.Group();root.add(coral)
  coral.position.set(x,rock.scale.y*.7,z);coral.rotation.y=a
  coral.scale.setScalar(.65+(i%4)*.32)
  const color=[0xff8263,0xe95275,0xe9ad45,0x40cab0][i%4]
  function branch(p,q,width){
   const v=q.clone().sub(p),m=add(coral,stem,color,0,0,0)
   m.position.lerpVectors(p,q,.5);m.scale.set(width,v.length(),width)
   m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize())
   add(coral,globe,color,q.x,q.y,q.z).scale.setScalar(width*.18)
  }
  const V=(...v)=>new T.Vector3(...v)
  branch(V(0,0,0),V(.3,5,0),1.6)
  for(const side of [-1,1]){
   branch(V(0,1,0),V(side*2,3,.3),1)
   branch(V(side*2,3,.3),V(side*2.3,5,.4),.75)
   branch(V(side*1.4,2.4,.2),V(side*1.1,4,-.2),.6)
  }
 }
 const school=new T.Group();root.add(school)
 const tail=new T.ConeGeometry(.68,1,3)
 for(let i=0;i<18;i++){
  const fish=new T.Group();school.add(fish)
  fish.position.set(22*Math.sin(i*1.7),7+(i*7)%9,-5-7*Math.cos(i))
  const c=i%2?0xffb137:0x5ee7de
  add(fish,globe,c,0,0,0).scale.set(1.25,.57,.34)
  add(fish,tail,c,-1.35,0,0).rotation.z=-Math.PI/2
  for(const z of [-.235,.235])add(fish,globe,0x101e36,.78,.09,z).scale.setScalar(.103)
  fish.rotation.y=i%3*.38;fish.scale.setScalar(.5+i%4*.15)
 }
 root.userData.items=school.children.map((group,i)=>({
  group,base:group.position.clone(),scale:group.scale.x,yaw:group.rotation.y*180/Math.PI,
  id:'prop-fish-'+i,name:'سمكة '+(i+1)
 }))
 root.userData.setCount=n=>{
  const count=2+Math.floor(Math.max(0,Math.min(100,+n||0))/6)
  school.children.forEach((fish,i)=>fish.visible=i<count)
  return root.userData.items.slice(0,count)
 }
 return root
}
