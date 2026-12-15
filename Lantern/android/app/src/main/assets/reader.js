'use strict'
const $ = id => document.getElementById(id)
const lessons = [
 ['المكتبة على هاتفك','افتح فانوس في وضع الطيران. ستجد اسم الحكاية وعدد المشاهد ومقدمة المشهد الأول. هذه النسخة ترافق محرّر الكمبيوتر، وكل حكاية ملف مستقل.']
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
}
boot().catch(() => { $('status').textContent = 'تعذّر فتح المكتبة. راجع نسخة التطبيق.' })
