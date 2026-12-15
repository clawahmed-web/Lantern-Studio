// The phone and editor use the same local, temporary pairing panel.
// Only the fixed markup is HTML. Never insert an invitation or an address into HTML.
class LanternPair {
 constructor(role) {
  this.role = role
  this.host = role === 'host'
 }
 open() {
  if (this.panel?.open) return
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
  panel.onclose = () => { if (this.panel === panel) this.close() }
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
   this.address = valid ? value : ''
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
 close() {
  if (!this.panel) return false
  const panel = this.panel
  this.enable(false)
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
 '#pairPanel :is(input,select){display:block;box-sizing:border-box;width:100%;border:1px solid #52718d;background:#0b1929;color:#fff;min-height:48px;margin:8px 0;padding:10px;border-radius:10px;font:1rem system-ui}',
 '#pairPanel [aria-invalid=true]{border-color:#fcab87}',
 '#pairPanel label{color:#ffda96}',
 '#pairPanel :focus-visible{outline:3px solid #8ef1d1;outline-offset:2px}',
 '#pairPanel [hidden]{display:none!important}',
 '@media print{#pairPanel{display:none!important}}'
].join('\n')
