'use strict'
const $ = id => document.getElementById(id)
const lessons = [
 ['المكتبة على هاتفك','افتح فانوس في وضع الطيران. ستجد اسم الحكاية وعدد المشاهد ومقدمة المشهد الأول. هذه النسخة ترافق محرّر الكمبيوتر، وكل حكاية ملف مستقل.'],
 ["انقل مشروعك من الكمبيوتر", "من «حفظ ملف» اختر JSON أو من «التسليم» احفظ حزمة lantern. انقل الملف إلى الهاتف ثم اضغط «افتح مشروعًا» واختره من الملفات. الإلغاء أو تلف الحزمة يترك الحكاية الحالية مفتوحة."]
]
for (const [label, text] of lessons) {
 const heading = document.createElement('b'), detail = document.createElement('p')
 heading.textContent = label
 detail.textContent = text
 $('guide').append(heading, detail)
}
let template, book
function showBook(data, source) {
 book = data
 $('title').textContent = data.name || 'حكاية بلا عنوان'
 $('count').textContent = 'عدد المشاهد • ' + data.scenes.length.toLocaleString('ar-EG')
 $('intro').textContent = data.scenes[0].text.slice(0, 240)
 $('source').textContent = source
}
async function boot() {
 const response = await fetch('Story.html')
 if (!response.ok) throw Error()
 template = await response.text()
 const raw = template.match(/id="payload">([\s\S]*?)<\/script>/)[1]
 showBook(JSON.parse(raw), 'من مكتبة فانوس')
 $('open').disabled = false
}
boot().catch(() => { $('status').textContent = 'تعذّر فتح المكتبة. راجع نسخة التطبيق.' })

// This function runs in a sandbox with the shipped player's validation code.
// Only the fixed code below is inserted as script. Projects stay JSON.
async function verifyBook() {
 try {
  let data = fixed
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
  const finish = value => {
   clearTimeout(timer)
   window.removeEventListener('message', message)
   frame.remove()
   if (value) resolve(value)
   else reject(Error())
  }
  function message(event) {
   if (event.source === frame.contentWindow && event.data?.type === 'checked') finish(event.data.data)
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
 $('open').disabled = true
 $('status').textContent = 'جارٍ فحص المشروع…'
 try {
  if (!/\.(lantern|json)$/i.test(file.name) || file.size > 24 * 1024 * 1024) throw Error()
  const data = await validate(JSON.parse(await file.text()))
  showBook(data, 'من الهاتف')
  $('status').textContent = 'تم فتح المشروع'
 } catch {
  $('status').textContent = 'تعذّر فتح المشروع. اختر ملف JSON أو lantern سليمًا حتى ٢٤ ميجابايت.'
 } finally {
  $('open').disabled = false
 }
}
