"""Build a tested, portable baseline using only the reviewed inputs below."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, tempfile, zipfile

ROOT=Path(__file__).resolve().parent
VERSION='104'
CHECKS=('format','text','player','render','framing','quality','science','room','offline')
TESTS=tuple('check_'+name+'.py' for name in CHECKS)
STAGE=tuple('stage/'+name for name in (
    'package.json','build.cjs','stage.js','quality.js','theater.js','interior.js','london.js',
    'places.js','model.js','reef.js','THREE-LICENSE.txt','ESBUILD-LICENSE.txt'))
INPUTS=('Studio.html','Story.html','Tutorial.pdf','README.txt','Lantern.exe','Launcher.c',
        'Worlds.json','Robot.obj','Theatre.png','print_guide.py','build_story.py','release.py',
        'check_release.py')+TESTS+STAGE
LAUNCHER='514f763aca0b0cc3f5ed44f48fead3c2e02411e2019df5c021501b01d6195a8e'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def snapshot(folder):
    result={}
    for name in INPUTS:
        path=folder/name
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError('Missing or invalid input '+name)
        result[name]=digest(path.read_bytes())
    if result['Lantern.exe']!=LAUNCHER:
        raise ValueError('Unexpected launcher')
    return result

def run_tests():
    if not __debug__:
        raise RuntimeError('Re-enable assertions')
    for filename in TESTS:
        result=subprocess.run([sys.executable,'-B','-u',filename],cwd=ROOT,
                              stdout=subprocess.PIPE,text=True,timeout=300,check=True)
        print(result.stdout.strip(),flush=True)
        if not any(line.startswith('PASS') for line in result.stdout.splitlines()):
            raise RuntimeError('No test result from '+filename)

def package(out,hashes):
    manifest={'version':VERSION,'passed':list(TESTS),'sha256':hashes}
    with zipfile.ZipFile(out,'w') as z:
        for name in sorted((*INPUTS,'manifest.json')):
            data=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode() if name=='manifest.json' else (ROOT/name).read_bytes()
            info=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
            info.external_attr=0o100644 << 16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)

def main():
    os.chdir(ROOT)
    before=snapshot(ROOT)
    name='Lantern-'+VERSION+'.zip'
    if Path(name).exists():
        with zipfile.ZipFile(name) as archive:
            if json.loads(archive.read('manifest.json'))['sha256']!=before:
                raise ValueError('This version is already packaged. Use the matching source or a new version.')
    run_tests()
    if before!=snapshot(ROOT):
        raise ValueError('Files changed during checks')
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        temp=Path(folder)/name
        package(temp,before)
        subprocess.run([sys.executable,'-B','check_release.py',str(temp)],check=True,timeout=120)
        if before!=snapshot(ROOT):
            raise ValueError('Files changed before release')
        temp.replace(ROOT/name)
    print('PASS',name,digest((ROOT/name).read_bytes()))

if __name__=='__main__':
    main()
