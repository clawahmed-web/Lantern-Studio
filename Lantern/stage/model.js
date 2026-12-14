import * as T from 'three'
// Only geometry. No external libraries, textures or material references.
export function model(text){
 if(typeof text!=='string'||text.length>2000000)throw Error()
 const points=[],tri=[]
 for(const raw of text.split('\n')){
  const [kind,...args]=raw.split('#')[0].trim().split(/\s+/)
  if(kind==='v'){
   const xyz=args.slice(0,3).map(Number)
   if(xyz.length!==3||xyz.some(n=>!Number.isFinite(n)||Math.abs(n)>1e7))throw Error()
   points.push(xyz)
  }else if(kind==='f'){
   const face=args.map(token=>{
    const n=Number(token.split('/')[0])
    const xyz=points[n<0?points.length+n:n-1]
    if(!xyz)throw Error()
    return xyz
   })
   if(face.length<3||face.length>256)throw Error()
   for(let i=2;i<face.length;i++){
    if(tri.length>=450000)throw Error()
    tri.push(...face[0],...face[i-1],...face[i])
   }
  }
 }
 if(!tri.length)throw Error()
 const g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(tri,3))
 g.center()
 const size=g.boundingBox.getSize(new T.Vector3())
 if(size.y<1e-6||Math.max(size.x,size.z)>size.y*20){g.dispose();throw Error()}
 g.scale(1/size.y,1/size.y,1/size.y)
 g.computeVertexNormals()
 return g
}
window.validModel=text=>{try{model(text).dispose();return true}catch{return false}}
