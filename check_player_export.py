"""Real UI -> portable project, Android recipe, offline story and staged source."""
import json
import sys
from pathlib import Path
from test_download import read_download
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from android_template import export_template, stage_player
from check_cutout import editor
from check_templates import download

APP_ID = 'org.example.story_2'
INVALID = ('', 'single', 'org..story', 'org.2stories', '.story', 'org.end.',
           'org.story name', 'org.class', 'org.when', 'org.Bad', 'org.قصتي',
           'studio.lantern.reader', 'org.name\n', 'org.'+'x'*221, 'x.test";\n')
FORMAT = 'LanternAndroid/1'


def rejected(config):
    try:
        with stage_player(config=config):
            raise AssertionError('accepted invalid settings')
    except ValueError:
        pass


def check_project(p, config):
    raw=download(p,p,'saveFile()').decode()
    bundle=download(p,p,'saveBundle(document.querySelector("#saveBundle"))').decode()
    assert p.evaluate('raw=>readProject(raw).androidExport', raw)==config
    if config.get("icon") and len(sys.argv)>1 and sys.argv[1].endswith(".apk"):
        from check_android import HOME, packaged
        assets=packaged(sys.argv[1])
        def serve(route):
            name=route.request.url.removeprefix(HOME)
            mime={'js':'application/javascript','html':'text/html','css':'text/css','lantern':'application/json'}
            route.fulfill(body=assets[name],content_type=mime[name.split('.')[-1]]+';charset=utf-8')
        with p.context.browser.new_context(offline=True, reduced_motion="reduce") as ctx:
            phone=ctx.new_page()
            phone.set_default_timeout(15000)
            phone.route('**/*',serve)
            phone.goto(HOME+'index.html')
            with phone.expect_file_chooser() as picked:
                phone.click('#open')
            picked.value.set_files(dict(name='Identity.lantern',mimeType='application/json',buffer=bundle.encode()))
            phone.wait_for_function("document.querySelector('#status').textContent.includes('تم فتح')")
            phone.click('#play')
            phone.frame_locator('#theater iframe').locator('#actions button').first.wait_for()
            print('PASS illustrated bundle in Android reader assets')
    assert p.evaluate('async raw=>(await unpackProject(JSON.parse(raw))).androidExport', bundle)==config
    assert p.evaluate("""raw=>{
        const x=JSON.parse(raw)
        x.androidExport.applicationId='org..story'
        try{decodeProject(x);return false}catch{return true}
    }""", raw)
    p.evaluate('raw=>{project=readProject(raw);idx=0;openTab(4)}',raw)
    p.click('#appMaker summary')
    assert p.input_value('#appId')==APP_ID


def check_identity(p):
    p.evaluate('openTab(4)')
    p.click('#appMaker summary')
    p.click('#appPermissions summary')
    assert 'صفر' in p.inner_text('#appPermissions')
    assert 'الكاميرا' in p.inner_text('#appPermissions')
    p.click('#appPermissions summary')
    for width in [1366,360]:
        p.set_viewport_size({'width':width,'height':790})
        for value in INVALID:
            if '\n' in value:
                assert p.evaluate('id=>!!applicationIdIssue(id)',value)
                continue
            p.fill('#appId',value)
            assert p.is_disabled('#appApply') and p.is_disabled('#appSave')
            assert p.inner_text('#appMessage')
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        p.fill('#appId','org..name')
        assert '2' in p.inner_text('#appMessage')
        p.fill('#appId',APP_ID)
    p.click('#appApply')
    assert p.evaluate('project.androidExport.applicationId')==APP_ID
    p.fill('#appId','com.newstory.application')
    assert p.is_disabled('#appSave')
    p.once('dialog',lambda dialog:dialog.dismiss())
    p.click('#appApply')
    assert p.evaluate('project.androidExport.applicationId')==APP_ID
    p.click('#appRevert')
    assert p.input_value('#appId')==APP_ID
    assert not p.is_disabled('#appSave')


def recipe(p):
    with p.expect_download() as d:
        p.click('#appSave')
    return json.loads(read_download(d.value).decode('utf-8'))


def check_version(p):
    p.fill('#appVersion','2')
    assert not p.is_disabled('#appApply')
    p.click('#appApply')
    cfg=recipe(p)
    assert cfg['versionCode']==2
    with stage_player(config=cfg) as staged:
        assert 'versionCode = 2' in (staged/'app/build.gradle.kts').read_text()
    check_project(p,dict(applicationId=APP_ID,versionCode=2))
    assert p.input_value('#appVersion')=='2'
    p.fill('#appVersion','1')
    assert p.is_disabled('#appApply') and p.is_disabled('#appSave')
    p.click('#appRevert')
    assert p.input_value('#appVersion')=='2'
    p.fill('#appId','org.example.newstory')
    p.fill('#appVersion','1')
    p.once('dialog',lambda dialog:dialog.accept())
    p.click('#appApply')
    assert recipe(p)['applicationId']=='org.example.newstory'

def check_brand(p):
    import io
    from PIL import Image
    title = 'قصص & نور 50% "ليلة"'
    p.fill('#appLabel',title)
    def upload(content):
        p.set_input_files('#appIcon',dict(name='local.png',mimeType='image/png',buffer=content))
    upload(b'broken')
    p.wait_for_function("document.querySelector('#appMessage').textContent.includes('تعذّر')")
    assert p.is_disabled('#appSave')
    for w,h in [(320,160),(100,200)]:
        icon=Image.new('RGBA',(w,h),(255,140,18,152))
        img=io.BytesIO()
        icon.save(img,'PNG')
        upload(img.getvalue())
        p.wait_for_function("""()=>[...document.querySelectorAll('#appPreview img')].every(
          img=>img.complete && img.naturalHeight===512 && !img.hidden)
          && !document.querySelector('#appApply').disabled""")
        assert p.locator('#appPreview img').count()==2
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        p.click('#appApply')
        cfg=recipe(p)
        assert cfg['label']==title and cfg['applicationId']==APP_ID
        with TemporaryDirectory() as temp:
            with ZipFile(export_template(Path(temp),config=cfg)) as z:
                path='LanternPlayer/app/src/main/'
                manifest=z.read(path+'AndroidManifest.xml')
                assert b'@mipmap/lantern_player' in manifest
                assert b'&amp;' in z.read(path+'res/values/strings.xml')
                for dpi,size in [('mdpi',48),('hdpi',72),('xhdpi',96),('xxhdpi',144),('xxxhdpi',192)]:
                    file=path+f'res/mipmap-{dpi}/lantern_player.png'
                    with Image.open(io.BytesIO(z.read(file))) as result:
                        assert result.size==(size,size)
                        alpha=result.getchannel('A')
                        left,top,right,bottom=alpha.point(lambda x:255 if x>80 else 0).getbbox()
                        assert abs((right-left)/(bottom-top)-w/h)<0.15
                        assert abs(left+right-size)<=1 and abs(top+bottom-size)<=1
                        assert alpha.getpixel((0,0))==0 and alpha.getpixel((size//2,size//2))==152
    settings=p.evaluate('project.androidExport')
    p.click('#appDropIcon')
    assert p.is_disabled('#appSave')
    p.click('#appRevert')
    assert p.locator('#appPreview img').first.get_attribute('src')==settings['icon']
    check_project(p,settings)
    assert p.input_value('#appLabel')==title
    rejected(dict(cfg,icon='data:image/png;base64,xxxx'))
    rejected(dict(cfg,label='x\n\x00'))
    print('PASS labels, XML, transparent portrait/landscape icons, alpha, 5 densities, reject, cancel, reload')
    return settings


def check_story(p):
    from build_story import payload
    from copy import deepcopy
    # Only the second ending has media. The editor's asset library and drafts stay private.
    p.evaluate("""()=>{
        project.scenes=[
           scene(['البدء','اختر طريقك',0,[['يمين',0,1],['يسار',1,2]]]),
           scene(['الشمس','وصول',0,[]]),
           scene(['القمر','</script><script>window.injected=true</script> $&',1,[]])
        ]
        project.name='القصة الكاملة'
        Object.assign(project.scenes[2],{hero:avatar,sound:practiceTone(480),cutSource:'data:image/png;base64,DO_NOT_SHIP'})
        project.places=[{name:'DO_NOT_SHIP',data:{bg:avatar,theme:2}}]
        project.scriptDraft='DO_NOT_SHIP'
        project.extra='DO_NOT_SHIP'
        idx=0;render();openTab(4)
    }""")
    p.click('#appMaker summary')
    p.click('#appPermissions summary')
    assert 'التسجيلات المضمّنة' in p.inner_text('#appPermissions')
    with p.expect_download() as got:
        p.click('#appStory')
    assert got.value.suggested_filename=='LanternStory.json'
    cfg=json.loads(read_download(got.value).decode('utf-8'))
    assert len(cfg['story']['scenes'])==3
    assert 'DO_NOT_SHIP' not in json.dumps(cfg)
    assert p.evaluate("project.extra==='DO_NOT_SHIP'&&project.places.length===1")
    bad=deepcopy(cfg)
    bad['story']['scenes'][0]['choices'][0][2]='gone'
    rejected(bad)
    bad=deepcopy(cfg)
    bad['story']['scenes'][2]['sound']='https://example.invalid/voice'
    rejected(bad)
    rejected(dict(cfg,story='<script>'))
    with TemporaryDirectory() as temp:
        with ZipFile(export_template(Path(temp), config=cfg)) as z:
            names=[n for n in z.namelist() if '/assets/' in n]
            assert names==['LanternPlayer/app/src/main/assets/Story.html']
            html=z.read(names[0]).decode()
    assert 'appPermissions' not in html and 'android_permissions.py' not in html
    assert 'DO_NOT_SHIP' not in html and APP_ID not in html and 'appMaker' not in html
    exported=download(p,p,'exportStory()').decode()
    assert json.loads(payload(html))==cfg['story']==json.loads(payload(exported))
    for doc in (exported,html):
        for number in (0,1):
            p.goto('about:blank')
            p.set_content(doc)
            p.locator('#actions button').nth(number).click()
            assert p.evaluate('idx')==number+1 and p.evaluate('typeof window.injected')=='undefined'
            if number:
                assert p.evaluate('current().hero')==cfg['story']['scenes'][2]['hero']
                assert p.evaluate('current().sound.startsWith("data:audio/")')
                assert p.evaluate('current().name')=='القمر'
    print('PASS Android story, second ending media offline, escaped text, excluded drafts and source art')


def check_build_review(p):
    import hashlib
    p.click('#apkReview summary')
    def compare(report, apk=b'fixture'):
        files=[dict(name='build.json',mimeType='application/json',buffer=json.dumps(report).encode()),
               dict(name='test.apk',mimeType='application/octet-stream',buffer=apk)]
        p.set_input_files('#apkFiles',files)
        p.wait_for_function("['match','wrong','invalid'].includes(document.querySelector('#apkResult').dataset.state)")
        return p.get_attribute('#apkResult','data-state')
    report=dict(format='LanternBuild/1',variant='debug',applicationId=APP_ID,
                sha256=hashlib.sha256(b'fixture').hexdigest())
    assert compare(report)=='match'
    release=dict(report,variant='release',certificate='c'*64)
    assert compare(release)=='match'
    assert p.inner_text('#apkResult code')==release['certificate']
    assert compare(dict(release,certificate='bad'))=='invalid'
    assert not p.locator('#apkResult code').count()
    assert compare(dict(release,variant='unknown'))=='invalid'
    assert compare(report,b'changed')=='wrong'
    assert compare(dict(report,applicationId='org.another.test'))=='wrong'
    assert compare({})=='invalid'
    p.fill('#appId','org.other.app')
    assert not p.inner_text('#apkResult')
    p.click('#appRevert')
    p.click('#apkReview summary')
    print('PASS local report, mismatched digest, other application, invalid report, reset')


def check():
    for value in INVALID:
        rejected(dict(format=FORMAT,applicationId=value))
    rejected(dict(format='newer',applicationId=APP_ID))
    rejected(dict(format=FORMAT,applicationId=APP_ID,privateData='no'))
    with editor() as (p,_):
        p.route('**/Studio.html',lambda r:r.fulfill(content_type='text/html; charset=utf-8',
                                                   body=Path('Studio.html').read_bytes()))
        p.goto('https://lantern.invalid/Studio.html')
        check_identity(p)
        check_build_review(p)
        settings=dict(applicationId=APP_ID)
        check_project(p,settings)
        cfg=recipe(p)
        assert cfg==dict(settings,format=FORMAT)
        with TemporaryDirectory(prefix='مشروع فانوس ') as tmp:
            out=export_template(Path(tmp),config=cfg)
            with ZipFile(out) as z:
                script=z.read('LanternPlayer/app/build.gradle.kts').decode()
                assert f'applicationId = "{APP_ID}"' in script
                assert 'namespace = "studio.lantern.player"' in script
                assert all(b'LanternAndroid/' not in z.read(n) for n in z.namelist())
        brand=check_brand(p)
        exported=download(p,p,'exportStory()').decode()
        assert brand['icon'] not in exported and brand['label'] not in exported
        for html in [exported,Path('Story.html').read_text()]:
            assert all(key not in html for key in ('androidExport',APP_ID,'appMaker','LanternAndroid/','apkReview','LanternBuild/'))
            for index in [0,1]:
                p.goto('about:blank')
                p.set_content(html)
                assert p.evaluate('playing&&!!fixed')
                p.locator('#actions button').nth(index).click()
                assert p.evaluate('idx!==0')
    with editor() as (p,_):
        p.evaluate("project.androidExport={applicationId:'org.example.story_2'}")
        check_story(p)
    with editor() as (p,_):
        p.route('**/Studio.html',lambda r:r.fulfill(content_type='text/html; charset=utf-8',body=Path('Studio.html').read_bytes()))
        p.goto('https://lantern.invalid/Studio.html')
        check_identity(p)
        check_version(p)
    print('PASS app identity, version, duplicate dots, reserved names, cancel, reopen, .lantern, staged Gradle, two offline choices')


if __name__=='__main__':
    check()
