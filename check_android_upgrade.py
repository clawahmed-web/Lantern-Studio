"""Regression checks for the story version and update gate."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from android_build import BuildError
from android_template import validate_config
from android_upgrade import version_code, require_upgrade, check_certificate, check_output

class UpgradeChecks(unittest.TestCase):
    def setUp(self):
        self.config=dict(format='LanternAndroid/1', applicationId='org.example.show', versionCode=2)
        self.cert='a'*64

    def test_version_validation(self):
        validate_config(self.config)
        self.assertEqual(version_code({}),1)
        for value in (False, True, 0, -1, 1.5, '2', 2100000001):
            with self.assertRaises(ValueError):
                validate_config(dict(self.config,versionCode=value))

    def test_update_requires_previous(self):
        with self.assertRaises(BuildError):
            require_upgrade(self.config,None,{})
        self.assertIsNone(require_upgrade(dict(self.config,versionCode=1),None,{}))

    def test_other_identity_equal_and_lower(self):
        for identity,code in [('org.example.other',1),('org.example.show',2),('org.example.show',3)]:
            with patch('android_upgrade.apk_identity',return_value=(identity,code,self.cert)):
                with self.assertRaises(BuildError):
                    require_upgrade(self.config,Path('previous.apk'),{})

    def test_valid_and_wrong_certificate(self):
        with patch('android_upgrade.apk_identity',return_value=('org.example.show',1,self.cert)):
            expected=require_upgrade(self.config,Path('previous.apk'),{})
            self.assertEqual(expected,self.cert)
            check_certificate(expected,self.cert)
            with self.assertRaises(BuildError):
                check_certificate(expected,'b'*64)

    def test_output_must_match(self):
        for code in (1,2):
            with patch('android_upgrade.apk_identity',return_value=('org.example.show',code,self.cert)):
                if code==2:
                    check_output(Path('candidate.apk'),self.config,{},self.cert)
                else:
                    with self.assertRaises(BuildError):
                        check_output(Path('candidate.apk'),self.config,{},self.cert)

if __name__=='__main__':
    unittest.main()
