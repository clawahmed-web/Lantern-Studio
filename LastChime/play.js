// Editorial layer for this standalone performance. All choices go through Lantern.
const troupe=/*CAST*/null,posterChime=/*COVER*/null
const digits=new Intl.NumberFormat('ar-EG')
const numberChime=n=>digits.format(n)
let begun=false,chimeMuted=false,lastSpeaker,pausedForBook=false
const trophies=new Set()
const pictures=new Map()
function speakerAt(s,time){return (s.lines||[]).filter(l=>(l.at??0)<=time).at(-1)}
function chimeMotion(){
 const s=current()
 if(!s||!s.lipEnvelope||!audio||audio.paused||audio!==linkedAudio)return {}
 const t=audio.currentTime,who=speakerAt(s,t)?.role
 return {who,jaw:Number(s.lipEnvelope[Math.floor(t*25)]||0)/9,walk:t<3||t>5&&t<9,name:s.sceneId}
}
window.chimeMotion=chimeMotion
function rememberEnding(s){
 if(s.choices.length)return
 trophies.add(s.sceneId)
 try{localStorage.setItem('chime.ends',JSON.stringify([...trophies]))}catch{}
}
function labelSpeaker(s,t){
 const l=speakerAt(s,t),role=l?.role
 if(!l||lastSpeaker===l)return
 lastSpeaker=l
 const btn=$('castFace')
 btn.firstElementChild.src=pictures.get(role)||posterChime
 btn.lastElementChild.textContent=l.speaker
 btn.style.color=troupe[role]?.[2]||'#fed191'
}
function listenChime(){
 const s=current()
 if(!useRecording(s)){
  runTrack(s)
  $('hold').textContent='إعادة'
  $('hold').setAttribute('aria-label','إعادة الحوار')
  if(!chimeMuted)speak()
  return
 }
 lastSpeaker=null
 speak()
 const track=audio
 const sync=()=>{
  if(track!==audio||s!==current())return
  labelSpeaker(s,track.currentTime)
  $('dialogueRail').style.setProperty('--progress',Math.min(100,100*track.currentTime/s.soundSeconds)+'%')
  $('hold').textContent=track.paused?'كمّل':'وقّف'
  $('hold').setAttribute('aria-label',track.paused?'استكمال الحوار':'إيقاف مؤقت')
 }
 for(const evt of ['timeupdate','pause','playing','ended'])track.addEventListener(evt,sync)
 track.addEventListener('ended',()=>{
  if(audio!==track||s!==current())return
  $('hold').textContent='شغّل'
  $('hold').setAttribute('aria-label','تشغيل الحوار')
  $('dialog').textContent=dialogueText(s)
  $('statusSound').textContent=s.choices.length?'دورك تختار':'النهاية'
 })
 track.addEventListener('error',()=>{$('statusSound').textContent='شغّل الحوار من زر الإعادة';$('dialog').textContent=dialogueText(s);runTrack(s)})
 sync()
}
function chimeDraw(){
 if(!fixed||!project.chimeEdition)return
 const s=current()
 document.body.classList.add('chime')
 document.body.classList.toggle('intro',!begun)
 document.body.classList.remove('controls')
 const flat=$('director').hidden
 $('adjust').hidden=$('resetCam').hidden=flat
 for(const scene of project.scenes)for(const p of scene.cast||[])if(p.chimeRole&&!pictures.has(p.chimeRole))pictures.set(p.chimeRole,p.src)
 if(!begun){
  $('poster').src=posterChime
  $('wing').src=pictures.get('t')||posterChime
  try{for(const id of JSON.parse(localStorage.getItem('chime.ends')||'[]'))if(project.scenes.some(s=>!s.choices.length&&s.sceneId===id))trophies.add(id)}catch{}
  return
 }
 rememberEnding(s)
 $('where').textContent=s.location||s.name
 $('chapters').replaceChildren()
 for(let i=1;i<=6;i++){
  const dot=el('i',$('chapters'))
  dot.className=i===s.act?'here':i<s.act?'past':''
 }
 $('score').textContent='♫  '+(total===1?'نغمة واحدة':total===2?'نغمتين':numberChime(total)+' نغمات')
 $('decision').textContent=s.choices.length?'القرار '+numberChime(s.decision)+' من ١٠':'✦ '+(s.ending||s.name)
 $('statusSound').textContent=s.choices.length?(flat?'عرض مبسّط':s.decision===1?'اسحب الخلفية علشان تلفّ':''):'اكتشفت '+numberChime(trophies.size)+' من ٥'
 $('actions').classList.toggle('last',!s.choices.length)
 if(!s.choices.length){
  $('actions').firstChild.textContent='↻ العب تاني'
  el('button',$('actions'),'نهاياتي  ·  '+numberChime(trophies.size)+' / ٥').onclick=()=>book('ends')
 }
 listenChime()
}
function book(type){
 const box=$('booklet')
 if(!box.open){
  pausedForBook=!!audio&&!audio.paused
  if(pausedForBook)audio.pause()
  box.showModal()
 }
 const target=$('bookContent')
 target.replaceChildren();box.scrollTop=0
 $('bookTitle').textContent={cards:'بطاقات الشخصيات',ends:'النهايات المكتشفة',menu:'آخر رنّة'}[type]
 const act=(text,fn)=>el('button',target,text).onclick=fn
 if(type==='cards'){
  const grid=el('div',target);grid.className='profiles'
  for(const [role,[name,bio,color]] of Object.entries(troupe)){
   const tile=el('div',grid)
   tile.style.setProperty('--tone',color)
   const img=el('img',tile);img.alt=name;img.src=pictures.get(role)||posterChime
   const text=el('div',tile)
   el('b',text,name);el('p',text,bio)
  }
  if(begun)act('نهاياتي',()=>book('ends'))
 }else if(type==='ends'){
  const all=project.scenes.filter(s=>!s.choices.length)
  for(const [i,s] of all.entries()){
   const entry=el('p',target,numberChime(i+1)+'  ·  '+(trophies.has(s.sceneId)?'✦  '+s.ending:'لسّه ما اكتشفتهاش'))
   entry.className=trophies.has(s.sceneId)?'earned':'unseen'
  }
  if(trophies.size<5)el('p',target,'جرّب تغيّر مكان الساعة. ولو اخترت الجرس، جرّب مرّة بأقل من خمس نغمات ومرّة بخمس أو أكتر.')
 }else{
  el('p',target,'اختار من الزرّين بعد كل حوار. لما تشارك حد في رحلتك بتجمع نغمة. عدد النغمات ممكن يغيّر اللي هيحصل بعد آخر قرار.')
  el('p',target,'اسحب الخلفية علشان تلفّ، وقرّب بإصبعين. اسحب الشخصية لتغيير مكانها أو افتح «تحكّم» لتعديل تفاصيل المسرح. الحركة المسجّلة لها الأولوية أثناء الحوار.')
  act('الصوت واللهجة',()=>{
   pausedForBook=false
   box.close()
   openNarrator(listenChime)
  })
  act('كمّل الحكاية',()=>box.close())
  act('بطاقات الشخصيات',()=>book('cards'))
  act('نهاياتي',()=>book('ends'))
  act('من البداية',()=>{pausedForBook=false;box.close();start()})
  el('small',target,'مسرح فانوس  ·  الحوار بصوت عربي صناعي. رسوم وحركات القصة بتشتغل على جهازك.')
 }
}
if(fixed){
 $('begin').onclick=()=>{if(!begun){begun=true;chimeDraw()}}
 $('booklet').onclose=()=>{if(pausedForBook&&audio)audio.play().catch(()=>{});pausedForBook=false}
 $('closeBook').onclick=()=>$('booklet').close()
 $('meet').onclick=$('roster').onclick=$('castFace').onclick=()=>book('cards')
 $('storyMenu').onclick=()=>book('menu')
 $('hold').onclick=()=>{if(!linkedAudio||audio?.ended)listenChime();else $('timelinePause').click()}
 $('rewind').onclick=listenChime
 $('adjust').onclick=()=>document.body.classList.toggle('controls')
 $('fullShow').onclick=toggleScreen
 $('soundOn').onclick=()=>{
  chimeMuted=!chimeMuted
  if(audio)audio.muted=chimeMuted
  if(!useRecording(current())){
   if(chimeMuted)stop()
   else listenChime()
  }
  $('soundOn').setAttribute('aria-pressed',String(!chimeMuted))
  $('soundOn').textContent=chimeMuted?'مكتوم':'الصوت'
 }
 $('resetCam').onclick=()=>{stage3?.recall(current().camera);stage3?.choose('')}
}
