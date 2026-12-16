"""Negative cases for the local builder. No Android SDK needed for these tests."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from android_build import BuildError, build_debug, run_job, inspect_package
from android_template import PLAYER

CONFIG = dict(format='LanternAndroid/1',applicationId='org.example.show',
              story=dict(name='تجربة',schemaVersion=3,scenes=[dict(
                  sceneId='start',name='س',text='تجربة',choices=[],theme=0,motion=0,
                  hero='',bg='',sound='',x=.5,y=.7,size=.2)]))


class BuildChecks(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory(prefix='تجربة بناء ')
        self.addCleanup(temp.cleanup)
        self.dest=Path(temp.name)
        self.old=self.dest/'app-debug.apk'
        self.old.write_bytes(b'previous')
        self.env=dict(gradle=Path('gradle'),java=Path('java'),tools=self.dest)
        self.tooling=patch('android_build.toolchain',return_value=self.env)
        self.tooling.start()
        self.addCleanup(self.tooling.stop)

    def check_failed(self,run):
        with patch('android_build.run_job',run):
            with self.assertRaises(BuildError):
                build_debug(CONFIG,self.dest)
        self.assertEqual(self.old.read_bytes(),b'previous')
        self.assertEqual(list(self.dest.rglob('*.apk')),[self.old])

    def test_failure_even_with_artifact(self):
        def fail(argv,work,*args):
            file=work/'app/build/outputs/apk/debug/app-debug.apk'
            file.parent.mkdir(parents=True)
            file.write_bytes(b'not a build')
            raise BuildError('Gradle failed')
        self.check_failed(fail)

    def test_no_artifact(self):
        self.check_failed(lambda *args:None)

    def test_missing_story(self):
        with self.assertRaises(ValueError):
            build_debug(dict(format='LanternAndroid/1',applicationId='org.example.show'),self.dest)

    def test_timeout_and_nonzero_exit(self):
        for timeout,body in [(0.3,'import time; time.sleep(8)'),
                             (10,'print("SENSITIVE_TEST_INPUT");raise SystemExit(5)')]:
            with self.assertRaises(BuildError) as failure:
                run_job([sys.executable,'-c',body],self.dest,timeout,[])
            self.assertNotIn('SENSITIVE_TEST_INPUT',str(failure.exception))

    def test_cancel_does_not_publish(self):
        with patch('android_build.run_job',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                build_debug(CONFIG,self.dest)
        self.assertEqual(list(self.dest.iterdir()),[self.old])

    def test_log_allowlist(self):
        events=[]
        run_job([sys.executable,'-c','print("> Task :app:assembleDebug");print("token=PRIVATE")'],
                self.dest,10,events)
        self.assertTrue(any('assembleDebug' in line for line in events))
        self.assertNotIn('PRIVATE',json.dumps(events))

    def test_invalid_package_content(self):
        for extra,story in [({},b'wrong story'),({'assets/draft.json':b'other project'},b'ok')]:
            artifact=self.dest/'candidate.apk'
            with ZipFile(artifact,'w') as z:
                for f in ('classes.dex','resources.arsc','AndroidManifest.xml'):
                    z.writestr(f,b'test')
                z.writestr('assets/Story.html',story)
                for f,body in extra.items():
                    z.writestr(f,body)
            with self.assertRaises(BuildError):
                inspect_package(artifact,b'ok')


if __name__=='__main__':
    unittest.main()
