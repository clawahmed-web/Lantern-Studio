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
 '#pairPanel :focus-visible{outline:3px solid #8ef1d1;outline-offset:2px}',
 '#pairPanel [hidden]{display:none!important}',
 '@media print{#pairPanel{display:none!important}}'
].join('\n')
