"""Offline toolchain diagnostic and isolation of exported stories."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
from android_tools import binary, inspect, write_report
from check_cutout import editor
from check_templates import download

EXPECTED = dict(java='17.0.13', javac='17.0.13', gradle='8.9', platform='35', tools='35.0.0')


def reports():
    bad = []
    with TemporaryDirectory(prefix='فانوس محلي ') as temp:
        root = Path(temp)
        tools = root/'build-tools'/'35.0.0'
        platform = root/'platforms'/'android-35'
        for folder in [tools/'lib', platform, root/'bin']:
            folder.mkdir(parents=True)
        (tools/'source.properties').write_text('Pkg.Revision=35.0.0\n')
        with ZipFile(platform/'android.jar', 'w') as z:
            z.writestr('android/app/Activity.class', b'fixture')
        for name in [binary(k) for k in ('d8', 'apksigner', 'aapt2', 'zipalign')]+['lib/d8.jar','lib/apksigner.jar']:
            (tools/name).write_text('fixture')
        for name in ('java','javac','gradle'):
            (root/'bin'/binary(name)).touch()
        env = dict(JAVA_HOME=temp, ANDROID_HOME=temp, PATH=str(root/'bin'))
        out = {'java':'openjdk version "17.0.13"', 'javac':'javac 17.0.13','gradle':'\nGradle 8.9\n'}
        def run(cmd, **kw):
            from subprocess import CompletedProcess
            path = Path(cmd[0])
            assert path.parent == root/'bin' and len(cmd)==2 and kw['timeout']<=15
            return CompletedProcess(cmd, 0, out[path.stem])
        with patch('android_tools.subprocess.run', run):
            full = inspect(env)
            assert full['versions']==EXPECTED,full
            report = write_report(full, root/'local')
            assert json.loads(report.read_text())==full and temp not in report.read_text()
            for key,path in [('java',root/'bin'/binary('java')), ('javac',root/'bin'/binary('javac')),
                             ('gradle',root/'bin'/binary('gradle')), ('platform',platform/'android.jar'),
                             ('tools',tools/'lib/d8.jar')]:
                missing=path.with_name('absent')
                path.rename(missing)
                result=inspect(env)
                assert result['versions']==dict(EXPECTED,**{key:None})
                missing.rename(path)
                bad.append(result)
            out['gradle']='Gradle 8.7\n'
            bad.append(inspect(env))
            assert bad[-1]['versions']['gradle']=='8.7'
            (platform/'android.jar').write_text('invalid')
            assert inspect(env)['versions']['platform'] is None
    return full,bad


def check():
    full,bad=reports()
    with editor() as (p,_):
        p.route('**/Studio.html',lambda route:route.fulfill(content_type='text/html; charset=utf-8',
                                                            body=Path('Studio.html').read_bytes()))
        p.goto('https://lantern.invalid/Studio.html')
        before=p.evaluate('JSON.stringify(project)')
        p.evaluate('openTab(4)')
        p.locator('#buildTools summary').click()
        def upload(obj):
            p.set_input_files('#toolsFile',dict(name='report.json',mimeType='application/json',
                              buffer=json.dumps(obj).encode()))
            p.wait_for_function("document.querySelector('#toolsResult').dataset.state!=='loading'")
            return p.locator('#toolsResult').get_attribute('data-state')
        for width in [1366,360]:
            p.set_viewport_size({'width':width,'height':820})
            assert upload(full)=='match'
            assert p.locator('#toolsResult li').count()==5
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            for report in bad:
                assert upload(report)=='missing'
                assert p.locator('#toolsResult li[data-ok=false]').count()==1
            for report in [{'name':'my story'},dict(full,versions={'java':'<img>'}),'x'*8500,None]:
                assert upload(report)=='invalid'
                assert not p.locator('#toolsResult li').count()
        assert before==p.evaluate('JSON.stringify(project)')
        raw=download(p,p,'saveFile()')
        assert b'LanternTools' not in raw
        assert p.evaluate('raw=>readProject(raw).name===project.name', raw.decode())
        bundle=download(p,p,'saveBundle(document.querySelector("#saveBundle"))')
        assert b'LanternTools' not in bundle
        assert p.evaluate('async raw=>(await unpackProject(JSON.parse(raw))).name===project.name', bundle.decode())
        body=download(p,p,'exportStory()').decode()
        for source in [body,Path('Story.html').read_text()]:
            assert all(s not in source for s in ('android_tools.py','LanternTools/1','toolsResult','buildToolsPanel'))
            p.goto('about:blank')
            p.set_content(source)
            assert p.evaluate('playing&&!!fixed')
    print('PASS tools • synthetic SDK and versions, missing dependencies, invalid input, mobile, save, bundle, export, Story')


if __name__=='__main__':
    check()
