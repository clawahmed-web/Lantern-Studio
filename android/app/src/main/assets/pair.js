// The phone and editor use the same local, temporary pairing panel.
// Only the fixed markup is HTML. Never insert an invitation or an address into HTML.
class LanternPair {
 constructor(role) {
  this.role = role
  this.host = role === 'host'
 }
 badge(message) {
  this.connection=message
  if(this.returnButton)this.returnButton.textContent='الربط • '+message
 }
 minimize() {
  if(!this.host||!this.panel?.open||this.returnButton)return
  const back=this.returnButton=document.createElement('button')
  back.type='button'
  back.id='pairRestore'
  back.style.cssText='position:fixed;bottom:16px;left:16px;max-width:80vw;z-index:9999;min-height:48px;padding:10px 16px;background:#13364b;color:#acf4df;border-radius:20px;border:1px solid #68c8b4'
  back.onclick=()=>this.open()
  this.badge(this.connection)
  document.body.append(back)
  this.panel.close()
  back.focus()
 }
 open() {
  if (this.panel?.open) return
  if(this.returnButton){
   this.returnButton.remove()
   this.returnButton=null
   this.panel.showModal()
   this.node('pairState').scrollIntoView({block:'nearest'})
   return
  }
  const panel = this.panel = document.createElement('dialog')
  panel.id = 'pairPanel'
  panel.setAttribute('aria-labelledby', 'pairHeading')
  panel.innerHTML = '<style>' + LanternPair.css + '</style>' +
   '<div class="pairTop"><span id="pairRole"></span><button type="button" id="pairClose" aria-label="إغلاق الربط">×</button></div>' +
   '<h2 id="pairHeading">ربط الأجهزة</h2><p id="pairIntro">شغّل وضع الربط على الجهازين وأنت على شبكة محلية موثوقة. تقدر تستخدم فانوس بالكامل من غير ربط.</p>' +
   '<button type="button" id="pairSwitch" aria-pressed="false"></button>' +
   '<p id="pairState" role="status"></p><div id="pairTools" hidden></div>'
  document.body.append(panel)
  this.node('pairRole').textContent = this.host ? 'فانوس • الكمبيوتر' : 'فانوس • الهاتف'
  this.node('pairSwitch').onclick = () => this.enable(!this.enabled)
  this.node('pairClose').onclick = () => this.close()
  panel.oncancel = e => { e.preventDefault(); this.close() }
  panel.onclose = () => { if (this.panel === panel && !this.returnButton && !panel.open) this.close() }
  this.hidden = () => { if (document.hidden) this.enable(false) }
  this.leaving = () => this.close()
  document.addEventListener('visibilitychange', this.hidden)
  window.addEventListener('pagehide', this.leaving)
  this.enable(false)
  panel.showModal()
  this.node('pairSwitch').focus()
 }
 node(id) { return this.panel.querySelector('#' + id) }
 enable(active) {
  this.session?.abort()
  this.session = null
  this.enabled = active
  if(!active)this.badge('الربط مغلق')
  const toggle = this.node('pairSwitch')
  toggle.textContent = active ? 'إيقاف وضع الربط' : 'تفعيل وضع الربط'
  toggle.setAttribute('aria-pressed', String(active))
  const tools = this.node('pairTools')
  tools.replaceChildren()
  tools.hidden = !active
  this.node('pairState').textContent = active ? 'وضع الربط مفعّل • لا يوجد اتصال بعد' : 'الربط مغلق'
  if (!active) return
  this.session = new AbortController()
  const signal = this.session.signal
  const cleanup = setTimeout(() => this.enable(false), 600000)
  signal.addEventListener('abort', () => clearTimeout(cleanup), {once:true})
  const hint = document.createElement('p')
  hint.textContent = 'يقفل وضع الربط بعد ١٠ دقائق أو عند إغلاق النافذة أو ترك التطبيق. تظل قصتك على جهازك.'
  tools.append(hint)
  this.prepare(tools, signal)
 }
 prepare(tools, signal) {
  const info = document.createElement('p')
  const update = () => {
   info.textContent = navigator.onLine ? 'تأكد أن الجهازين على نفس الشبكة المحلية.' :
    'الجهاز يبلّغ عن عدم وجود اتصال. راجع شبكة الواي فاي على الجهازين.'
  }
  update()
  for (const event of ['online','offline']) window.addEventListener(event, update, {signal})
  tools.append(info)
  this.network(tools, signal)
  this.invitationControls(tools, signal)
 }
 static privateIP(value) {
  const parts = value.split('.')
  if (parts.length !== 4 || !parts.every(x => /^(0|[1-9]\d{0,2})$/.test(x) && Number(x) <= 255)) return false
  const [a,b] = parts.map(Number)
  return a === 10 || a === 192 && b === 168 || a === 172 && b >= 16 && b <= 31
 }
 network(tools, signal) {
  const box = document.createElement('div')
  box.innerHTML = '<label for="pairIP">عنوان الكمبيوتر على الشبكة المحلية</label>' +
   '<input id="pairIP" dir="ltr" inputmode="decimal" autocomplete="off" spellcheck="false" maxlength="15" placeholder="192.168.x.x">' +
   '<p id="pairIPNote" role="status"></p>'
  tools.append(box)
  const input = this.node('pairIP')
  const note = this.node('pairIPNote')
  const validate = () => {
   const value = input.value.trim()
   const valid = LanternPair.privateIP(value)
   input.setAttribute('aria-invalid', String(!!value && !valid))
   if (this.invitation && value !== this.address) this.clearInvite('تغيّر العنوان، ابدأ بدعوة جديدة.')
   this.address = valid ? value : ''
   const make = this.node('pairMake')
   if (make) make.disabled = !valid
   note.textContent = valid ? 'عنوان محلي صالح • لم يتم الاتصال بعد' : value ?
    'اكتب عنوان IPv4 محليًا فقط، من غير رابط أو رقم منفذ.' : 'هتلاقي العنوان في خصائص الشبكة على الكمبيوتر عند IPv4.'
  }
  signal.addEventListener('abort', () => { this.address = '' }, {once:true})
  input.oninput = validate
  validate()
  if (!this.host) return
  const desktop = Boolean(document.querySelector('meta[name="local-pair"]')) &&
    location.protocol === 'http:' && location.hostname === '127.0.0.1'
  const hint = document.createElement('p')
  if (!desktop) {
   hint.textContent = 'لعرض قائمة شبكات الجهاز، شغّل pair_studio.py على الكمبيوتر وافتح عنوان المحرّر الذي يظهر لك.'
   box.append(hint)
   return
  }
  const refresh = document.createElement('button')
  refresh.textContent = 'عرض عناوين هذا الكمبيوتر'
  refresh.id = 'pairRefresh'
  const list = document.createElement('select')
  list.id = 'pairInterfaces'
  list.setAttribute('aria-label','واجهة الشبكة المحلية')
  list.hidden = true
  list.onchange = () => { input.value = list.value; validate() }
  input.addEventListener('input', () => { list.value = '' })
  refresh.onclick = async () => {
   refresh.disabled = true
   list.hidden = true
   hint.textContent = 'جارٍ قراءة عناوين الجهاز…'
   try {
    const response = await fetch('/pair/addresses', {method:'POST',signal,redirect:'error',mode:'same-origin',
     headers:{'X-Lantern-Pair':'interfaces'},cache:'no-store',credentials:'omit'})
    if (!response.ok) throw Error()
    const rows = await response.json()
    if (signal.aborted) return
    list.replaceChildren(new Option('اختر شبكة الكمبيوتر',''))
    for (const row of rows) {
     if (typeof row.ip === 'string' && LanternPair.privateIP(row.ip))
      list.add(new Option(row.name + ' • ' + row.ip, row.ip))
    }
    list.hidden = list.length < 2
    hint.textContent = list.hidden ? 'لم نجد عنوانًا محليًا. تقدر تكتبه يدويًا.' : 'اختر نفس الشبكة المتصل بها الهاتف.'
   } catch {
    if (!signal.aborted) hint.textContent = 'تعذّرت قراءة القائمة. اكتب العنوان يدويًا.'
   } finally { refresh.disabled = false }
  }
  box.append(refresh, list, hint)
 }
 // The invitation is a temporary rendezvous ID. It confers no transfer permission.
 static invite(ip) {
  if (!this.privateIP(ip)) throw Error()
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  const id = Array.from(bytes, byte => byte.toString(16).padStart(2,'0')).join('')
  return 'F1:' + ip + ':' + (Math.floor(Date.now()/1000)+120) + ':' + id
 }
 static parse(text) {
  if (typeof text !== 'string' || text.length > 150) return null
  const live = /^F2:([0-9.]{7,15}):([0-9]{10}):([a-f0-9]{32}):([a-f0-9]{64})$/.exec(text.trim())
  if (live) {
   const base = this.parse('F1:'+live.slice(1,4).join(':'))
   return base ? {...base,pin:live[4],text:live[0]} : null
  }
  const match = /^F1:([0-9.]{7,15}):([0-9]{10}):([a-f0-9]{32})$/.exec(text.trim())
  if (!match || !this.privateIP(match[1])) return null
  const expires = Number(match[2])*1000
  const remaining = expires - Date.now()
  if (remaining <= 0 || remaining > 120000) return null
  return {ip:match[1], expires, id:match[3], text:match[0]}
 }
 camera(controls, signal) {
  const area = document.createElement('div')
  area.innerHTML = '<button id="pairScan" type="button">مسح رمز QR بالكاميرا</button>' +
   '<p id="pairCameraHint" role="status">الصور تُقرأ على الهاتف فقط. يمكنك إدخال الدعوة يدويًا.</p>' +
   '<video id="pairVideo" playsinline muted hidden aria-label="معاينة الكاميرا"></video>'
  controls.prepend(area)
  const button = this.node('pairScan')
  const video = this.node('pairVideo')
  const hint = this.node('pairCameraHint')
  const paste = this.node('pairPaste')
  const stop = (message = '', manual = false) => {
   const run = this.scanning
   this.scanning = null
   if (run) {
    clearTimeout(run.timer)
    clearTimeout(run.timeout)
    run.stream?.getTracks().forEach(track => track.stop())
   }
   video.pause()
   video.srcObject = null
   video.hidden = true
   button.textContent = 'مسح رمز QR بالكاميرا'
   hint.textContent = message
   if (manual && !signal.aborted) paste.focus()
  }
  signal.addEventListener('abort', () => stop(), {once:true})
  paste.addEventListener('focus', () => { if (this.scanning) stop('أدخل الدعوة يدويًا.') })
  this.node('pairRead').addEventListener('click', () => stop(), {capture:true})
  button.onclick = async () => {
   if (this.scanning) return stop('توقّف المسح. يمكنك كتابة الدعوة.', true)
   this.clearInvite()
   const run = this.scanning = {}
   const active = () => !signal.aborted && this.scanning === run
   const fail = () => {
    if (active()) stop('الكاميرا غير متاحة. الصق نص الدعوة من الكمبيوتر.', true)
   }
   button.textContent = 'إيقاف المسح'
   hint.textContent = 'في انتظار إذن الكاميرا…'
   run.timeout = setTimeout(() => {
    if (active()) stop('انتهت مهلة المسح. جرّب مجددًا أو أدخل الدعوة يدويًا.', true)
   },45000)
   try {
    if (typeof window.jsQR !== 'function') throw Error()
    const stream = await navigator.mediaDevices.getUserMedia({
     video:{facingMode:{ideal:'environment'},width:{ideal:960}},audio:false
    })
    if (!active()) {
     stream.getTracks().forEach(track => track.stop())
     return
    }
    run.stream = stream
    for (const track of stream.getVideoTracks()) track.onended = fail
    video.srcObject = stream
    video.muted = true
    video.hidden = false
    await video.play()
    if (!active()) return
    hint.textContent = 'وجّه الكاميرا إلى الرمز كاملًا على الكمبيوتر.'
    area.scrollIntoView({block:'nearest'})
    const canvas = document.createElement('canvas')
    const context = canvas.getContext('2d',{willReadFrequently:true})
    const read = () => {
     if (!active()) return
     try {
      if (video.readyState >= 2 && video.videoWidth && video.videoHeight) {
       const scale = Math.min(1,720 / Math.max(video.videoWidth,video.videoHeight))
       canvas.width = Math.round(video.videoWidth*scale)
       canvas.height = Math.round(video.videoHeight*scale)
       context.drawImage(video,0,0,canvas.width,canvas.height)
       const frame = context.getImageData(0,0,canvas.width,canvas.height)
       const result = window.jsQR(frame.data,frame.width,frame.height,{inversionAttempts:'dontInvert'})
       if (result) {
        stop()
        if (!this.accept(result.data)) paste.focus()
        else this.node('pairNotice').scrollIntoView({block:'nearest'})
        return
       }
      }
      run.timer = setTimeout(read,160)
     } catch { fail() }
    }
    read()
   } catch { fail() }
  }
 }
 qr(card,text) {
  const qr = makePairSymbol(text)
  const modules = qr.getModuleCount(), quiet = 4, scale = 8
  const canvas = document.createElement('canvas')
  canvas.id = 'pairQR'
  canvas.setAttribute('role','img')
  canvas.setAttribute('aria-label','رمز دعوة مؤقتة، النص المتاح للنسخ أسفله')
  canvas.width = canvas.height = (modules+2*quiet)*scale
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#fff'
  ctx.fillRect(0,0,canvas.width,canvas.height)
  ctx.fillStyle = '#000'
  for (let y=0; y<modules; y++) for (let x=0; x<modules; x++) {
   if (qr.isDark(y,x)) ctx.fillRect((x+quiet)*scale,(y+quiet)*scale,scale,scale)
  }
  card.append(canvas)
 }
 currentInvite() {
  const invitation = this.invitation
  if (!this.enabled || !invitation || invitation.ip !== this.address ||
      Date.now() >= invitation.expires || performance.now() >= invitation.deadline) return null
  return invitation
 }
 clearInvite(message = '') {
  this.starting=null
  this.link?.close()
  this.link=null
  clearInterval(this.countdown)
  this.invitation = null
  this.node('pairCard')?.replaceChildren()
  const status = this.node('pairNotice')
  if (status) status.textContent = message
 }
 invitationControls(tools, signal) {
  const controls = document.createElement('div')
  controls.innerHTML = (this.host ? '<button type="button" id="pairMake">إنشاء دعوة لدقيقتين</button>' :
   '<label for="pairPaste">دعوة الكمبيوتر</label><textarea id="pairPaste" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="150" dir="ltr" rows="3" placeholder="F1:…"></textarea>' +
   '<button type="button" id="pairRead">مراجعة الدعوة</button>') +
   '<p id="pairNotice" role="status"></p><div id="pairCard"></div>'
  tools.append(controls)
  if (this.host) {
   const make = this.node('pairMake')
   make.disabled = !this.address
   const live = !!this.node('pairRefresh')
   if(live){
    LanternLink.scopePicker(make)
    make.textContent='فتح دعوة ربط على الشبكة لدقيقتين'
   }
   make.onclick = () => {
    if(live)return LanternLink.start(this)
    if (this.enabled && this.address) this.accept(LanternPair.invite(this.address))
   }
  } else {
   this.camera(controls, signal)
   const paste = this.node('pairPaste')
   paste.oninput = () => this.clearInvite()
   this.node('pairRead').onclick = () => this.accept(paste.value)
  }
  signal.addEventListener('abort', () => this.clearInvite(), {once:true})
 }
 accept(text) {
  if (!this.enabled) return false
  this.clearInvite()
  const item = LanternPair.parse(text)
  if (!item) {
   this.node('pairNotice').textContent = 'الدعوة غير صالحة أو انتهت. راجع ساعة الجهازين واطلب دعوة جديدة.'
   return false
  }
  if (!this.host) {
   const ip = this.node('pairIP')
   if (ip.value.trim() && this.address !== item.ip) {
    this.node('pairNotice').textContent = 'عنوان الدعوة مختلف. راجع عنوان الكمبيوتر أولًا.'
    return false
   }
   ip.value = item.ip
   ip.dispatchEvent(new Event('input'))
   this.node('pairPaste').value = ''
  }
  if (this.address !== item.ip) return false
  item.deadline = performance.now() + Math.min(120000,item.expires - Date.now())
  this.invitation = item
  const card = this.node('pairCard')
  const status = this.node('pairNotice')
  status.textContent = this.host ? 'شارك الدعوة مع هاتفك فقط.' : 'صيغة الدعوة سليمة. لم يتم تأكيد الطرفين بعد.'
  const time = document.createElement('div')
  time.id = 'pairTime'
  time.setAttribute('role','timer')
  card.append(time)
  if (this.host) {
   try {
    this.qr(card,item.text)
   } catch {
    status.textContent = 'تعذّر رسم الرمز. استخدم نص الدعوة.'
   }
   const code = document.createElement('textarea')
   code.dir = 'ltr'
   code.id = 'pairCode'
   code.readOnly = true
   code.rows = 3
   code.spellcheck = false
   code.setAttribute('aria-label', 'نص الدعوة')
   code.value = item.text
   code.onclick = () => code.select()
   card.append(code)
   const copy = document.createElement('button')
   copy.type = 'button'
   copy.id = 'pairCopy'
   copy.textContent = 'نسخ الدعوة'
   copy.onclick = async () => {
    if (this.currentInvite() !== item) return
    try {
     await navigator.clipboard.writeText(item.text)
     if (this.currentInvite() === item) status.textContent = 'تم النسخ. ألصق الدعوة على الهاتف قبل انتهاء الوقت.'
    } catch {
     if (this.currentInvite() !== item) return
     code.focus()
     code.select()
     status.textContent = 'النص محدّد. استخدم أمر النسخ على جهازك.'
    }
   }
   card.append(copy)
  }
  if (!this.host && item.pin) {
   const connect = document.createElement('button')
   connect.id='pairConnect'
   connect.textContent='طلب الاقتران مع '+item.ip
   connect.onclick=()=>{
    if(this.currentInvite()!==item||this.link)return
    connect.disabled=true
    const link=this.link=new LanternLink(this,LanternLink.token())
    link.poll('join',{invite:item.id})
   }
   card.append(connect)
  }
  if(!item.pin)status.textContent='دعوة تدريبية فقط. للاتصال افتح المحرّر من pair_studio.py على الكمبيوتر.'
  const cancel = document.createElement('button')
  cancel.type = 'button'
  cancel.id = 'pairCancel'
  cancel.textContent = this.host ? 'إلغاء الدعوة' : 'مسح الدعوة'
  cancel.onclick = () => this.clearInvite(this.host ? 'أُلغيت الدعوة على الكمبيوتر.' : 'مُسحت الدعوة من الهاتف.')
  card.append(cancel)
  const tick = () => {
   if (!this.currentInvite()) return this.clearInvite('انتهت مدة الدعوة. ابدأ بدعوة جديدة.')
   const left = Math.min(item.deadline-performance.now(), item.expires-Date.now())
   time.textContent = 'الوقت المتبقي • ' + Math.ceil(left/1000).toLocaleString('ar-EG') + ' ثانية'
  }
  card.scrollIntoView({block:'nearest'})
  this.countdown = setInterval(tick, 250)
  tick()
  return !!this.currentInvite()
 }
 close() {
  if (!this.panel) return false
  const panel = this.panel
  this.enable(false)
  this.returnButton?.remove()
  this.returnButton=null
  this.panel = null
  document.removeEventListener('visibilitychange', this.hidden)
  window.removeEventListener('pagehide', this.leaving)
  panel.close()
  panel.remove()
  return true
 }
}
LanternPair.css = [
 '#pairPanel{width:min(440px,94vw);margin:auto;max-height:92dvh;overflow:auto;padding:20px;box-sizing:border-box;border-radius:20px;background:#102035;color:#f3f7ff;border:1px solid #425b74;text-align:start;font:16px/1.65 system-ui;box-shadow:0 20px 60px #0008}',
 '#pairPanel::backdrop{background:#040b17c9;backdrop-filter:blur(5px)}',
 '#pairPanel .pairTop{display:flex;justify-content:space-between;align-items:center;color:#86e5d5;font-size:.9rem}',
 '#pairPanel h2{margin:2px 0 8px;color:#ffce83;font-size:1.5rem}',
 '#pairPanel p{margin:8px 0 14px;color:#ccdcee;overflow-wrap:anywhere}',
 '#pairPanel button{cursor:pointer;color:#f3f7ff;background:#203951;border:1px solid #45637c;border-radius:12px;font:600 1rem system-ui;margin:0;padding:8px;min-width:48px;min-height:48px;width:100%}',
 '#pairPanel button#pairClose{width:48px;font-size:1.35rem;padding:0}',
 '#pairPanel #pairSwitch[aria-pressed=false]{color:#1c2332;background:#ffcd80;border-color:transparent}',
 '#pairPanel #pairState{color:#98ecdc;text-align:center;font-weight:600}',
 '#pairPanel #pairTools{border-top:1px solid #45637c;font-size:.93rem;padding-top:6px}',
 '#pairPanel button:disabled{opacity:.55;cursor:default}',
 '#pairPanel #pairVideo{display:block;width:100%;max-height:38dvh;object-fit:contain;background:#060c15;border-radius:12px;margin:8px 0}',
 '#pairPanel #pairScan{background:#10423e;color:#b7f6e1;border-color:#42877e}',
 '#pairPanel #pairQR{display:block;width:min(100%,260px);height:auto;margin:12px auto;image-rendering:pixelated}',
 '#pairPanel #pairDigits{display:block;text-align:center;color:#ffda96;font:700 2rem monospace;letter-spacing:.15em;margin:12px auto 20px}',
 '#pairPanel #pairApprove{background:#13473e;color:#aff8e1}',
 '#pairPanel #pairReject{color:#ffbea9}',
 '#pairPanel #pairTime{text-align:center;color:#ffda96;font-variant-numeric:tabular-nums;margin-bottom:8px}',
 '#pairPanel #pairCard button{margin-bottom:8px}',
 '#pairPanel textarea{resize:vertical;font:15px/1.5 monospace;overflow-wrap:anywhere}',
 '#pairPanel :is(input,select,textarea){display:block;box-sizing:border-box;width:100%;border:1px solid #52718d;background:#0b1929;color:#fff;min-height:48px;margin:8px 0;padding:10px;border-radius:10px;font:1rem system-ui}',
 '#pairPanel [aria-invalid=true]{border-color:#fcab87}',
 '#pairPanel label{color:#ffda96}',
 '#pairPanel :focus-visible{outline:3px solid #8ef1d1;outline-offset:2px}',
 '#pairPanel [hidden]{display:none!important}',
 '@media print{#pairPanel{display:none!important}}'
].join('\n')
