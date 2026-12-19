"""Real Gradle APK upgrade integration with disposable test keys only."""
import json
from pathlib import Path
import subprocess
import tempfile
from android_build import BuildError, toolchain
from android_sign import build_release
from android_upgrade import apk_identity, require_upgrade
from copy import deepcopy
from check_android_build import CONFIG
from android_template import validate_story

def reject(fn):
    try:
        fn()
    except BuildError:
        return
    raise AssertionError('Invalid update was accepted')

def main():
    tools=toolchain()
    story=deepcopy(CONFIG['story'])
    story['name']='تحديث فانوس'
    start=story['scenes'][0]
    start.update(name='البداية',text='اختر طريقك',choices=[['الشمس',0,'sun'],['القمر',0,'moon']],hide=False,motion=0,x=.26,y=.69,size=.32,walkSpeed=24)
    for scene_id,title in [('sun','نهاية الشمس'),('moon','نهاية القمر')]:
        story['scenes'].append(dict(start,sceneId=scene_id,name=title,text=title,choices=[]))
    validate_story(story)
    cfg={'format':'LanternAndroid/1','applicationId':'org.example.lantern.phoneqa5',
         'label':'تحديث فانوس','story':story}
    with tempfile.TemporaryDirectory(prefix='lantern-qa-') as folder:
        root=Path(folder)
        keys=[root/'test-a.p12',root/'test-b.p12']
        password='lantern-QA-only-2026'
        for i,key in enumerate(keys):
            subprocess.run([str(tools['java'].with_name('keytool')),'-genkeypair','-storetype','PKCS12',
                            '-keystore',str(key),'-alias','qa','-keyalg','RSA','-keysize','2048',
                            '-validity','3','-dname',f'CN=Lantern QA {i}',
                            '-storepass',password,'-keypass',password],check=True,capture_output=True)
        out=root/'output'
        def build(config,key=keys[0],previous=None):
            return build_release(config,out,key,'qa',offline=previous is not None,ask=lambda _:password,previous=previous)
        first=build(cfg)
        original=apk_identity(first,tools)
        assert original[:2]==(cfg['applicationId'],1)
        next_cfg=dict(cfg,versionCode=2)
        reject(lambda:require_upgrade(dict(next_cfg,applicationId='org.example.other'),first,tools))
        reject(lambda:require_upgrade(cfg,first,tools))
        reject(lambda:build(next_cfg,keys[1],first))
        assert len(list(out.rglob('*.apk')))==1
        second=build(next_cfg,previous=first)
        assert apk_identity(second,tools)==(original[0],2,original[2])
        reject(lambda:require_upgrade(cfg,second,tools))
        for path,code in [(first,1),(second,2)]:
            report=json.loads(path.with_name('build.json').read_text())
            assert report['versionCode']==code and report['certificate']==original[2]
        print('PASS real APK version 1 to 2; same signer; wrong identity, equal/lower version, wrong signer rejected')
        # Share only APKs and sanitized reports for this synthetic test story.
        import shutil
        target=Path('qa-output')
        target.mkdir(exist_ok=True)
        for path,code in [(first,1),(second,2)]:
            shutil.copyfile(path,target/f'lantern-v{code}.apk')
            shutil.copyfile(path.with_name('build.json'),target/f'build-v{code}.json')

if __name__=='__main__':
    main()
