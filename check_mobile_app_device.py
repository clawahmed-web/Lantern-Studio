"""Verify main Lantern mobile library, rather than a single-story test APK."""
from pathlib import Path
import re
import subprocess
import time
import xml.etree.ElementTree as ET
OUT=Path('mobile-evidence')
OUT.mkdir(exist_ok=True)
PKG='studio.lantern.reader'

def adb(*args):
    return subprocess.check_output(['adb',*args],timeout=40).decode('utf-8',errors='replace').strip()

def screenshot(name):
    (OUT/(name+'.png')).write_bytes(subprocess.check_output(['adb','exec-out','screencap','-p'],timeout=20))

def find(text, name):
    deadline=time.monotonic()+100
    while time.monotonic()<deadline:
        try:
            path='/sdcard/lantern-mobile.xml'
            adb('shell','rm','-f',path)
            adb('shell','uiautomator','dump',path)
            root=ET.fromstring(adb('shell','cat',path))
            (OUT/(name+'.xml')).write_text(ET.tostring(root,encoding='unicode'),encoding='utf-8')
            for n in root.iter('node'):
                if text in (n.get('text',''),n.get('content-desc','')) and n.get('enabled')=='true':
                    return n
        except (subprocess.SubprocessError,ET.ParseError):
            pass
        time.sleep(2)
    screenshot('failed-'+name)
    raise AssertionError('Missing active control: '+text)

def tap(text,name):
    n=find(text,name)
    x,y,X,Y=map(int,re.findall(r'\d+',n.attrib['bounds']))
    assert X>x and Y>y
    adb('shell','input','tap',str((x+X)//2),str((y+Y)//2))

try:
    assert 'Success' in adb('install','mobile-output/Lantern-Mobile.apk')
    adb('shell','cmd','connectivity','airplane-mode','enable')
    adb('shell','svc','wifi','disable')
    adb('shell','svc','data','disable')
    assert adb('shell','settings','get','global','airplane_mode_on')=='1'
    assert 'Status: ok' in adb('shell','am','start','-W','-n',PKG+'/.MainActivity')
    find('ابدأ الحكاية','library-play')
    find('افتح مشروعًا من الهاتف','library-import')
    find('ربط الأجهزة','library-pair')
    screenshot('main-library')
    tap('ابدأ الحكاية','open-story')
    find('› المكتبة','return-library')
    screenshot('story')
    tap('› المكتبة','back-to-library')
    find('ابدأ الحكاية','returned-library')
    screenshot('returned-library')
    print('PASS main Android app: offline library, import and pairing entry points, open story and return')
except BaseException:
    screenshot('failure')
    (OUT/'logcat.txt').write_text(adb('logcat','-d','-t','500'),encoding='utf-8')
    raise
