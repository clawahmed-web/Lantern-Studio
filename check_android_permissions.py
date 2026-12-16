"""Reject manifest changes, unexpected requests and incomplete inspection."""
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from android_template import TEMPLATE,stage_player
from android_permissions import audit_apk,audit_manifest

APP='org.example.demo'


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('permission check unexpectedly passed')


def test_permissions():
    with TemporaryDirectory() as folder:
        root=Path(folder).resolve()
        manifest=root/'AndroidManifest.xml'
        source=(TEMPLATE/'app/src/main/AndroidManifest.xml').read_text()
        xml=source.replace('<manifest ',f'<manifest package="{APP}" ')
        manifest.write_text(xml)
        assert audit_manifest(manifest,APP)==APP
        reject(audit_manifest,manifest,'org.example.other')
        for tag in ['uses-permission','uses-permission-sdk-23','uses-permission-sdk-m']:
            for permission in ['CAMERA','INTERNET','RECORD_AUDIO','READ_MEDIA_IMAGES']:
                extra=f'<{tag} android:name="android.permission.{permission}"/>'
                manifest.write_text(xml.replace('<application',extra+'<application'))
                reject(audit_manifest,manifest,APP)
        for raw in ('<manifest/>','<broken>',xml.replace('<application','<uses-permission/><application')):
            manifest.write_text(raw)
            reject(audit_manifest,manifest,APP)
        apk=root/'demo.apk'
        apk.touch()
        tool=root/'aapt2'
        tool.touch()
        report='package: '+APP
        tree='E: manifest (line=1)\n  E: application (line=5)\n    E: activity (line=6)'
        def inspect(text,xmltree=tree,code=0):
            return patch('android_permissions.subprocess.run',side_effect=[
                CompletedProcess([],code,text),CompletedProcess([],code,xmltree)])
        with inspect(report):
            assert audit_apk(apk,APP,tool)==APP
        for extra in ["uses-permission: name='android.permission.CAMERA'","unrecognised"]:
            with inspect(report+'\n'+extra):
                reject(audit_apk,apk,APP,tool)
        with inspect(report,tree+'\n  E: uses-permission-sdk-23 (line=8)'):
            reject(audit_apk,apk,APP,tool)
        for args in [('',tree,0),('package: org.other',tree,0),(report,'unexpected',0),(report,tree,1)]:
            with inspect(*args):
                reject(audit_apk,apk,APP,tool)
        from shutil import copytree
        modified=root/'unwanted'
        copytree(TEMPLATE,modified)
        (modified/'app/src/main/AndroidManifest.xml').write_text(
            source.replace('<application','<uses-permission android:name="android.permission.CAMERA"/><application'))
        try:
            with stage_player(modified):
                raise AssertionError('issued an overprivileged template')
        except ValueError:
            pass
    print('PASS manifest, SDK-specific declarations, wrong package, failed checks, modified template')


if __name__=='__main__':
    test_permissions()
