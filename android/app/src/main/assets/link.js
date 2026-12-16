// The host talks only to its own loopback editor. The reader uses a private native port.
class LanternLink {
 static scopes = {view:'مشاهدة فقط',control:'مشاهدة وتحكّم بالعرض',media:'مشاهدة وإرسال وسائط'}
 static scopePicker(make) {
  const field=document.createElement('label')
  field.textContent='صلاحية الهاتف لهذه الدعوة'
  const list=document.createElement('select')
  list.id='pairScope'
  for(const [key,name] of Object.entries(this.scopes))list.add(new Option(name,key))
  field.append(list)
  make.before(field)
 }
 static pending = new Map()
 static next = 0
 static token() {
  return Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('')
 }
 static async desktop(request) {
  const abort=new AbortController()
  const timeout=setTimeout(()=>abort.abort(),7000)
  try{
   const response=await fetch('/pair/session',{method:'POST',signal:abort.signal,mode:'same-origin',credentials:'omit',
   redirect:'error',keepalive:request.action==='close',cache:'no-store',
   headers:{'Content-Type':'application/json','X-Lantern-Pair':'session'},body:JSON.stringify(request)})
  if(!response.ok)throw Error()
  return await response.json()
  }finally{clearTimeout(timeout)}
 }
 static mobile(ip,pin,request) {
  if(!this.port)return Promise.resolve({error:'unsupported'})
  return new Promise((resolve,reject)=>{
   const id=++this.next
   const timer=setTimeout(()=>{this.pending.delete(id);reject(Error())},9000)
   this.pending.set(id,result=>{clearTimeout(timer);resolve(result)})
   this.port.postMessage(JSON.stringify({id,ip,pin,request}))
  })
 }
 static async start(ui) {
  const session=ui.session
  const ip=ui.address
  if(!session||!ip||ui.starting)return
  ui.clearInvite()
  const token=this.token()
  ui.starting=token
  ui.node('pairNotice').textContent='جارٍ تجهيز دعوة على العنوان المختار…'
  try {
   const picker=ui.node('pairScope')
   picker.disabled=true
   const result=await this.desktop({action:'start',token,ip,scope:picker.value})
   if(session.signal.aborted||ui.address!==ip||ui.starting!==token){
    if(result.invitation)this.desktop({action:'close',token}).catch(()=>{})
    return
   }
   if(result.error==='dependency'){
    ui.node('pairNotice').textContent='ثبّت مكتبة cryptography مع بايثون على الكمبيوتر ثم أعد المحاولة.'
    return
   }
   if(!result.invitation||!ui.accept(result.invitation))throw Error()
   const link=ui.link=new LanternLink(ui,token)
   link.poll()
  } catch {
   if(!session.signal.aborted)ui.node('pairNotice').textContent='تعذّر فتح الدعوة. راجع عنوان الكمبيوتر وتأكد أن مفيش جلسة أخرى مفتوحة.'
  } finally {
   if(ui.starting===token)ui.starting=null
   if(!session.signal.aborted&&!ui.link)ui.node('pairScope').disabled=false
  }
 }
 constructor(ui,token) {
  this.ui=ui
  this.token=token
  this.invite=ui.currentInvite()
  this.version=0
  this.attempt=0
  this.state='waiting'
  for(const id of ['pairMake','pairRead','pairScan','pairPaste','pairIP','pairInterfaces','pairRefresh','pairScope']){
   const node=ui.node(id)
   if(node)node.disabled=true
  }
 }
 request(action,extra={}) {
  const request={action,token:this.token,...extra}
  return this.ui.host?LanternLink.desktop(request):LanternLink.mobile(this.invite.ip,this.invite.pin,request)
 }
 close() {
  if(this.closed)return
  this.closed=true
  clearTimeout(this.timer)
  if(!this.invalidIdentity&&!this.revoked)this.request('close').catch(()=>{})
  const ui=this.ui
  if(ui.panel){
   for(const id of ['pairMake','pairRead','pairScan','pairPaste','pairIP','pairInterfaces','pairRefresh','pairScope']){
    const node=ui.node(id)
    if(node)node.disabled=false
   }
   ui.node('pairRetry')?.remove()
   ui.node('pairState').textContent='وضع الربط مفعّل • لا يوجد اتصال بعد'
   ui.badge('انتهت الجلسة')
  }
 }
 waitForNetwork(join) {
  const ui=this.ui
  const seconds=Math.min(30,2**this.attempt++)
  ui.node('pairState').textContent='الاتصال متوقف مؤقتًا'
  ui.badge('بانتظار الاتصال')
  ui.node('pairNotice').textContent='هنحاول تاني بعد '+seconds.toLocaleString('ar-EG')+' ث. تقدر تلغي في أي وقت.'
  for(const id of ['pairApprove','pairCheck','pairCueAction','pairCue']){
   const node=ui.node(id)
   if(node)node.disabled=true
  }
  const retry=()=>join?this.poll('join',{invite:this.invite.id}):this.poll()
  ui.node('pairRetry')?.remove()
  const button=this.button(ui.node('pairTools'),'pairRetry','حاول الآن',retry)
  ui.node('pairCard').before(button)
  this.timer=setTimeout(retry,1000*seconds)
 }
 async poll(action='status',payload={}) {
  if(this.closed)return
  clearTimeout(this.timer)
  this.ui.node('pairRetry')?.remove()
  const turn=++this.version
  let result
  try {result=await this.request(action,payload)}
  catch {result={error:'network'}}
  if(this.closed||turn!==this.version)return
  const ui=this.ui
  if(result.state==='revoked'||result.error==='revoked'){
   this.revoked=true
   ui.clearInvite(ui.host?'تم سحب صلاحية الهاتف. يلزم إنشاء دعوة جديدة.':'سحب الكمبيوتر صلاحية الهاتف. اطلب دعوة جديدة.')
   return
  }
  if(result.error==='network'){
   if(action==='revoke')this.uncertain=true
   return this.waitForNetwork(action==='join')
  }
  const recovering=this.attempt>0
  this.attempt=0
  if(result.error||result.state==='closed'){
   this.invalidIdentity=result.error==='identity'
   const message={unsupported:'افتح الدعوة في تطبيق فانوس المحدّث على أندرويد.',
    identity:'تعذّر التحقق من هوية الكمبيوتر. أُوقف الاتصال.',
    network:'تعذّر الوصول للكمبيوتر. راجع الشبكة وافتح دعوة جديدة.'}
   ui.clearInvite(message[result.error]||'انتهت الجلسة أو رُفض الطلب. أنشئ دعوة جديدة.')
   return
  }
  if(recovering&&result.state==='waiting'){
   ui.node('pairState').textContent='عاد الاتصال • بانتظار الهاتف'
   ui.node('pairNotice').textContent='شارك الدعوة مع هاتفك فقط.'
  }
  if(result.state==='compare')this.compare(result)
  if(result.state==='paired'){
   if(this.state!=='paired')this.ready(result)
   if(recovering||this.away!==Boolean(result.away)){
    this.away=Boolean(result.away)
    ui.badge(this.away?'بانتظار الهاتف':'الجهازان متصلان')
    ui.node('pairState').textContent=this.away?'بانتظار عودة الهاتف':'تم تأكيد الجهازين'
    ui.node('pairNotice').textContent=this.away?
     'ممكن تكمّل التعديل. ستظهر الملاحظة على الهاتف عند رجوعه.':'اتصال مشفّر • الملاحظات مؤقتة ولا تُحفظ في المشروع.'
    if(recovering){
     if(!ui.host)ui.node('pairCheck').disabled=false
     this.unread=null
    }
   }
   if(this.uncertain){
    this.uncertain=false
    ui.node('pairRevokeYes').disabled=false
    ui.node('pairNotice').textContent='الجلسة ما زالت نشطة. أعِد تأكيد سحب الصلاحية.'
   }
   this.updateCue(result)
  }
  this.timer=setTimeout(()=>this.poll(),1200)
 }
 compare(result) {
  const ui=this.ui
  if(this.state!=='compare'){
   this.state='compare'
   const card=ui.node('pairCard')
   const countdown=ui.node('pairTime')
   card.replaceChildren(countdown)
   const digits=document.createElement('b')
   digits.id='pairDigits'
   digits.dir='ltr'
   digits.textContent=result.code
   this.describe(card,result.scope)
   card.append(digits)
   this.button(card,'pairApprove','الرمز متطابق',()=>{
    ui.node('pairApprove').disabled=true
    this.poll('confirm',{code:result.code,scope:result.scope})
   })
   this.button(card,'pairReject','مختلف • إلغاء',()=>ui.clearInvite('تم رفض الاقتران.'))
   card.scrollIntoView({block:'nearest'})
  }
  ui.node('pairState').textContent='بانتظار تأكيد الطرفين'
  ui.node('pairNotice').textContent=result.approved?'تم تأكيدك. انتظر موافقة الجهاز الآخر.':'قارن الأرقام الستة على الجهازين. لو مختلفة، اضغط إلغاء.'
  ui.node('pairApprove').disabled=result.approved
 }
 button(card,id,label,handler) {
  const b=document.createElement('button')
  b.type='button';b.id=id;b.textContent=label;b.onclick=handler;card.append(b)
  return b
 }
 describe(card,scope) {
  const label=document.createElement('p')
  label.id='pairGrant'
  label.textContent='الهاتف • '+LanternLink.scopes[scope]+' • من غير تعديل المشروع'
  card.append(label)
 }
 audit(card) {
  const ui=this.ui
  const summary=document.createElement('p')
  summary.id='pairLimits'
  summary.setAttribute('role','status')
  const button=this.button(card,'pairCheck','مراجعة صلاحياتي', async()=>{
   button.disabled=true
   const checked=[]
   try{
    for(const [op,label] of [['view','المشاهدة'],['control','التحكّم'],['media','إرسال الوسائط']]){
     if(this.closed)return
     const answer=await this.request('check',{operation:op})
     if(answer.error==='identity'){
      this.invalidIdentity=true
      ui.clearInvite('تعذّر التحقق من هوية الكمبيوتر.')
      return
     }
     if(typeof answer.allowed!=='boolean')throw Error()
     checked.push(label+(answer.allowed?' ✓':' ✕'))
    }
    summary.textContent=checked.join(' • ')
   }catch{summary.textContent='تعذّر التحقق من الصلاحيات.'}
   finally{button.disabled=this.attempt>0}
  })
  card.append(summary)
 }
 cuePanel(card) {
  const ui=this.ui
  const label=document.createElement('label')
  label.textContent='ملاحظة المخرج'
  const cue=document.createElement(ui.host?'textarea':'p')
  cue.id='pairCue'
  cue.dir='auto'
  cue.style.whiteSpace='pre-wrap'
  if(ui.host){
   cue.rows=2
   cue.maxLength=240
   cue.autocomplete='off'
   cue.spellcheck=false
   cue.placeholder='رسالة قصيرة للهاتف فقط'
   label.htmlFor=cue.id
  }
  const status=document.createElement('p')
  status.id='pairReceipt'
  status.setAttribute('role','status')
  card.append(label,cue,status)
  const send=this.button(card,'pairCueAction',ui.host?'إرسال الملاحظة':'تأكيد القراءة',()=>{
   if(send.disabled||this.closed)return
   send.disabled=true
   if(ui.host){
    cue.disabled=true
    status.textContent='جارٍ الإرسال…'
    this.poll('cue',{sequence:this.sequence+1,text:cue.value.trim()})
   }else this.poll('read',{sequence:this.sequence})
  })
  cue.oninput=()=>{send.disabled=cue.disabled||!cue.value.trim()}
 }
 updateCue({sequence,unread,cue}) {
  if(this.sequence===sequence&&this.unread===unread)return
  this.sequence=sequence
  this.unread=unread
  const ui=this.ui
  const box=ui.node('pairCue')
  const button=ui.node('pairCueAction')
  if(ui.host){
   if(sequence&&unread)box.value=''
   box.disabled=unread
   button.disabled=unread||!box.value.trim()
  }else{
   box.textContent=unread?cue:''
   button.hidden=!unread
   button.disabled=!unread
  }
  ui.node('pairReceipt').textContent=!sequence?
    (ui.host?'حتى ٢٤٠ حرفًا. لن تُرسل القصة.':'في انتظار ملاحظة من الكمبيوتر.') :
    unread?(ui.host?'بانتظار تأكيد القراءة من الهاتف.':'اقرأ الملاحظة، ثم أكّد لمسحها.'):'تم تأكيد القراءة.'
 }
 devicePanel(card,device) {
  const label=document.createElement('p')
  label.id='pairDevice'
  label.textContent='معرّف الهاتف المؤقت • '+device
  card.append(label)
  if(!this.ui.host)return
  const verify=document.createElement('div')
  verify.hidden=true
  const revoke=this.button(card,'pairRevoke','سحب صلاحية الهاتف',()=>{
   revoke.hidden=true
   verify.hidden=false
   cancel.focus()
  })
  const message=document.createElement('p')
  message.textContent='هل تريد قطع اتصال الهاتف '+device+' ومسح الملاحظة المعلّقة؟'
  verify.append(message)
  const yes=this.button(verify,'pairRevokeYes','تأكيد سحب الصلاحية',()=>{
   yes.disabled=true
   const ui=this.ui
   ui.node('pairCueAction').disabled=true
   ui.node('pairCue').disabled=true
   ui.node('pairNotice').textContent='جارٍ سحب الصلاحية…'
   this.poll('revoke',{device})
  })
  const cancel=this.button(verify,'pairRevokeCancel','تراجع',()=>{
   if(yes.disabled)return
   verify.hidden=true
   revoke.hidden=false
   revoke.focus()
  })
  card.append(verify)
 }
 ready(result) {
  const ui=this.ui
  this.state='paired'
  clearInterval(ui.countdown)
  ui.node('pairState').textContent='تم تأكيد الجهازين'
  ui.node('pairNotice').textContent='اتصال مشفّر • الملاحظات مؤقتة ولا تُحفظ في المشروع.'
  const card=ui.node('pairCard')
  card.replaceChildren()
  this.describe(card,result.scope)
  this.devicePanel(card,result.device)
  this.cuePanel(card)
  if(ui.host)this.button(card,'pairHide','متابعة التعديل مع إبقاء الربط',()=>ui.minimize())
  else this.audit(card)
  this.button(card,'pairEnd','إنهاء الجلسة',()=>ui.clearInvite('انتهت الجلسة.'))
 }
}

window.addEventListener('message',event=>{
 if(event.source||event.data!=='lantern-link'||event.ports.length!==1)return
 LanternLink.port?.close()
 LanternLink.port=event.ports[0]
 LanternLink.port.onmessage=event=>{
  const {id,result}=JSON.parse(event.data)
  const callback=LanternLink.pending.get(id)
  if(callback){LanternLink.pending.delete(id);callback(result)}
 }
})
