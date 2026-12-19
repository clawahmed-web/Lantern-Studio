#!/usr/bin/env python3
"""Patch 234: offline playback on an isolated Android emulator (not a physical phone)."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import xml.etree.ElementTree as ET

PACKAGE='org.example.lantern.phoneqa5'
ACTIVITY=PACKAGE+'/studio.lantern.player.PlayerActivity'
OUT=Path('qa-evidence')
OUT.mkdir(exist_ok=True)

def adb(*args):
    return subprocess.check_output(['adb',*args],timeout=40).decode('utf-8',errors='replace').strip()

def screen(name):
    (OUT/(name+'.png')).write_bytes(subprocess.check_output(['adb','exec-out','screencap','-p'],timeout=20))

def nodes():
    path='/sdcard/lantern-qa.xml'
    adb('shell','rm','-f',path)
    result=adb('shell','uiautomator','dump',path)
    if 'dumped to' not in result.lower():
        raise RuntimeError('UI hierarchy unavailable: '+result)
    xml=adb('shell','cat',path)
    return ET.fromstring(xml)

def find(text, name):
    # WebView may not expose an accessibility root immediately after launch.
    # Do not reuse stale dumps, and retain screenshots and logs on failure.
    deadline=time.monotonic()+100
    last=None
    while time.monotonic()<deadline:
        try:
            root=nodes()
        except (RuntimeError,subprocess.CalledProcessError,subprocess.TimeoutExpired,ET.ParseError) as exc:
            last=str(exc)
            time.sleep(2)
            continue
        for node in root.iter('node'):
            if text in (node.get('text',''),node.get('content-desc','')):
                (OUT/(name+'.xml')).write_text(ET.tostring(root,encoding='unicode'),encoding='utf-8')
                return node
        (OUT/(name+'-last.xml')).write_text(ET.tostring(root,encoding='unicode'),encoding='utf-8')
        time.sleep(2)
    screen('failure-'+name)
    raise AssertionError('Expected visible text: '+text+'; last dump error: '+str(last))

def tap(text,name):
    node=find(text,name)
    if node.get('enabled')!='true':
        for _ in range(15):
            time.sleep(1)
            node=find(text,name)
            if node.get('enabled')=='true': break
        else: raise AssertionError('Disabled control: '+text)
    coords=list(map(int,re.findall(r'\d+',node.attrib['bounds'])))
    assert len(coords)==4 and coords[0]<coords[2] and coords[1]<coords[3]
    adb('shell','input','tap',str((coords[0]+coords[2])//2),str((coords[1]+coords[3])//2))

def start():
    assert 'Status: ok' in adb('shell','am','start','-W','-n',ACTIVITY)
    time.sleep(4)
    assert adb('shell','pidof',PACKAGE)

def reopen():
    adb('shell','am','force-stop',PACKAGE)
    start()

def verify(values):
    return all(values.get(k) is True for k in ('cleanInstall','airplaneMode','bothEndings','reopened','rotation','noReader'))

def main():
    assert verify(dict.fromkeys(('cleanInstall','airplaneMode','bothEndings','reopened','rotation','noReader'),True))
    assert not verify({'cleanInstall':True})
    folder=Path('qa-output')
    reports=[json.loads((folder/f'build-v{i}.json').read_text()) for i in (1,2)]
    for i,r in enumerate(reports,1):
        assert r['applicationId']==PACKAGE and r['versionCode']==i
        assert hashlib.sha256((folder/f'lantern-v{i}.apk').read_bytes()).hexdigest()==r['sha256']
    assert reports[0]['certificate']==reports[1]['certificate']
    for package in (PACKAGE,'studio.lantern.reader'):
        assert 'package:'+package not in adb('shell','pm','list','packages',package).splitlines()
    assert 'Success' in adb('install',str(folder/'lantern-v1.apk'))
    start()
    find('إعادة البداية','native-restart')
    find('إظهار التحكم','native-controls')
    find('الشمس','initial')
    # This fixture includes a visible actor and touch movement controls, not just static choices.
    for direction in ('يمين','يسار','أعلى','أسفل'):
        find(direction,'movement-'+direction)
    screen('initial-with-movement-controls')
    tap('يمين','tap-move-right')
    time.sleep(1)
    find('الشمس','after-touch-move')
    adb('shell','cmd','connectivity','airplane-mode','enable')
    adb('shell','svc','wifi','disable')
    adb('shell','svc','data','disable')
    assert adb('shell','settings','get','global','airplane_mode_on')=='1'
    reopen()
    tap('الشمس','sun-choice')
    find('نهاية الشمس','sun-ending')
    screen('sun-ending')
    reopen()
    tap('إظهار التحكم','show-controls')
    tap('القمر','moon-choice')
    find('نهاية القمر','moon-ending')
    screen('moon-ending')
    adb('shell','settings','put','system','accelerometer_rotation','0')
    adb('shell','settings','put','system','user_rotation','1')
    # Assert an actual display rotation rather than only a changed setting.
    for _ in range(15):
        display=adb('shell','dumpsys','input')
        if re.search(r'SurfaceOrientation:\s*1\b',display) or re.search(r'orientation=1\b',display):
            break
        time.sleep(1)
    else:
        raise AssertionError('Display rotation was not confirmed')
    find('نهاية القمر','rotated-moon')
    screen('rotated-moon')
    adb('shell','input','keyevent','4')
    find('الشمس','after-back')
    tap('الشمس','before-native-restart')
    find('نهاية الشمس','before-native-restart-ending')
    tap('إعادة البداية','restart-from-ending')
    find('الشمس','after-native-restart')
    screen('after-native-restart')
    adb('shell','input','keyevent','4')
    time.sleep(2)
    start()
    find('الشمس','reopen-after-exit')
    assert 'Success' in adb('install','-r',str(folder/'lantern-v2.apk'))
    assert re.search(r'versionCode=2(?:\s|$)',adb('shell','dumpsys','package',PACKAGE))
    reopen()
    tap('الشمس','updated-choice')
    find('نهاية الشمس','updated-ending')
    screen('updated-ending')
    tap('إعادة البداية','updated-restart')
    tap('إظهار التحكم','updated-controls')
    tap('القمر','updated-moon-choice')
    find('نهاية القمر','updated-moon-ending')
    screen('updated-moon-ending')
    result=dict(nativeRestart=True,backToStart=True,cleanInstall=True,airplaneMode=True,bothEndings=True,reopened=True,rotation=True,noReader=True,
                environment='Android emulator; physical phone not verified',android=adb('shell','getprop','ro.build.version.release'),
                sdk=adb('shell','getprop','ro.build.version.sdk'))
    assert verify(result)
    (OUT/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('PASS emulator offline choices, restart, rotation, back, in-place upgrade')

if __name__=='__main__':
    try:
        main()
    except BaseException:
        for name,args in [('activity',('shell','dumpsys','activity','activities')),('logcat',('logcat','-d','-t','500')),('display',('shell','dumpsys','input'))]:
            try:
                (OUT/(name+'.txt')).write_text(adb(*args),encoding='utf-8')
            except Exception as exc:
                (OUT/(name+'.txt')).write_text(str(exc),encoding='utf-8')
        try:
            screen('failure-final')
        except Exception:
            pass
        raise
