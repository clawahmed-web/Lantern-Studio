"""Real UI -> portable project, Android recipe, offline story and staged source."""
import json
from pathlib import Path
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
    return json.loads(Path(d.value.path()).read_text())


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
        exported=download(p,p,'exportStory()').decode()
        for html in [exported,Path('Story.html').read_text()]:
            assert all(key not in html for key in ('androidExport',APP_ID,'appMaker','LanternAndroid/'))
            for index in [0,1]:
                p.goto('about:blank')
                p.set_content(html)
                assert p.evaluate('playing&&!!fixed')
                p.locator('#actions button').nth(index).click()
                assert p.evaluate('idx!==0')
    print('PASS app identity, duplicate dots, reserved names, cancel, reopen, .lantern, staged Gradle, two offline choices')


if __name__=='__main__':
    check()
