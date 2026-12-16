'use strict'
const $ = id => document.getElementById(id)
const lessons = [
 ['المكتبة على هاتفك','افتح فانوس في وضع الطيران. ستجد اسم الحكاية وعدد المشاهد ومقدمة المشهد الأول. هذه النسخة ترافق محرّر الكمبيوتر، وكل حكاية ملف مستقل.'],
 ["انقل مشروعك من الكمبيوتر", "من «حفظ ملف» اختر JSON أو من «التسليم» احفظ حزمة lantern. انقل الملف إلى الهاتف ثم اضغط «افتح مشروعًا» واختره من الملفات. الإلغاء أو تلف الحزمة يترك الحكاية الحالية مفتوحة."],
 ["احتفظ بالحكاية دون الكابل", "بعد فتح مشروع سليم تُحفظ نسخة واحدة بوسائطها داخل التطبيق. افصل الهاتف، ثم أعد فتح فانوس. لاختيار بديل افتح ملفًا آخر. «إزالة النسخة» تعيد حكاية نور وتترك ملف الكمبيوتر كما هو."],
 ["العب الحكاية", "اضغط «ابدأ الحكاية»، ثم «استمع» واختر قرارك. جرّب «آخر رنّة» لعشرة قرارات تؤدي إلى واحدة من خمس نهايات. زر «المكتبة» يغلق العرض ويعيدك إلى مشروعك."],
 ["القراءة بالطول", "ضع الهاتف بالطول. تظهر الجملة تحت صورة المسرح وتحتها القرارات كاملة. اسحب الصفحة لأعلى لقراءة النص الطويل والوصول إلى آخر قرار."],
 ["لفّ الموبايل وأنت بتلعب", "بعد أول قرار في حكاية نور، لفّ الهاتف بالعرض. على الشاشات العريضة يظهر المسرح بجانب لوحة قابلة للتمرير. راقب الرصيد وارجع للطول دون إعادة القرار."],
 ["قرارات باللمس", "المس المنطقة المضيئة في الصورة أو استخدم الزر الكبير لنفس القرار أسفل الحوار. لو تداخلت منطقتان، الأزرار المكتوبة تتيح اختيار كل واحدة على حدة. اسحب شريط التسجيل لمراجعة الحوار."],
 ["ارجع وقت ما تحب", "لو خرجت من التطبيق أثناء الاستماع أو عدّاد القرار، يتوقف العرض. اضغط «استئناف» بعد الرجوع. التسجيل يكمل من موضعه، ونطق الجهاز يبدأ حوار المشهد من أوله، والعدّاد يرجع بمدته الكاملة."],
 ["كمّل من آخر قرار", "بعد اختيار قرار، ارجع للمكتبة وافتح القصة تاني. هتلاقي المشهد والرصيد والمفاتيح والأدوات زي ما سبتهم. «البداية» تصفّر الجولة. تغيير محتوى المشروع يفتح جولة جديدة. لكل من نور وآخر رنّة ومشروعك نقطة مستقلة."],
 ["لو إصدار الملف مختلف", "الإصدارات ١ و٢ و٣ من المشروع وحزمة lantern بإصدار ١ مدعومة. لو ظهر «إصدار أحدث» حدّث القارئ أولًا. ملف الحفظ التلقائي يحتاج «حفظ ملف» من الكمبيوتر مع الوسائط. الملف المختار يظل كما هو."],
 ["ربط الأجهزة باختيارك", "افتح «التسليم» على الكمبيوتر و«ربط الأجهزة» في مكتبة الهاتف. فعّل وضع الربط عند الحاجة على جهازين موثوقين فقط. إغلاق النافذة أو مغادرة التطبيق أو مرور عشر دقائق ينهي الوضع. التفعيل وحده لا ينشئ اتصالًا ولا يرسل قصتك."],
 ["اختيار الشبكة المحلية", "اكتب عنوان IPv4 الخاص بالكمبيوتر على الجهازين. لعرض القائمة في ويندوز، شغّل py pair_studio.py، وافتح رابط المحرّر المطبوع على الكمبيوتر. فعّل الربط ثم اضغط «عرض عناوين هذا الكمبيوتر». اختَر شبكة الهاتف نفسها. إغلاق النافذة يمسح العنوان."],
 ["دعوة مدتها دقيقتان", "من المحرّر المحلي على الكمبيوتر حدّد العنوان ثم اضغط «فتح دعوة ربط على الشبكة لدقيقتين». فتح الملف مباشرة يتيح دعوة تدريب فقط. انسخ النص إلى «دعوة الكمبيوتر» في الهاتف واضغط «مراجعة الدعوة». راجع العنوان ولا تشارك النص مع أي شخص. تغيير العنوان أو إلغاء الدعوة يبطلها عند المضيف. مراجعة الصيغة وحدها لا تمنح صلاحية."],
 ["رمز الدعوة", "مع إنشاء الدعوة يظهر رمز QR على الكمبيوتر. قرّب الهاتف حتى تظهر الحواف البيضاء كاملة. الرمز يحمل العنوان ووقت الانتهاء ومعرّفًا عشوائيًا. لا يعرض اسم مشروعك أو أي محتوى. عند الإلغاء يختفي الرمز."],
 ["مسح الدعوة على الهاتف", "اضغط «مسح رمز QR بالكاميرا» ثم وافق على الكاميرا لو حابب. قرّبها من الدعوة الظاهرة على الكمبيوتر. هتتقفل الكاميرا بعد القراءة. لو رفضت الإذن أو الكاميرا مش موجودة، الصق نص الدعوة في الحقل واضغط «مراجعة الدعوة»."],
 ["غيّر صوت الحكاية", "اضغط «الصوت واللهجة» بجوار «استمع». اختَر صوت الجهاز بدل التسجيل، ثم اللغة واللهجة واسم الصوت. جرّب «اسمع عيّنة»، واضبط السرعة والطبقة والمستوى. اللهجات تعتمد على الأصوات المثبّتة، واختيار اللغة يغيّر النطق فقط. في المحرّر تقدر تطبّق الإعدادات على كل المشاهد."],
 ["تأكيد الجهازين", "على الكمبيوتر ثبّت مكتبة cryptography ببايثون وشغّل pair_studio.py وافتح رابط المحرّر المحلي. في «ربط الأجهزة» اختر عنوان الشبكة وافتح دعوة. على الهاتف امسح الرمز واضغط «طلب الاقتران». قارن الأرقام الستة على الشاشتين ووافق عليهما خلال دقيقتين. لو مختلفة اضغط إلغاء. الدعوة لجهاز واحد فقط."],
 ["صلاحية الهاتف", "قبل الدعوة اختَر مشاهدة فقط، أو أضف التحكم بالعرض أو إرسال الوسائط. راجع الصلاحية على الجهازين مع الرمز. بعد الاقتران اضغط «مراجعة صلاحياتي» من الهاتف. تغيير الصلاحية يحتاج دعوة جديدة. الصلاحية وحدها لا تنقل ملفًا ولا تعدّل القصة."],
 ["ملاحظة المخرج", "بعد موافقة الجهازين اكتب على الكمبيوتر ملاحظة قصيرة واضغط «إرسال الملاحظة». يقرأها صاحب الهاتف ويضغط «تأكيد القراءة» لتمسح وتقدر تبعت غيرها. لا يُرسل المشروع. إذا فشل التحقق من الكمبيوتر أوقف الجلسة وابدأ بدعوة جديدة."],
 ["انقطاع الشبكة", "لو الاتصال انقطع، انتظر أو اضغط «حاول الآن». زر «متابعة التعديل مع إبقاء الربط» يصغّر نافذة الربط إلى زر يوضح حالة الهاتف. اضغطه للرجوع. راجع حالة الملاحظة قبل إعادة إرسالها. «إنهاء الجلسة» يوقف المحاولات."],
 ["سحب صلاحية الهاتف", "بعد الربط راجع معرّف الهاتف المؤقت على الجهازين. اضغط «سحب صلاحية الهاتف» على الكمبيوتر ثم أكّد أو تراجع. عند التأكيد تُلغى الصلاحية فورًا عند المساعد حتى لو كان الهاتف مفصولًا. إذا كان الهاتف خارج الشبكة قد لا يصله التنبيه. للعودة أنشئ دعوة جديدة."]
]
for (const [label, text] of lessons) {
 const heading = document.createElement('b'), detail = document.createElement('p')
 heading.textContent = label
 detail.textContent = text
 $('guide').append(heading, detail)
}
let template, book, original, mobileStyle
function showBook(data, source) {
 book = data
 $('title').textContent = data.name || 'حكاية بلا عنوان'
 $('count').textContent = 'عدد المشاهد • ' + data.scenes.length.toLocaleString('ar-EG')
 $('intro').textContent = data.scenes[0].text.slice(0, 240)
 $('source').textContent = source
}
async function boot() {
 const style = await fetch('audience.css')
 if (!style.ok) throw Error()
 mobileStyle = await style.text()
 const response = await fetch('Story.html')
 if (!response.ok) throw Error()
 template = await response.text()
 const raw = template.match(/id="payload">([\s\S]*?)<\/script>/)[1]
 original = JSON.parse(raw)
 showBook(original, 'من مكتبة فانوس')
 try {
  const text = await library('read')
  if (text != null) {
   $('remove').hidden = false
   const data = await validate(JSON.parse(text))
   showBook(data, 'نسختك على الهاتف')
  }
 } catch (error) {
  $('status').textContent = explain(error) || 'تعذّر استرداد النسخة. يمكنك اختيار الملف مجددًا.'
 }
 busy(false)
}
boot().catch(() => { $('status').textContent = 'تعذّر فتح المكتبة. راجع نسخة التطبيق.' })

const problems = new Map([
 ['future-book', 'المشروع من إصدار أحدث. حدّث فانوس ثم جرّب فتحه مجددًا.'],
 ['future-bundle', 'الحزمة من إصدار أحدث. حدّث فانوس أو احفظ المشروع بصيغة JSON مدعومة.'],
 ['bad-version', 'رقم إصدار الملف غير صالح. أعد حفظه من المحرّر.'],
 ['autosave', 'هذا حفظ تلقائي مرتبط بجهاز آخر. اختر «حفظ ملف» من المحرّر وانقل النسخة الكاملة.']
])
function explain(error) {
 const message = problems.get(error?.message)
 return message && message + ' لم يتغيّر الملف أو المشروع المحفوظ.'
}
// This function runs in a sandbox with the shipped player's validation code.
// Only the fixed code below is inserted as script. Projects stay JSON.
async function verifyBook() {
 try {
  const unsupported = code => parent.postMessage({type:'checked', data:null, code}, '*')
  let data = fixed
  const bundle = data.format === 'LanternBundle'
  if (bundle) {
   if (!Number.isSafeInteger(data.version) || data.version < 1) return unsupported('bad-version')
   if (data.version > 1) return unsupported('future-bundle')
  }
  const candidate = bundle ? data.project : data
  if (Object.hasOwn(candidate, 'localMedia')) return unsupported('autosave')
  const schema = Object.hasOwn(candidate, 'schemaVersion') ? candidate.schemaVersion : 1
  if (!Number.isSafeInteger(schema) || schema < 1) return unsupported('bad-version')
  if (schema > SCHEMA_VERSION) return unsupported('future-book')
  if (data.format === 'LanternBundle') {
   const {version, project, manifest, files, checksum} = data
   if (version !== 1 || !Array.isArray(manifest) || Array.isArray(files) ||
       Object.keys(files).length !== manifest.length ||
       await digestText(JSON.stringify(project)) !== checksum) throw Error()
   const known = new Set(), used = new Set()
   for (const {path, sha256} of manifest) {
    if (known.has(path) || path !== 'media/' + sha256 || typeof files[path] !== 'string' ||
        await digestText(files[path]) !== sha256) throw Error()
    known.add(path)
   }
   const slots = mediaSlots(project)
   if (project.androidExport?.icon) slots.push([project.androidExport, 'icon'])
   for (const s of project.scenes) for (const actor of s.cast ?? []) slots.push([actor, 'obj'])
   let size = 0
   for (const [owner, key] of slots) {
    const item = owner[key]
    if (item == null || item === '') continue
    if (!known.has(item.file)) throw Error()
    size += files[item.file].length
    if (size > 32 * 1024 * 1024) throw Error()
    used.add(item.file)
    owner[key] = files[item.file]
   }
   if (known.size !== used.size) throw Error()
   data = project
  }
  decodeProject(structuredClone(data))
  parent.postMessage({type:'checked', data}, '*')
 } catch {
  parent.postMessage({type:'checked', data:null}, '*')
 }
}
function withBook(data) {
 const json = JSON.stringify(data).replaceAll('<', '\\u003c')
 return template.replace(/id="payload">[\s\S]*?<\/script>/, () => 'id="payload">' + json + '</script>')
}
function validate(data) {
 return new Promise((resolve, reject) => {
  const frame = document.createElement('iframe')
  frame.hidden = true
  frame.setAttribute('sandbox', 'allow-scripts')
  const finish = (value, code) => {
   clearTimeout(timer)
   window.removeEventListener('message', message)
   frame.remove()
   if (value) resolve(value)
   else reject(Error(code))
  }
  function message(event) {
   if (event.source === frame.contentWindow && event.data?.type === 'checked') finish(event.data.data, event.data.code)
  }
  const timer = setTimeout(() => finish(null), 30000)
  window.addEventListener('message', message)
  frame.srcdoc = withBook(data).replace(/\nif\(brokenPage\)\{[\s\S]*$/, () =>
   '\n(' + verifyBook.toString() + ')()\n</script></html>')
  document.body.append(frame)
 })
}
const picker = $('file')
$('open').onclick = () => picker.click()
picker.onchange = async () => {
 const file = picker.files[0]
 if (!file || $('open').disabled) return
 picker.value = ''
 busy(true)
 $('status').textContent = 'جارٍ فحص المشروع…'
 try {
  if (!/\.(lantern|json)$/i.test(file.name) || file.size > 24 * 1024 * 1024) throw Error()
  const text = await file.text()
  const data = await validate(JSON.parse(text))
  try {
   await library('write', text)
  } catch {
   $('status').textContent = 'تعذّر نسخ المشروع إلى الهاتف. راجع المساحة المتاحة.'
   return
  }
  showBook(data, 'نسختك على الهاتف')
  $('remove').hidden = false
  $('remove').open = false
  $('status').textContent = 'تم فتح المشروع وحفظ نسخة بوسائطها'
 } catch (error) {
  $('status').textContent = explain(error) || 'تعذّر فتح المشروع. اختر ملف JSON أو lantern سليمًا حتى ٢٤ ميجابايت.'
 } finally {
  busy(false)
 }
}

// A single IndexedDB transaction replaces the source and all its media together.
// Reading the original text again rechecks a bundle's hashes after restart.
function library(action, value) {
 return new Promise((resolve, reject) => {
  const connection = indexedDB.open('lantern-reader', 1)
  connection.onupgradeneeded = () => connection.result.createObjectStore('library')
  connection.onerror = connection.onblocked = () => reject(Error())
  connection.onsuccess = () => {
   const db = connection.result
   try {
    const tx = db.transaction('library', action === 'read' ? 'readonly' : 'readwrite')
    const store = tx.objectStore('library')
    const req = action === 'read' ? store.get('book') :
      action === 'write' ? store.put(value, 'book') : store.delete('book')
    tx.oncomplete = () => resolve(req.result)
    tx.onabort = () => reject(tx.error)
   } catch (error) {
    reject(error)
   } finally {
    db.close()
   }
  }
 })
}
$('forget').onclick = async () => {
 busy(true)
 try {
  await library('remove')
  try { localStorage.removeItem(markKey('project')) } catch {}
  $('remove').hidden = true
  $('remove').open = false
  showBook(original, 'من مكتبة فانوس')
  $('status').textContent = 'تمت إزالة النسخة من التطبيق'
 } catch {
  $('status').textContent = 'تعذّرت إزالة النسخة. أعد المحاولة.'
 } finally {
  busy(false)
 }
}

function busy(state) {
 for (const id of ['play','chime','open','forget','openPair']) $(id).disabled = state
}
const theater = $('theater')
const libraryPage = document.querySelector('main')
let stage
// Android supplies a private channel to this page, never directly to story frames.
let voiceService
window.addEventListener('message',event=>{
 if (event.data==='lantern-speech' && !event.source && event.ports.length===1) {
  voiceService?.close()
  voiceService=event.ports[0]
  voiceService.onmessage=e=>{
   const reply=JSON.parse(e.data)
   stage?.contentWindow?.postMessage({type:'reader-speech',reply},'*')
  }
  if(stage)voiceService.postMessage(JSON.stringify({op:'voices'}))
  return
 }
 if(!voiceService || !stage || event.source!==stage.contentWindow || event.data?.type!=='request-speech')return
 const request=event.data.request
 if(['voices','stop','speak'].includes(request?.op))voiceService.postMessage(JSON.stringify(request))
})
const policy = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; base-uri 'none'; form-action 'none'"
function holdReading() {
 stage?.contentWindow?.postMessage('pause-reader', '*')
}
window.addEventListener('pagehide', holdReading)
function audienceBehavior(checkpoint) {
 let activeLine=null,localVoices=[]
 const native=request=>parent.postMessage({type:'request-speech',request},'*')
 const service={
  getVoices:()=>localVoices,
  get speaking(){return !!activeLine},
  cancel(){activeLine=null;native({op:'stop'})},
  speak(line){
   const id=crypto.randomUUID()
   activeLine={id,line}
   native({op:'speak',id,text:line.text,voice:line.voice.voiceURI,rate:line.rate,pitch:line.pitch,volume:line.volume})
  }
 }
 window.addEventListener('message',event=>{
  if(event.source!==parent || event.data?.type!=='reader-speech')return
  const reply=event.data.reply
  if(Array.isArray(reply.voices)){
   localVoices=reply.voices
   if(localVoices.length||!window.speechSynthesis)window.lanternSpeech=service
   refreshNarrators()
   return
  }
  if(!activeLine||activeLine.id!==reply.id)return
  const {line}=activeLine
  if(reply.event==='start')line.onstart?.()
  else {
   activeLine=null
   if(reply.event==='end')line.onend?.()
   else line.onerror?.({error:'device'})
  }
 })
 if(!project.manualOnly)native({op:'voices'})
 const hold = document.createElement('dialog')
 hold.id = 'returnToBook'
 const note = document.createElement('p')
 note.textContent = 'العرض متوقّف'
 const resume = document.createElement('button')
 resume.textContent = 'استئناف'
 hold.append(note, resume)
 hold.addEventListener('cancel', event => event.preventDefault())
 document.body.append(hold)

 function pauseReading() {
  if (hold.open) return
  const voice = audio && !audio.paused ? audio : null
  const backing = music && !music.paused ? music : null
  const speech = speechEngine()
  const reading = speech?.speaking || speech?.pending
  const timer = !document.getElementById('pauseFlow').hidden && !autoPaused
  fxNode?.stop()
  fxNode = null
  if (!voice && !backing && !reading && !timer) return
  voice?.pause()
  backing?.pause()
  if (reading) {
   soundSession++
   speech.cancel()
  }
  if (timer) {
   autoPaused = true
   scheduleScene()
  }
  const id = renderId
  resume.onclick = () => {
   if (document.hidden) return
   hold.close()
   if (id !== renderId) return
   if (timer) {
    autoPaused = false
    scheduleScene()
   }
   if (reading) speak()
   else {
    if (voice && voice === audio) voice.play().catch(() => speak())
    if (backing && backing === music) backing.play().catch(() => {})
   }
  }
  hold.showModal()
 }
 document.addEventListener('visibilitychange', () => { if (document.hidden) pauseReading() })
 window.addEventListener('message', event => {
  if (event.source === parent && event.data === 'pause-reader') pauseReading()
 })
 if (document.hidden) pauseReading()
 const message = document.getElementById('msg')
 message.setAttribute('aria-live', 'polite')
 document.getElementById('bar').append(message)
 // Only this copy of the audience code knows about the phone's reading position.
 // Schema 1/2 may allocate fresh scene IDs on every decode.
 function sceneKey(i) {
  return fixed.schemaVersion >= 3 ? project.scenes[i].sceneId : 'legacy/' + i
 }
 function sendPoint() {
  const collected = []
  project.scenes.forEach((scene, i) => scene.choices.forEach((choice, j) => {
   if (claimed.has(choice)) collected.push([i, j])
  }))
  parent.postMessage({type:'checkpoint', point:{
   scene:sceneKey(idx), total, key:hasKey, items:[...bag], picked:[...takenLoot], collected, misses:[...puzzleMisses], station:gameStation, errors:[...puzzleHistory], trail:roundTrail
  }}, '*')
 }
 function restorePoint(point) {
  if (!point) return
  const i = project.scenes.findIndex((_, n) => sceneKey(n) === point.scene)
  if (i < 0 || !Number.isFinite(point.total) || typeof point.key !== 'boolean' ||
      !Array.isArray(point.items) || point.items.some(x => typeof x !== 'string') ||
      !Array.isArray(point.collected)) return
  const taken = new Set()
  for (const pair of point.collected) {
   if (!Array.isArray(pair) || pair.length !== 2 || !pair.every(Number.isInteger)) return
   const [scene, option] = pair
   const s = project.scenes[scene]
   if (!s?.choices[option] || !singleReward(s,option)) return
   taken.add(s.choices[option])
  }
  const picked=point.picked??[]
  const names=new Set(project.scenes.flatMap(scene=>(scene.pickups||[]).map(item=>item.name)))
  if(!Array.isArray(picked)||picked.some(name=>!names.has(name)))return
  const failures=readMisses(point.misses??[])
  const history=readMisses(point.errors??point.misses??[],true)
  if(!failures||!history||[...failures].some(([slot,n])=>(history.get(slot)||0)<n))return
  if(point.station!=null&&!validStation(point.station))return
  if(point.trail!=null&&!validTrail(point.trail))return
  roundTrail=point.trail??newTrail()
  if('station' in point)gameStation=point.station
  puzzleHistory.clear()
  for(const [slot,count] of history)puzzleHistory.set(slot,count)
  setMisses(failures)
  takenLoot.clear()
  for(const name of picked)takenLoot.add(name)
  idx = i
  total = point.total
  hasKey = point.key
  bag = new Set(point.items)
  claimed = taken
  render()
  message.textContent = 'رجعنا لآخر قرار محفوظ'
 }
 restorePoint(checkpoint)
 window.addEventListener('lantern-collected',sendPoint)
 window.addEventListener('lantern-progress',sendPoint)
 document.getElementById('bag').onclick = () => {
  message.textContent = 'معك • ' + [...bag].join('، ')
 }
 function fitZones() {
  for (const button of document.querySelectorAll('#sky .zone')) {
   button.style.setProperty('--original-x', button.style.left)
   button.style.setProperty('--original-y', button.style.top)
  }
 }
 fitZones()
 const decisions = document.getElementById('actions')
 new MutationObserver(() => {
  sendPoint()
  message.textContent = ''
  fitZones()
  window.scrollTo(0, 0)
  document.querySelector('section').scrollTop = 0
 }).observe(decisions, {childList:true})
}
let reading
const markKey = slot => 'lantern-point/' + slot
window.addEventListener('message', event => {
 if (!stage || event.source !== stage.contentWindow || event.data?.type !== 'checkpoint') return
 try {
  localStorage.setItem(markKey(reading.slot), JSON.stringify({
   revision:reading.revision, point:event.data.point
  }))
 } catch {
  $('now').textContent = 'تعذّر حفظ التقدّم'
 }
})
async function openReading(data, slot) {
 if (stage) return
 busy(true)
 try {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(JSON.stringify(data)))
  const revision = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2,'0')).join('')
  reading = {slot, revision}
  let checkpoint = null
  try {
   const previous = JSON.parse(localStorage.getItem(markKey(slot)))
   if (previous?.revision === revision) checkpoint = previous.point ?? null
   else localStorage.removeItem(markKey(slot))
  } catch {
   $('status').textContent = 'تعذّر استعادة التقدّم'
  }
  playBook(data, checkpoint)
 } finally {
  busy(false)
 }
}
function playBook(data, checkpoint) {
 const state = JSON.stringify(checkpoint).replaceAll('<', '\\u003c')
 if (stage) return
 const content = withBook(data)
  .replace('<meta charset="utf-8">', '<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="' + policy + '">')
  .replace('</style>', () => mobileStyle + '</style>')
  .replace(/<\/html>\s*$/, () => '<script>(' + audienceBehavior.toString() + ')(' + state + ')</script></html>')
 stage = document.createElement('iframe')
 stage.title = 'عرض الحكاية'
 stage.name = 'audience'
 stage.setAttribute('sandbox', 'allow-scripts')
 stage.srcdoc = content
 $('now').textContent = data.name
 libraryPage.hidden = true
 theater.hidden = false
 theater.append(stage)
 $('exit').focus()
}
const localPair = new LanternPair('reader')
$('openPair').onclick = () => localPair.open()
function leaveStage() {
 if (localPair.close()) return true
 if ($('aboutApp').open) {
  $('aboutApp').close()
  return true
 }
 if (!stage) return false
 voiceService?.postMessage(JSON.stringify({op:"stop"}))
 stage.remove()
 stage = null
 theater.hidden = true
 libraryPage.hidden = false
 $('play').focus()
 return true
}
$('exit').onclick = leaveStage
$('play').onclick = () => openReading(book, book === original ? 'light' : 'project')
$('chime').onclick = async () => {
 busy(true)
 $('status').textContent = 'جارٍ تجهيز العرض…'
 try {
  const response = await fetch('LastChime.lantern')
  const demo = await validate(await response.json())
  $('status').textContent = ''
  await openReading(demo, 'chime')
 } catch {
  $('status').textContent = 'تعذّر فتح «آخر رنّة». راجع نسخة التطبيق.'
 } finally {
  busy(false)
 }
}
