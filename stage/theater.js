import * as T from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const {sin,cos,PI}=Math
const point=(...xyz)=>new T.Vector3(...xyz)
const material=(color, roughness=.8, metalness=0)=>new T.MeshStandardMaterial({color, roughness, metalness})
const basic=color=>new T.MeshBasicMaterial({color})
function mesh(group,geo,mat,x=0,y=0,z=0) {
  const o=new T.Mesh(geo,mat)
  o.position.set(x,y,z)
  group.add(o)
  return o
}
const box=(g,m,x,y,z,w,h,d)=>mesh(g,new T.BoxGeometry(w,h,d),m,x,y,z)
function pole(g,m,a,b,r) {
  let begin=point(...a), end=point(...b), axis=end.clone().sub(begin)
  const o=mesh(g,new T.CylinderGeometry(r,r,axis.length(),9),m)
  o.position.lerpVectors(begin,end,.5)
  o.quaternion.setFromUnitVectors(point(0,1,0),axis.normalize())
  return o
}
function batch(g) {
  const mats=new Map()
  for(const obj of [...g.children]){
    if(!obj.isMesh || obj.material.transparent) continue
    obj.updateMatrix()
    const geo=obj.geometry.index?obj.geometry.toNonIndexed():obj.geometry.clone()
    if(!mats.has(obj.material)) mats.set(obj.material,[])
    mats.get(obj.material).push(geo.applyMatrix4(obj.matrix))
    g.remove(obj)
  }
  mats.forEach((geos,m)=>mesh(g,mergeGeometries(geos),m))
  return g
}
function canvasMap(w,h,draw) {
  const c=document.createElement('canvas')
  c.width=w; c.height=h
  draw(c.getContext('2d'),w,h)
  const t=new T.CanvasTexture(c)
  t.colorSpace=T.SRGBColorSpace
  return t
}

function floorMap() {
  let seed=53
  const rnd=()=> (seed=Math.imul(16807,seed)>>>0)/4294967296
  const t=canvasMap(2048,1024,(ctx,w,h)=>{
    ctx.fillStyle='#241612'
    ctx.fillRect(0,0,w,h)
    const dy=32
    for(let y=0;y<h;y+=dy) {
      for(let x=-rnd()*650;x<w;){
        const l=330+Math.round(600*rnd())
        const warmth=rnd()*14
        let lightness=rnd()*12+38
        const wood=ctx.createLinearGradient(0,y,0,y+dy)
        for(let i=0;i<=6;i++)wood.addColorStop(i/6,'hsl('+(24+warmth*.34)+', '+(28+warmth)+'%, '+ (lightness+rnd()*6-(i===6?12:0)) +'%)')
        ctx.fillStyle=wood
        ctx.fillRect(x,y,l-1.8,dy-1.7)
        ctx.save()
        ctx.beginPath();ctx.rect(x,y,l-1.8,dy-1.7);ctx.clip()
        for(let i=0;i<250;i++){
          const a=x+rnd()*l,b=y+rnd()*dy, len=rnd()**2*l
          ctx.lineWidth=.1+rnd()*1.5
          ctx.strokeStyle=rnd()<.4?'rgba(252,226,181,'+(rnd()*.27)+')':'rgba(43,20,10,'+(rnd()*.33)+')'
          ctx.beginPath()
          ctx.moveTo(a-len*.5,b)
          ctx.quadraticCurveTo(a,b+sin(b)*rnd()*6,a+len*.5,b+rnd()*2)
          ctx.stroke()
        }
        for(let i=0;i<3;i++){
          const a=x+rnd()*l,b=y+rnd()*dy
          for(let j=1;j<7;j++){
            ctx.beginPath()
            ctx.ellipse(a,b,j*j*rnd()+3,j*.86,0,0,PI*2)
            ctx.lineWidth=.8
            ctx.strokeStyle='rgba(42,21,13,' +(.38/j)+')'
            ctx.stroke()
          }
        }
        ctx.fillStyle='rgba(255,235,210,.34)';ctx.fillRect(x,y+dy-3,l,1)
        ctx.fillStyle='rgba(33,25,19,.75)'
        for(const left of [x+7,x+l-9])for(const top of [y+6,y+dy-7]){
          ctx.beginPath();ctx.arc(left,top,1.55,0,PI*2);ctx.fill()
        }
        ctx.restore()
        x+=l
      }
    }
    const data=ctx.getImageData(0,0,w,h)
    for(let i=0;i<data.data.length;i+=4) {
      let n=rnd()*30-15
      for(let k=0;k<3;k++)data.data[i+k]+=n
    }
    ctx.putImageData(data,0,0)
  })
  t.wrapS=t.wrapT=T.RepeatWrapping
  t.repeat.set(1.9,1.92)
  t.anisotropy=8
  return t
}

export function radialMap(stops) {
  return canvasMap(128,128,c=>{
    const grad=c.createRadialGradient(64,64,0,64,64,64)
    stops.forEach(([k,v])=>grad.addColorStop(k,'rgba(255,255,255,'+v+')'))
    c.fillStyle=grad;c.fillRect(0,0,128,128)
  })
}
const additive={transparent:true,depthWrite:false,blending:T.AdditiveBlending}
function curtains(sign,cloth,brass) {
  const g=new T.Group()
  // Deep concertina folds, gathered at a gold tie near the lower third.
  const geo=new T.PlaneGeometry(1,1,192,52), a=geo.attributes.position, colors=[]
  for(let i=0; i<a.count; i++){
    const u=a.getX(i)+.5, t=a.getY(i)+.5
    const tie=Math.min(1,Math.abs(t-.25)*2.35)
    const sweep=t<.25 ? 2.25*(1-Math.exp(-11*(.25-t))) : 8*Math.pow(t-.25,1.54)
    const wave=u*51+.38*sin(u*20+t*6)+.31*cos(u*62)
    const fold=sin(wave)+sin(2*wave+.55)*.22
    const x=27.6+u*12-sweep*(1-u)
    const z=13.6+fold*(.54+.28*tie)+.36*cos(u*12)+tie*.32
    a.setXYZ(i,sign*x,t*36+.02+.14*(1-t)*sin(u*37),z)
    const c=new T.Color('#950c22').multiplyScalar((.64+.38*fold)*(.55+.5*sin(t*PI)))
    colors.push(c.r,c.g,c.b)
  }
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  geo.computeVertexNormals()
  const curtain=mesh(g,geo,cloth)
  curtain.receiveShadow=true
  const tie=[]
  for(let i=0;i<=26;i++){
    let t=i/26
    tie.push(point(sign*(28.5-1.5*sin(t*PI)),8.6+t*.63,14.5-1.8*t))
  }
  for(let i=0;i<3;i++){
    const path=new T.CatmullRomCurve3([point(sign*38,9,14.96),point(sign*29,8.4+i*.17,14.95),...tie.map(v=>v.clone().add(point(0,i*.17,0)))])
    mesh(g,new T.TubeGeometry(path,48,.087,6,false),brass)
  }
  pole(g,brass,[sign*28.1,8.65,14.95],[sign*27.65,6.36,15.3],.052)
  mesh(g,new T.SphereGeometry(.21,10,9),brass,sign*27.65,6.4,15.3)
  mesh(g,new T.CylinderGeometry(.13,.37,1.15,12),brass,sign*27.65,5.7,15.3)
  // More legs behind the main drape
  const leg=curtain.clone()
  leg.position.set(sign*5,0,-19)
  g.add(leg)
  return g
}

// A pleated border hides the top of the painted drop and the fly loft.
function border() {
  const g=new T.Group()
  const geo=new T.PlaneGeometry(1,1,440,26),attrs=geo.attributes.position,colors=[]
  const line=[]
  for(let i=0;i<attrs.count;i++) {
    const x=attrs.getX(i)*84, v=attrs.getY(i)+.5
    const pleat=cos(x*3.3+sin(x*1.43)+sin(v*4+x*.5)*.52)
    const c=cos(2*PI*x/19)
    const y=25.64 + v*42+(.69+.53*c)*(1-v)**3
    const z=6.1+pleat*.49+.25*sin(9*x)+.95*c*(1-v)
    attrs.setXYZ(i,x,y,z)
    const color=new T.Color('#750d20').multiplyScalar((.56-.4*pleat)*(.4+.6*Math.exp(-3*v)))
    colors.push(color.r,color.g,color.b)
    if(v<.0001)line.push(point(x,y+.16,z+.06))
  }
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  geo.computeVertexNormals()
  mesh(g,geo,new T.MeshStandardMaterial({vertexColors:true,roughness:1}))
  const braid=material(0x8f5b29,.62,.3)
  mesh(g,new T.TubeGeometry(new T.CatmullRomCurve3(line),620,.06,5,false),braid)
  return g
}

function auditorium() {
  const g=new T.Group()
  const backs=new RoundedBoxGeometry(2,2.5,.53,3,.255)
  const velvet=material(0x45101c)
  const seats=new T.InstancedMesh(backs,velvet,33*12),o=new T.Object3D()
  let n=0
  for(let row=0;row<12;row++)for(let i=-16;i<=16;i++){
    if(Math.abs(i)<1) continue
    o.position.set(i*2.21+Math.sign(i)*.78,-3.8+row*.56,28+row*3.65-.012*i*i)
    o.rotation.set(.135,-i*.012,0)
    o.updateMatrix()
    seats.setMatrixAt(n++,o.matrix)
  }
  seats.count=n
  g.add(seats)
  const charcoal=material(0x0a080d)
  box(g,charcoal,0,-5.3,47,81,1,56).rotation.x=-.15
  box(g,charcoal,0,11,76,94,42,1)
  for(const sign of [1,-1]) box(g,charcoal,sign*40,12,26,1,45,100)
  return g
}

function lightingTruss(lens,glow,beam,black,chrome) {
  const g=new T.Group()
  for(let y of [25.8,27.1]) for(let z of [8,9.1]) pole(g,chrome,[-36,y,z],[36,y,z],.12)
  for(let x=-36,i=0;x<36;x+=1.4,i++) {
    pole(g,chrome,[x,i%2?27.1:25.8,9.1],[x+1.4,i%2?25.8:27.1,9.1],.055)
    if(i%6===0) pole(g,black,[x,26,8.5],[x,40,8.5],.085)
  }
  for(let x of [-25,-21.2,-17.4,-12,-8.3,-3.7,0,3.7,8.3,12,17.4,21.2,25]){
    pole(g,chrome,[x,25.8,9],[x,24.8,9],.09)
    const height=24.5+.23*cos(x)
    let dir=point(-x*.018,-1,.58+cos(x)*.45).normalize()
    const center=point(x,height,9)
    function cylinder(m,r,h,offset) {
      const o=mesh(g,new T.CylinderGeometry(r,r,h,18),m)
      o.position.copy(center).addScaledVector(dir,offset)
      o.quaternion.setFromUnitVectors(point(0,1,0),dir)
      return o
    }
    cylinder(black,.68,1.57,0)
    cylinder(chrome,.7,.1,-.55)
    cylinder(chrome,.77,.13,.72)
    cylinder(black,.74,.22,.86)
    const face=cylinder(lens,.59,.16,.94)
    const sprite=new T.Sprite(glow)
    sprite.position.copy(face.position).addScaledVector(dir,.18)
    sprite.scale.set(5.5,5.5,1)
    g.add(sprite)
    const light=mesh(g,new T.PlaneGeometry(10,16),beam)
    light.rotation.z=-x*.008
    light.position.set(x+sin(light.rotation.z)*8,face.position.y-8,face.position.z)
  }
  return batch(g)
}
// Public rehearsal set. The woodwork sits in front of a painted night drop.
function winterHall(){
  const g=new T.Group()
  const sky=canvasMap(2048,1024,(c,w,h)=>{
    let seed=18
    const rnd=()=> (seed=Math.imul(16807,seed)>>>0)/4294967296
    const air=c.createLinearGradient(0,0,0,h)
    for(const [a,b] of [[0,'#091225'],[.5,'#537992'],[.75,'#c8ab8a'],[1,'#243747']])air.addColorStop(a,b)
    c.fillStyle=air;c.fillRect(0,0,w,h)
    const haze=c.createRadialGradient(1040,384,6,1040,384,355)
    haze.addColorStop(0,'#f6f4d2');haze.addColorStop(.24,'#e1eced99');haze.addColorStop(1,'#adcdd000')
    c.fillStyle=haze;c.fillRect(0,0,w,h)
    for(let row=0;row<4;row++){
      const dark=['#5e7582','#334c5e','#203644','#142430'][row]
      for(let x=-5;x<w;){
        const width=50+rnd()*115,y=450+row*103+rnd()*152
        c.fillStyle=dark
        c.fillRect(x,y,width,1024)
        c.fillRect(x+12,y-46,14,50)
        c.fillRect(x+8,y-49,22,7)
        c.beginPath();c.moveTo(x-5,y);c.lineTo(x+.45*width,y-34);c.lineTo(x+width+4,y);c.closePath();c.fill()
        c.fillStyle='#bedbe08c';c.fillRect(x,y,width,5)
        for(let j=0;j<4;j++)for(let i=0;i<width/27-1;i++){
          c.fillStyle=rnd()>.67?'#ffce7bba':'#1d2a3980'
          c.fillRect(x+12+i*26,y+20+j*44,11,19)
        }
        x+=width
      }
    }
    for(let i=0;i<2500;i++){
      c.fillStyle='rgba(231,242,255,'+rnd()*.84+')'
      c.beginPath();c.arc(rnd()*w,rnd()*h,rnd()**3*3+.47,0,2*PI);c.fill()
    }
  })
  const frame=material(0x39231e),edge=material(0x71432a),trim=material(0xbf8849,.5,.35),panel=material(0x18262d)
  const night=mesh(g,new T.PlaneGeometry(71,35),new T.MeshBasicMaterial({map:sky}),0,17.5,-18.84)
  for(const x of [-32,-16,0,16,32]){
    box(g,panel,x,15,-18.2,6.5,31,.9)
    for(const s of [-1,1]){
      box(g,frame,x+3.22*s,15,-17.6,.65,31,.88)
      box(g,edge,x+3.22*s,15,-17.12,.3,31,.14)
      box(g,trim,x+2.82*s,15,-17.45,.1,31,.15)
      box(g,edge,x+2.12*s,15.85,-17.71,.16,16,.18)
    }
    for(const y of [7.86,23.84])box(g,edge,x,y,-17.71,4.38,.16,.18)
    if(x===32)continue
    for(const dx of [6.45,9.55])box(g,frame,x+dx,16,-18.1,.17,23,.24)
    for(const y of [10,15,20,25])box(g,frame,x+8,y,-18.07,9.4,.19,.28)
  }
  box(g,frame,0,2.8,-17.3,71,5.6,.83)
  for(let i=-7;i<=7;i++){
    box(g,edge,i*4.72,2.8,-16.85,4.28,4.25,.12)
    box(g,frame,i*4.72,2.8,-16.72,4,4,.23)
  }
  for(const y of [.33,5.36,25.4,26.5]){
    box(g,edge,0,y,-16.87,71,.42,1.65)
    box(g,trim,0,y+.17,-16.03,71,.07,.09)
  }
  return batch(g)
}

export function theater(scene,dirty) {
  const black=material(0x17141a,.66,.2), chrome=material(0x504848,.37,.55)
  const brass=material(0xd09a47,.5,.45)
  const cloth=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:1})
  const dark=material(0x160f13)
  scene.background=new T.Color(0x0e0b10)
  const decks=new T.Group()
  scene.add(decks)
  const wood=floorMap()
  const stageMat=new T.MeshStandardMaterial({map:wood,roughness:.63,metalness:.04,bumpMap:wood,bumpScale:.035})
  stageMat.color.set(0xb3a499)
  const floor=mesh(scene,new T.PlaneGeometry(68,38,1,1),stageMat)
  floor.rotation.x=-PI/2; floor.receiveShadow=true
  box(decks,dark,0,-3.1,0,68,6,37.94)
  box(decks,material(0x41241d),0,-.28,19,68,.5,.25)
  box(decks,brass,0,-.49,19.14,68,.065,.05)
  box(decks,black,0,-.88,19,68,.37,.32)
  const skyMaterial=basic(0xffffff)
  const loader=new T.TextureLoader(), maps=new Map()
  const backdrop=mesh(scene,new T.PlaneGeometry(71,39.94),skyMaterial,0,18.3,-19.1)
  const rear=box(scene,dark,0,17.95,-19.32,87,36.1,.25)
  const valance=border()
  scene.add(valance)
  const seats=auditorium()
  scene.add(seats)
  const drapes=[curtains(1,cloth,brass),curtains(-1,cloth,brass)]
  drapes.forEach((g,i)=>{g.position.x=i===0?-4.1:4.1;scene.add(g)})
  const glowMap=radialMap([[0,1],[.12,.67],[.24,.29],[.43,.115],[.68,.045],[1,0]])
  const glow=new T.SpriteMaterial({map:glowMap,...additive})
  const lens=basic(0xfff3cf)
  const beamMap=canvasMap(256,256,(ctx,w,h)=>{
    for(let i=0;i<h;i++) {
      const t=i/h
      let s=13+t*115
      const grad=ctx.createLinearGradient(128-s,0,128+s,0)
      for(let k=0;k<=14;k++) grad.addColorStop(k/14,'rgba(255,255,255,'+(Math.sin(k/14*PI)**1.5*(1-t)**3.6)+')')
      ctx.fillStyle=grad; ctx.fillRect(0,i,w,1)
    }
  })
  const beam=new T.MeshBasicMaterial({map:beamMap,...additive,side:T.DoubleSide})
  const rack=lightingTruss(lens,glow,beam,black,chrome)
  scene.add(rack)
  const footGlow=new T.SpriteMaterial({map:glowMap,color:0xff9f40,opacity:.65,...additive})
  for(let x=-25;x<=25;x+=5){
    box(decks,black,x,.14,18.56,1.8,.28,.8)
    box(decks,chrome,x,.275,18.46,1.55,.12,.42)
    box(decks,lens,x,.365,18.48,1.28,.1,.33)
    const s=new T.Sprite(footGlow)
    s.scale.set(3.45,1.34,1)
    s.position.set(x,.47,18.7)
    decks.add(s)
  }
  batch(decks)
  const amb=new T.HemisphereLight()
  const key=new T.DirectionalLight()
  key.castShadow=true
  key.shadow.mapSize.set(1024,1024)
  Object.assign(key.shadow.camera,{left:-42,right:42,top:39,bottom:-36,near:1,far:124})
  key.shadow.bias=-.00035; key.shadow.normalBias=.035; key.shadow.radius=2
  const rim=new T.DirectionalLight()
  rim.position.set(18,16,-28)
  const front=new T.DirectionalLight()
  front.position.set(1,7,29)
  const spot=new T.SpotLight(0xffe5bc,0,72,Math.PI/9,.36,1.7)
  const disk=mesh(scene,new T.PlaneGeometry(23,23),new T.MeshBasicMaterial({map:radialMap([[0,.9],[.55,.65],[.87,.06],[1,0]]),color:0xffce86,opacity:.35,...additive}))
  disk.rotation.x=-PI/2
  scene.add(amb,key,rim,front,spot,spot.target)
  const presets={
    sunset:['horizon',0xffe4d4,0x997986,.93,0xffd197,2.5,0xffab4a,2.17,0xffe2d2,.64,0xffbb68,.21],
    day:['day',0xdbeeff,0xc1afb1,1.43,0xfff5e3,2.35,0xffefd8,1.38,0xe5ecff,.49,0xfff4ce,.09],
    night:['night',0x7b9ced,0x60476e,.9,0x9ab8fd,.89,0xaacdff,1.87,0x788ed8,.27,0x90b7ff,.34],
    work:['day',0xf1f5ff,0xc7c7c7,1.85,0xffffff,1.74,0xe1edff,.64,0xffffff,.86,0xf7fcff,.05]
  }

  let current,loaderToken=0,hall
  function curtain(key){
    current=key
    let token=++loaderToken
    if(hall)hall.visible=key===null
    if(key===null){
      if(!hall){hall=winterHall();scene.add(hall)}
      dirty(true)
      return
    }
    if(maps.has(key)){
      skyMaterial.map=maps.get(key);skyMaterial.needsUpdate=true;dirty()
      return
    }
    let tex=loader.load(key,()=>{
      if(token!==loaderToken){tex.dispose();return}
      skyMaterial.map=tex;skyMaterial.needsUpdate=true;dirty()
      maps.set(key,tex)
      if(maps.size>4){let old=maps.keys().next().value;maps.get(old).dispose();maps.delete(old)}
    })
    tex.wrapS=T.RepeatWrapping;tex.colorSpace=T.SRGBColorSpace
  }
  function light(name){
    const [asset,sky,bounce,h,k,energy,r,back,f,fill,cast,strength]=presets[name]
    skyMaterial.color.set({sunset:0xfff4e9,day:0xffffff,night:0xa3b5e0,work:0xe5e0e2}[name]).multiplyScalar(name==='work'?0.62:1.17)
    amb.color.set(sky);amb.groundColor.set(bounce);amb.intensity=h
    key.position.set(-31,name==='work'?66:42,23)
    key.color.set(k);key.intensity=energy
    rim.color.set(r); rim.intensity=back
    front.color.set(f);front.intensity=fill
    glow.color.set(cast);glow.opacity=name==='night'?.67:1
    beam.color.set(cast);beam.opacity=strength
    footGlow.color.set(cast)
    lens.color.set(name==='night'?0xd6edff:0xfff5d8)
    dirty(true)
  }
  function highlight(enabled,x=0,z=0) {
    spot.intensity=enabled?2520:0
    spot.position.set(x*.6,26,z*.82+6)
    spot.target.position.set(x,0,z)
    disk.visible=enabled
    disk.position.set(x,.02,z)
    dirty()
  }
  highlight(false)
  light('sunset')
  let openWorld=false
  const surface=material(0x243654)
  const ground=mesh(scene,new T.CircleGeometry(99,96),surface,0,-.01,0)
  ground.rotation.x=-PI/2;ground.visible=false
  const panorama=mesh(scene,new T.CylinderGeometry(100,100,106,128,1,true),skyMaterial,0,34,0)
  panorama.visible=false
  // The inside of the cylinder has inward normals. Repeat the backdrop around the perimeter.
  panorama.geometry.scale(-1,1,1)
  const uv=panorama.geometry.attributes.uv
  for(let i=0;i<uv.count;i++)uv.setX(i,uv.getX(i)*3+.0)
  function world(name){
    openWorld=name!=='stage'
    const palette={sea:0x156c84,cave:0x153349,room:0x965035,street:0x323543,city:0x262034,space:0x372f56,port:0x1e364a}
    surface.color.set(Object.hasOwn(palette,name)?palette[name]:0x303947)
    scene.background.set(openWorld?surface.color:0x0e0b10)
    decks.visible=floor.visible=!openWorld
    panorama.visible=ground.visible=openWorld
  }
  function adapt(camera,plan) {
    if(openWorld){
      if(hall)hall.visible=false
      for(const part of [rack,valance,seats,...drapes,backdrop,rear])part.visible=false
      return
    }
    const {y,z,x}=camera.position
    const aerial=plan || y>34 || (z<25 && y>19)
    rack.visible=!aerial && z>13 && Math.abs(x)<34
    valance.visible=rack.visible
    drapes.forEach(d=>d.visible=!aerial && Math.abs(x)<31)
    seats.visible=!aerial && z<150 && Math.abs(x)<37
    seats.children[2].visible=z<74
    rear.visible=!plan&&z>-18
    backdrop.visible=rear.visible&&current!==null
    if(hall)hall.visible=rear.visible&&current===null
  }
  function tune(options){
    const {power,gel,azimuth,spotX,spotZ,brightness}=options
    const intensity=power/100
    amb.intensity*=intensity;key.intensity*=intensity;front.intensity*=intensity;rim.intensity*=intensity
    skyMaterial.color.multiplyScalar(intensity)
    if(gel){key.color.set(gel);beam.color.set(gel);glow.color.set(gel);spot.color.set(gel);lens.color.set(gel)}
    if(azimuth!=null)key.position.set(48*Math.sin(azimuth*Math.PI/180),42,48*Math.cos(azimuth*Math.PI/180))
    if(brightness!=null){
     highlight(brightness>0,spotX,spotZ)
     spot.intensity=brightness*35
    }
    dirty(true)
  }
  return {world,light,tune,curtain,highlight,adapt,floor,ready:()=>!!skyMaterial.map}
}
