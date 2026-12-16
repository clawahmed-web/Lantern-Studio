"""Check the signed previous APK before allowing a single-story update."""
import re
import subprocess
from pathlib import Path

MAX_VERSION = 2100000000

def version_code(config):
    value = config.get('versionCode', 1)
    if type(value) is not int or not 1 <= value <= MAX_VERSION:
        raise ValueError('Invalid Android versionCode')
    return value

def apk_identity(apk, tools):
    from android_tools import binary
    from android_build import BuildError, signer_fingerprint
    path = Path(apk).resolve(strict=True)
    if not path.is_file():
        raise BuildError('Expected a previous APK file')
    aapt2 = tools['tools'] / binary('aapt2')
    proc = subprocess.run([str(aapt2), 'dump', 'badging', str(path)],
                          stdin=subprocess.DEVNULL, capture_output=True,
                          encoding='utf-8', errors='replace', timeout=30)
    rows = re.findall(r"(?m)^package: name='([^']+)' versionCode='([0-9]+)'", proc.stdout)
    if proc.returncode or len(rows) != 1:
        raise BuildError('Could not verify APK identity and version')
    app_id, code = rows[0]
    return app_id, version_code({'versionCode':int(code)}), signer_fingerprint(path, tools)

def require_upgrade(config, previous, tools):
    from android_build import BuildError
    code = version_code(config)
    if previous is None:
        if code != 1:
            raise BuildError('Choose the previously installed signed APK for an update')
        return None
    app_id, old_code, certificate = apk_identity(previous, tools)
    if app_id != config['applicationId']:
        raise BuildError('Update belongs to a different application ID')
    if code <= old_code:
        raise BuildError('Update versionCode must be greater than the previous version')
    return certificate

def check_certificate(expected, actual):
    from android_build import BuildError
    if expected is not None and expected != actual:
        raise BuildError('Update certificate differs from the previous APK')

def check_output(apk, config, tools, certificate):
    from android_build import BuildError
    if apk_identity(apk, tools) != (config['applicationId'], version_code(config), certificate):
        raise BuildError('Built APK does not match the requested version, identity or certificate')
