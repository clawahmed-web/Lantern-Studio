#!/usr/bin/env bash
set -euo pipefail
pkg=org.example.lantern.upgrade
activity="$pkg/studio.lantern.player.PlayerActivity"
python -B - <<'PY'
import hashlib,json
from pathlib import Path
for version in (1,2):
    folder=Path('qa-output')
    report=json.loads((folder/f'build-v{version}.json').read_text())
    assert report['applicationId']=='org.example.lantern.upgrade'
    assert report['versionCode']==version
    assert hashlib.sha256((folder/f'lantern-v{version}.apk').read_bytes()).hexdigest()==report['sha256']
    if version==1:
        cert=report['certificate']
    else:
        assert report['certificate']==cert
PY
adb shell getprop ro.build.version.release
if adb shell pm list packages "$pkg" | tr -d '\r' | grep -Fx "package:$pkg"; then
    echo 'Expected clean emulator, package already installed' >&2
    exit 1
fi
adb install qa-output/lantern-v1.apk
adb shell dumpsys package "$pkg" > /tmp/lantern-before.txt
grep -E 'versionCode=1( |$)' /tmp/lantern-before.txt
before=$(grep -m1 firstInstallTime /tmp/lantern-before.txt | tr -d '\r')
test -n "$before"
adb shell am start -W -n "$activity" | tee /tmp/lantern-start.txt
grep -q 'Status: ok' /tmp/lantern-start.txt
adb shell pidof "$pkg"
adb install -r qa-output/lantern-v2.apk
adb shell dumpsys package "$pkg" > /tmp/lantern-after.txt
grep -E 'versionCode=2( |$)' /tmp/lantern-after.txt
after=$(grep -m1 firstInstallTime /tmp/lantern-after.txt | tr -d '\r')
test "$before" = "$after"
adb shell am start -W -n "$activity" | tee /tmp/lantern-start.txt
grep -q 'Status: ok' /tmp/lantern-start.txt
adb shell pidof "$pkg"
mkdir -p qa-evidence
cp /tmp/lantern-before.txt /tmp/lantern-after.txt qa-evidence/
adb exec-out screencap -p > qa-evidence/emulator-v2.png
echo 'PASS Android 35 emulator: clean install, same signed package upgrade, retained first install time and launch'
