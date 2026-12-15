"""Review source, merged XML and packaged permissions for the offline player only."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from xml.etree import ElementTree as ET

ANDROID = '{http://schemas.android.com/apk/res/android}'
# Local playback, packaged images and WebView assets require no Android permissions.
ALLOWED = frozenset()


def audit_manifest(path, app_id=None):
    try:
        manifest = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError('Unreadable Android manifest') from exc
    if manifest.tag != 'manifest' or manifest.find('application') is None:
        raise ValueError('Expected a complete Android manifest')
    declared = manifest.get('package')
    if app_id and declared != app_id:
        raise ValueError('Merged manifest belongs to a different application')
    permissions = set()
    for item in manifest:
        if item.tag.startswith('uses-permission'):
            name = item.get(ANDROID+'name')
            if not name:
                raise ValueError('Unnamed Android permission')
            permissions.add(name)
    unexpected = permissions-ALLOWED
    if unexpected:
        raise ValueError('Unexpected permission: '+', '.join(sorted(unexpected)))
    return declared


def find_aapt2():
    sdk = os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT')
    executable = 'aapt2.exe' if os.name == 'nt' else 'aapt2'
    if sdk and Path(sdk).is_absolute():
        candidate = Path(sdk)/'build-tools'/'35.0.0'/executable
        if candidate.is_file():
            return candidate
    found = shutil.which(executable)
    if not found:
        raise ValueError('Set ANDROID_HOME or pass --aapt2 with the SDK tool path')
    return Path(found).resolve()


def audit_apk(apk, app_id, aapt2=None):
    tool = Path(aapt2) if aapt2 else find_aapt2()
    if not tool.is_absolute() or not tool.is_file() or not Path(apk).is_file():
        raise ValueError('Check APK and absolute aapt2 paths')

    def dump(*args):
        proc = subprocess.run([str(tool),'dump',*args],stdin=subprocess.DEVNULL,
                              capture_output=True,encoding='utf-8',errors='replace',timeout=30)
        if proc.returncode or not proc.stdout.strip():
            raise ValueError('Could not inspect compiled manifest using aapt2')
        return proc.stdout

    # Do not accept an empty report, an unrecognised line or a different app.
    path = str(Path(apk).resolve())
    lines = [s.strip() for s in dump('permissions',path).splitlines() if s.strip()]
    if not lines or lines[0] != 'package: '+app_id:
        raise ValueError('Unexpected package or unreadable permission list')
    if len(lines)>1:
        raise ValueError('Unexpected APK permission or declaration: '+lines[1][:200])
    tree = dump('xmltree',path,'--file','AndroidManifest.xml')
    if not all(re.search(r'(?m)^\s*E: '+tag+r'\b',tree) for tag in ('manifest','application','activity')):
        raise ValueError('Incomplete compiled Android manifest')
    if re.search(r'(?m)^\s*E: uses-permission',tree):
        raise ValueError('Compiled manifest requests a permission')
    return app_id


def main():
    from android_template import validate_config
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True,help='LanternStory.json or LanternApp.json')
    parser.add_argument('--manifest',type=Path,help='Merged AndroidManifest.xml from the target variant')
    parser.add_argument('--apk',type=Path,help='APK built for the selected story')
    parser.add_argument('--aapt2',type=Path,help='Absolute path to Android SDK aapt2')
    args = parser.parse_args()
    if not (args.manifest or args.apk):
        parser.error('Provide --manifest or --apk')
    try:
        config = json.loads(args.config.read_text(encoding='utf-8-sig'))
        validate_config(config)
        app_id = config['applicationId']
        if args.manifest:
            audit_manifest(args.manifest,app_id)
            print('PASS merged XML',app_id,'0 permissions')
        if args.apk:
            audit_apk(args.apk,app_id,args.aapt2)
            print('PASS packaged manifest',app_id,'0 permissions')
    except (ValueError,OSError,subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
