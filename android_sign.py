"""Build and verify a single-story release using a local, external signing key."""
import argparse
import getpass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import warnings

from android_build import BuildError, assembled, choose_story, publish, toolchain, verify_output
from android_template import ROOT, validate_config
from android_tools import binary
from android_upgrade import version_code, require_upgrade, check_certificate, check_output


def signing_key(path, alias):
    key = path.expanduser().resolve(strict=True)
    source = ROOT.parent if (ROOT.parent/'.git').exists() else ROOT
    if not key.is_file() or source in key.parents:
        raise BuildError('Keep the signing key outside the project and repository')
    if (key.name.casefold() == 'debug.keystore' or alias.casefold() == 'androiddebugkey'
            or not alias.strip() or alias.startswith('-') or any(ord(c)<32 for c in alias)):
        raise BuildError('Choose your release key and its alias')
    return key


def prompt(label):
    if not sys.stdin.isatty():
        raise BuildError('Use an interactive terminal for signing')
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        try:
            return getpass.getpass(label)
        except getpass.GetPassWarning:
            raise BuildError('Hidden input is not available') from None


def private_command(argv, values, failure):
    if any(not v or any(c in v for c in '\r\n\0') for v in values):
        raise BuildError('Enter a non-empty, single-line password')
    # Neither the Gradle process, shell, environment nor console receives a password.
    try:
        result = subprocess.run([str(arg) for arg in argv],
                                input=('\n'.join(values)+'\n').encode('utf-8'),
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=90)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise BuildError(failure) from None
    if result.returncode:
        raise BuildError(failure)
    return result.stdout


def selected_certificate(tools, key, alias, password):
    keytool = tools['java'].with_name(binary('keytool'))
    der = private_command([keytool, '-exportcert', '-keystore', key, '-alias', alias],
                          [password], 'Check the keystore, alias and password')
    if not der or b'android debug' in der.lower():
        raise BuildError('Choose a non-debug certificate')
    return sha256(der).hexdigest()


def sign_package(tools, unsigned, dest, key, alias, store_password, key_password):
    private_command([tools['java'], '-jar', tools['tools']/'lib/apksigner.jar', 'sign',
                     '--ks', key, '--ks-key-alias', alias, '--ks-pass', 'stdin',
                     '--key-pass', 'stdin', '--out', dest, unsigned],
                    [store_password, key_password], 'Signing failed. Check the private key and password')
    if not dest.is_file():
        raise BuildError('No signed output')


def build_release(config, output, keystore, alias, offline=False, timeout=1200, ask=prompt, *, previous=None):
    validate_config(config)
    if 'story' not in config:
        raise BuildError('Download the complete story for Android first')
    key = signing_key(keystore, alias)
    tools = toolchain()
    old_certificate = require_upgrade(config, previous, tools)
    store_pw = ask('Keystore password: ')
    expected = selected_certificate(tools, key, alias, store_pw)
    check_certificate(old_certificate, expected)
    key_pw = ask('Private key password (Enter if identical): ') or store_pw
    events = []
    with assembled(config, tools, 'release', offline, timeout, events) as (work, unsigned, story):
        apk = work/'signed.apk'
        sign_package(tools, unsigned, apk, key, alias, store_pw, key_pw)
        actual = verify_output(work, apk, config['applicationId'], story, tools, 'release')
        if actual != expected:
            raise BuildError('The signed APK certificate differs from the selected certificate')
        check_output(apk, config, tools, actual)
        return publish(apk, output, config, actual, events, 'release')


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, 'Invalid options. Enter passwords at hidden prompts only.\n')


def main():
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--keystore', type=Path)
    parser.add_argument('--alias')
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    try:
        config = json.loads((args.config or choose_story()).read_text(encoding='utf-8-sig'))
        path = args.keystore or Path(input('External keystore path: ').strip().strip('"'))
        alias = args.alias or input('Release alias: ').strip()
        previous=args.previous
        if version_code(config)>1 and previous is None:
            previous=Path(input('Previous signed APK path: ').strip().strip('"'))
        result = build_release(config, ROOT/'private', path, alias, args.offline, previous=previous)
        print('Verified release APK:', result)
        print('Build report:', result.with_name('build.json'))
    except (KeyboardInterrupt, EOFError):
        print('Cancelled.')
        return 130
    except BuildError as exc:
        print('Stopped:', exc)
        return 1
    except (OSError, ValueError, subprocess.SubprocessError):
        print('Stopped. Check the story file, key location, Android tools and write access.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
