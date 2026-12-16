"""Build one offline story from LanternStory.json in a new, disposable Gradle project."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
from zipfile import BadZipFile, ZipFile

import android_tools
from android_upgrade import version_code, require_upgrade, check_certificate, check_output
from android_permissions import audit_apk, audit_manifest
from android_template import PLAYER, ROOT, stage_player, validate_config


class BuildError(Exception):
    """A short message safe for the local build report."""


def toolchain():
    versions=android_tools.inspect()['versions']
    expected={'platform':'35','tools':'35.0.0','gradle':'8.9'}
    missing=[k for k,v in expected.items() if versions[k]!=v]
    missing.extend(k for k in ('java','javac') if (versions[k] or '').split('.')[0]!='17')
    if missing:
        raise BuildError('Check android_tools.py: '+', '.join(missing))
    sdk=Path(os.environ.get('ANDROID_HOME') or os.environ['ANDROID_SDK_ROOT'])
    return dict(gradle=android_tools.resolve('gradle',os.environ),
                java=android_tools.resolve('java',os.environ),tools=sdk/'build-tools'/'35.0.0')


def run_job(argv, work, timeout, events):
    """Keep task names only. Never copy arbitrary build output into the report."""
    options=({'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt'
             else {'start_new_session':True})
    with tempfile.TemporaryFile() as output:
        job=subprocess.Popen(argv,cwd=work,stdin=subprocess.DEVNULL,stdout=output,
                             stderr=subprocess.STDOUT,**options)
        try:
            code=job.wait(timeout=timeout)
        except (KeyboardInterrupt,subprocess.TimeoutExpired) as exc:
            if job.poll() is None:
                if os.name=='nt':
                    subprocess.run(['taskkill','/pid',str(job.pid),'/T','/F'],
                                   capture_output=True,timeout=15)
                else:
                    try:
                        os.killpg(job.pid,signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                job.wait(timeout=15)
            if isinstance(exc,KeyboardInterrupt):
                raise
            raise BuildError('Build timed out') from None
        output.seek(0)
        for row in output:
            match=re.fullmatch(rb'> Task (:app:[a-zA-Z0-9_]{1,96})(?: [A-Z-]+)?',row.strip())
            if match and len(events)<300:
                events.append(match[1].decode('ascii'))
        if code:
            raise BuildError(f'Gradle failed (exit {code})')


def inspect_package(path, story):
    try:
        with ZipFile(path) as z:
            files=z.namelist()
            if (len(files)!=len(set(files)) or z.testzip()
                    or not {'classes.dex','AndroidManifest.xml','resources.arsc'}<=set(files)
                    or [f for f in files if f.startswith('assets/') and not f.endswith('/')]!=['assets/Story.html']
                    or z.read('assets/Story.html')!=story):
                raise BuildError('APK contents do not match the selected story')
    except BadZipFile:
        raise BuildError('Incomplete APK') from None


def signer_fingerprint(path, tools):
    proc=subprocess.run([str(tools['java']),'-jar',str(tools['tools']/'lib/apksigner.jar'),
                        'verify','--print-certs',str(path)],stdin=subprocess.DEVNULL,
                        capture_output=True,encoding='utf-8',errors='replace',timeout=60)
    matches=re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([a-fA-F0-9]{64})\s*$',
                       proc.stdout,re.M)
    if proc.returncode or len(matches)!=1:
        raise BuildError('APK signature verification failed')
    return matches[0].lower()


def verify_output(work, apk, app_id, story, tools, variant):
    # The merged XML and the compiled APK must both satisfy the offline permission policy.
    intermediates=work/'app/build/intermediates'
    manifests=list((intermediates/'merged_manifests'/variant).glob('*/AndroidManifest.xml'))
    if len(manifests)!=1:
        raise BuildError('Expected one merged manifest for the build variant')
    audit_manifest(manifests[0],app_id)
    audit_apk(apk,app_id,tools['tools']/android_tools.binary('aapt2'))
    inspect_package(apk,story)
    return signer_fingerprint(apk,tools)


@contextmanager
def assembled(config, tools, variant, offline, timeout, events):
    with stage_player(config=config) as work:
        story=(work/PLAYER).read_bytes()
        target=work/'app/build/outputs/apk'/variant
        if target.exists():
            raise BuildError('Build directory must start empty')
        task=':app:assemble'+variant.capitalize()
        argv=[str(tools['gradle']),task,'--console=plain','--no-daemon','--no-build-cache']
        if offline:
            argv.append('--offline')
        run_job(argv,work,timeout,events)
        results=list(target.glob('*.apk'))
        if len(results)!=1 or not results[0].is_file() or results[0].resolve()!=results[0]:
            raise BuildError('Expected exactly one new APK')
        yield work,results[0],story


def publish(apk, output, config, certificate, events, variant):
    output.mkdir(parents=True,exist_ok=True)
    name=f'Lantern-{variant}.apk'
    with tempfile.TemporaryDirectory(prefix='.preparing-',dir=output) as temp:
        stage=Path(temp)/'result'
        stage.mkdir()
        shutil.copyfile(apk,stage/name)
        digest=sha256((stage/name).read_bytes()).hexdigest()
        report={'format':'LanternBuild/1','variant':variant,'applicationId':config['applicationId'],
                'sha256':digest,'certificate':certificate,'apk':name,'tasks':events,
                'versionCode':version_code(config)}
        (stage/'build.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        destination=output/('Lantern-'+variant+'-'+Path(temp).name.split('-',1)[1])
        if destination.exists():
            raise BuildError('Choose a fresh output folder')
        stage.rename(destination)
    return destination/name


def build_debug(config, output, offline=False, timeout=1200, *, previous=None):
    validate_config(config)
    if 'story' not in config:
        raise ValueError('Download the complete story for Android first')
    tools=toolchain()
    expected=require_upgrade(config,previous,tools)
    events=[]
    with assembled(config,tools,'debug',offline,timeout,events) as (work,apk,story):
        cert=verify_output(work,apk,config['applicationId'],story,tools,'debug')
        check_certificate(expected,cert)
        check_output(apk,config,tools,cert)
        return publish(apk,output,config,cert,events,'debug')


def choose_story():
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        raise BuildError('Use --config with the path to LanternStory.json') from None
    try:
        window=tk.Tk()
        window.withdraw()
        path=filedialog.askopenfilename(title='LanternStory.json',filetypes=[('JSON','*.json')])
        window.destroy()
    except tk.TclError:
        raise BuildError('Use --config with the path to LanternStory.json') from None
    if not path:
        raise KeyboardInterrupt
    return Path(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,help='LanternStory.json from the editor')
    parser.add_argument('--previous',type=Path,help='Previously installed signed APK for an update')
    parser.add_argument('--offline',action='store_true',help='Use already cached Gradle dependencies')
    parser.add_argument('--timeout',type=int,default=1200,help='Build time limit in seconds')
    args=parser.parse_args()
    if args.timeout<1:
        parser.error('Use a positive timeout')
    try:
        recipe=args.config or choose_story()
        config=json.loads(recipe.read_text(encoding='utf-8-sig'))
        print('Building a test APK. Press Ctrl+C to cancel.',flush=True)
        previous=args.previous
        if version_code(config)>1 and previous is None:
            previous=Path(input('Previous signed APK path: ').strip().strip('"'))
        result=build_debug(config,ROOT/'private',args.offline,args.timeout,previous=previous)
        print('Verified test APK:',result)
        print('Build report:',result.with_name('build.json'))
    except KeyboardInterrupt:
        print('Cancelled.')
        return 130
    except BuildError as exc:
        print('Stopped:',exc)
        return 1
    except (OSError, ValueError, subprocess.SubprocessError):
        print('Stopped. Check the story file, Android tools and write access.')
        return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
