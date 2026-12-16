"""Release signing failure paths with synthetic values. No personal keys or SDK needed."""
from contextlib import contextmanager, redirect_stderr
from io import StringIO
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import android_sign as sign
from check_android_build import CONFIG


class SigningChecks(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix='اختبار التوقيع ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.key = self.root/'qa.p12'
        self.key.write_bytes(b'fixture')
        self.tools = dict(java=Path('java'), tools=self.root)
        self.secret = secrets.token_hex(16)

    def test_private_key_location(self):
        for path, alias in [(sign.ROOT/'Studio.html','release'), (self.key,'AndroidDebugKey'),
                            (self.key,' '), (self.key,'-help')]:
            with self.assertRaises(sign.BuildError):
                sign.signing_key(path,alias)

    def test_password_only_in_stdin(self):
        def tool(argv, **kw):
            self.assertNotIn(self.secret, repr(argv))
            self.assertEqual(kw['input'], (self.secret+'\n').encode())
            self.assertEqual(kw['stderr'], subprocess.DEVNULL)
            return subprocess.CompletedProcess(argv,1,stdout=self.secret.encode())
        with patch.object(subprocess, 'run', tool), self.assertRaises(sign.BuildError) as failure:
            sign.selected_certificate(self.tools,self.key,'demo',self.secret)
        self.assertNotIn(self.secret, str(failure.exception))

    def test_bad_command_line(self):
        log = StringIO()
        with redirect_stderr(log), self.assertRaises(SystemExit):
            sign.SafeParser().parse_args(['--password',self.secret])
        self.assertNotIn(self.secret,log.getvalue())

    def test_no_debug_certificate(self):
        with patch.object(sign,'private_command',return_value=b'CN=Android Debug'):
            with self.assertRaises(sign.BuildError):
                sign.selected_certificate(self.tools,self.key,'fixture',self.secret)

    def test_wrong_signer_blocks_delivery(self):
        @contextmanager
        def assembled(*args):
            yield self.root, self.root/'unsigned.apk', b'story'
        with patch.object(sign, 'assembled', assembled), patch.object(sign,'toolchain',return_value=self.tools), \
             patch.object(sign,'selected_certificate',return_value='1'*64), patch.object(sign,'sign_package'), \
             patch.object(sign,'verify_output',return_value='2'*64), patch.object(sign,'publish') as deliver:
            with self.assertRaisesRegex(sign.BuildError,'differs'):
                sign.build_release(CONFIG,self.root,self.key,'demo',ask=lambda _:self.secret)
            deliver.assert_not_called()

    def test_line_breaks_rejected(self):
        with patch.object(subprocess,'run') as run, self.assertRaises(sign.BuildError):
            sign.private_command(['keytool'], ['one\ntwo'], 'denied')
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
