"""Build the offline A4 companion from Studio.html. Requires Playwright and Chromium."""
from pathlib import Path
from shutil import which
from html import escape
from playwright.sync_api import sync_playwright

def num(n):
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))

def txt(s):
    return escape(s, quote=True)

def sky():
    return '''<svg viewBox="0 0 720 248" width="100%" style="display:block" aria-hidden="true">
    <defs><linearGradient id="night" x2="0" y2="1"><stop stop-color="#122440"/><stop offset="1" stop-color="#37527a"/></linearGradient>
    <radialGradient id="lamp"><stop stop-color="#fff3d8"/><stop stop-color="#ffd583" offset=".3"/><stop stop-color="#eda350" stop-opacity="0" offset="1"/></radialGradient></defs>
    <rect width="720" height="248" fill="url(#night)"/>
    <circle cx="376" cy="85" r="51" fill="#ffd98c"/><circle cx="376" cy="85" r="74" fill="none" stroke="#ffda8a" opacity=".25"/>
    <path d="M0 183L140 103 212 162 285 113 340 157 425 107 464 136 567 72 720 165V248H0Z" fill="#2a5168"/>
    <path d="M0 203L128 136 199 167 271 145 364 182 511 119 625 180 720 134V248H0Z" fill="#1c3c56"/>
    <path d="M0 202Q210 172 364 189T720 182V248H0Z" fill="#5fbab7"/>
    <path d="M260 198h167m-123 10h93m-81 10h71m-56 10h48" stroke="#ffe7ac" stroke-width="3" stroke-linecap="round"/>
    <path d="M376 89L112 0H0V85L376 100Z" fill="#fff1af" opacity=".2"/>
    <path d="M319 185L352 164 360 102H391L400 166 443 188Z M347 99H403V107H347Z M351 78L376 55 400 78Z" fill="#0e2137"/>
    <rect x="360" y="78" width="32" height="21" fill="#0e2137"/>
    <rect x="365" y="81" width="22" height="15" fill="#fff5d9"/><circle cx="376" cy="89" r="26" fill="url(#lamp)"/>
    <path d="M375 118v11m0 12v11" stroke="#ffd889" stroke-width="6"/>
    <path d="M185 196h65l-12 10h-44Z M216 165v29h-26Z" fill="#101e36"/>
    <path d="M0 0H202Q127 44 83 167L125 248H0ZM720 0H518Q593 44 637 167L595 248H720Z" fill="#863753"/>
    <path d="M50 0Q46 103 78 165L58 248H0V0Z M670 0Q674 103 642 165L662 248H720V0Z" fill="#592641"/>
    <path d="M105 0Q64 82 78 165L93 248H62L71 163Q45 60 78 0Z M615 0Q656 82 642 165L627 248H658L649 163Q675 60 642 0Z" fill="#ab4762"/>
    <path d="M0 150L84 165 M720 150L636 165" stroke="#ffd889" stroke-width="7"/>
    <g fill="#ffe7ad">''' + ''.join(f'<circle cx="{155+(i*97)%405}" cy="{13+(i*47)%79}" r="{1+i%3*.44}"/>' for i in range(24)) + '</g></svg>'

css="""
@page { size:A4; margin:0 }
* { box-sizing:border-box }
body { margin:0; font:15px/1.65 'Noto Sans Arabic','DejaVu Sans',sans-serif; color:#122440; print-color-adjust:exact; -webkit-print-color-adjust:exact }
section { width:210mm; height:296.8mm; padding:12mm 15mm 10mm; display:flex; flex-direction:column; break-after:page; background:#fffdf7; --accent:#106762 }
section:last-child{break-after:auto}
header,footer,.between { display:flex; align-items:center; justify-content:space-between }
header,footer{font-size:13px;color:#36526b}
header { padding-bottom:2mm; border-bottom:1px solid #cdd9d7 }
footer { padding-top:2mm; border-top:1px solid #cdd9d7; margin-top:auto }
header b,.mark{color:#126c6c;font-family:'Noto Kufi Arabic','DejaVu Sans';font-weight:700}
h1,h2,h3,p { margin:0 }
h1,h2,h3{font-family:'Noto Kufi Arabic','DejaVu Sans';line-height:1.68}
h1 {font-size:47px; margin-top:1mm}
h2 {font-size:26px;color:var(--accent)}
.cover {padding-top:14mm}
.cover .art {border-radius:5mm; overflow:hidden; margin:7mm 0 8mm}
.cover .start {padding-bottom:3mm; margin:0 0 2mm; border-bottom:1px solid #d2dcdc}
.start strong{display:block;font-size:18px;color:#106762}
.start p {font-size:16px;line-height:1.8}
.directory{margin:10mm 0}
a{color:inherit;text-decoration:none}
.index {display:grid; grid-template-columns:13mm 1fr auto;align-items:center;column-gap:4mm; border-top:1px solid #cad6d5; min-height:27mm}
.index h3{font-size:18px}
.ordinal{display:grid;place-items:center;width:12mm;height:12mm; background:var(--accent); color:white; border-radius:4mm; font-size:18px; font-weight:bold}
.index b{color:var(--accent)}
hgroup{margin:5mm 0 5mm}
.tiles {display:grid; gap:4mm; height:220mm}
.tiles.n2{grid-template-rows:repeat(2,minmax(0,1fr))}
.tiles.n3{grid-template-rows:repeat(3,minmax(0,1fr))}
article {border:1px solid #d4dfdb; border-right:4px solid var(--accent);background:white;padding:3.2mm 5mm;border-radius:3mm;display:flex;flex-direction:column;justify-content:center; min-height:0}
article .copy{flex:none;font-size:var(--type,15px);line-height:1.60}
article h3{font-size:1.18em;line-height:1.58}
article h3 b{color:var(--accent);margin-left:2mm}
.goal{color:#1a625d;margin-top:.16em}
.step{display:flex;align-items:baseline;gap:.6em; margin-block:.1em}
.step i {font-style:normal;font-weight:bold;flex:none;color:var(--accent);width:1.2em; text-align:center}
.steps {margin:.4em 0}
.tip {padding:.33em .7em; border-radius:2mm; background:#fbf3df;color:#603e1b;font-size:.94em}
.hint{background:#e8f3ef;padding:5mm;border-radius:3mm;line-height:1.85}
bdi{unicode-bidi:isolate}
"""
colors=['#106762','#644886','#975227','#24578c','#903e55','#166157']

def page(n,body,group=0,cls=''):
    return f'''<section id="page{n}" class="{cls}" style="--accent:{colors[group]}">
    <header><b>✦ فانوس</b><span>دليل المبدع ‏ / ‏ محرّر ويندوز</span></header>
    {body}
    <footer><a href="#page2">دليل الأقسام</a><span>فانوس ‏ • ‏ التعلّم بالممارسة</span><b>{num(n)} ‏ / ‏ {num(total)}</b></footer>
    </section>'''

def lesson(i,x):
    steps=''.join(f'<div class="step"><i>{num(k)}</i><span>{txt(s)}</span></div>' for k,s in enumerate(x['steps'],1))
    return f'''<article><div class="copy"><h3><b>{num(i+1)}</b>{txt(x['title'])}</h3>
      <p class="goal"><strong>الهدف ‏ </strong>{txt(x['goal'])}</p>
      <div class="steps">{steps}</div>
      <p class="tip"><b>تلميح ‏ </b>{txt(x['tip'])}</p></div></article>'''

def build(course,guide):
    global total
    total=14+(len(guide)+3)//4
    assert len(course)==30 and all(len(x['steps'])==3 for x in course)
    pages=[page(1,'''<div style="margin-top:8mm"><span class="mark">٣٠ درسًا ‏ / ‏ ٦ أقسام</span><h1>دليل المبدع</h1>
    <p style="font-size:19px">اصنع حكايتك التفاعلية في فانوس</p></div>
    <div class="art">'''+sky()+'''</div>
    <h2 style="margin-bottom:4mm">ابدأ من هنا</h2>
    <div class="start"><strong>١ ‏ افتح المحرّر</strong><p>افتح ملف <bdi dir="ltr">Studio.html</bdi> في متصفّحك على ويندوز. إذا كنت تعمل على مشروع، اضغط «حفظ ملف» للاحتفاظ بنسخة قبل التجربة.</p></div>
    <div class="start"><strong>٢ ‏ اختر درسًا</strong><p>من أعلى المحرّر اضغط «دليل فانوس»، ابحث عن عنوان الدرس ثم اضغط «جرّب الدرس». تفتح نسخة مؤقتة فيها أدوات التدريب.</p></div>
    <div class="start"><strong>٣ ‏ اختبر النتيجة</strong><p>اضغط «تحقق من المحاولة». راجع التلميح أو اضغط «إعادة التدريب». اختر «رجوع لمشروعي» للخروج دون تغيير الأصل.</p></div>''',cls='cover')]
    directory=''
    for g in range(6):
        a=g*5
        group=course[a:a+5]
        name=txt(group[0]['section'])
        assert all(row['section']==group[0]['section'] for row in group)
        directory+=f'''<a class="index" style="--accent:{colors[g]}" href="#page{3+g*2}"><span class="ordinal">{num(g+1)}</span>
        <div><h3>{name}</h3><span>الدروس من {num(a+1)} إلى {num(a+5)}</span></div>
        <b>ص {num(3+g*2)} ‏ – ‏ {num(4+g*2)}</b></a>'''
        for j,(lo,hi) in enumerate(((a,a+2),(a+2,a+5))):
            content=''.join(lesson(i,course[i]) for i in range(lo,hi))
            pages.append(page(3+g*2+j,f'''<hgroup><div class="between"><span>القسم {num(g+1)} من ٦</span><span>الدروس {num(lo+1)} ‏ – ‏ {num(hi)}</span></div>
            <h2>{name}</h2></hgroup><div class="tiles n{hi-lo}">{content}</div>''',g))
    pages.insert(1,page(2,'''<div style="margin-top:10mm"><h2>دليل الأقسام</h2>
    <p>اضغط على اسم القسم لفتحه. <a href="#page15">ملحق السيناريو يبدأ من صفحة ١٥.</a></p></div>
    <div class="directory">'''+directory+'''</div><div class="hint"><b>عند حفظ عملك</b><br>
    احتفظ بملف <bdi dir="ltr">JSON</bdi> لمواصلة التعديل، واستخدم «تصدير القصة <bdi dir="ltr">HTML</bdi>» من قسم التسليم لإعداد نسخة العرض.</div>'''))
    for k in range(0,len(guide),4):
        notes=''.join(f'<div class="start"><strong>{num(i+1)} ‏ {txt(label)}</strong><p>{txt(step)}</p></div>' for i,(label,step) in enumerate(guide[k:k+4],k))
        pages.append(page(15+k//4,f'<hgroup><h2>{"من النص إلى العرض" if k<8 else "الصورة والحركة" if k<12 else "الحركة والصوت" if k<20 else "فانوس على أندرويد"}</h2><p>ملحق تطبيقي • جرّب في نسخة تدريب من مشروعك.</p></hgroup>{notes}',cls='cover'))
    return '<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>فانوس • دليل المبدع</title><style>'+css+'</style><body>'+''.join(pages)+'</body></html>'

def generate(p,course,guide):
    p.set_content(build(course,guide))
    p.emulate_media(media='print')
    p.evaluate('document.fonts.ready')
    result=p.evaluate("""async()=>{
     for(const a of document.querySelectorAll('article')){
      const item=a.querySelector('.copy'), css=getComputedStyle(a)
      let size=a.closest('.n2')?18:16
      for(;size>=11;size-=.25){
       a.style.setProperty('--type',size+'px')
       if(item.offsetHeight+parseFloat(css.paddingTop)+parseFloat(css.paddingBottom)<=a.clientHeight && item.scrollWidth<=item.clientWidth+1)break
      }
      if(size<11)throw Error('Overflow: '+item.innerText)
     }
     await document.fonts.ready
     for(const page of document.querySelectorAll('section')){
      const footer=page.querySelector('footer')
      if(footer.getBoundingClientRect().bottom>page.getBoundingClientRect().bottom-24)throw Error('Check page: '+page.id)
     }
     return document.querySelectorAll('article').length
    }""")
    assert result==30
    p.pdf(path='Tutorial.pdf',prefer_css_page_size=True, print_background=True, tagged=True,outline=True)
    print(f'Generated Tutorial.pdf (30 lessons, {total} A4 pages)')

if __name__=='__main__':
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=which('chromium') or which('google-chrome'),args=['--no-sandbox'])
        p=b.new_page()
        p.set_content(Path('Studio.html').read_text(encoding='utf-8'))
        data=p.evaluate('course.map(({section,title,steps,goal,tip})=>({section,title,steps,goal,tip}))')
        generate(p,data,p.evaluate("[...scriptGuide,...cutHelp,...poseGuide,...speechGuide,...phoneGuide,...gameGuide,...androidBuildGuide]"))
        b.close()
