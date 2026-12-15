"""Check the local Android toolchain. No installation, project input or network service."""
from pathlib import Path
import json
import os
import re
import subprocess
import tempfile
from zipfile import BadZipFile, ZipFile

WINDOWS = os.name == 'nt'
TOOLS = [('java', '-version', r'version "([0-9.]+)'),
         ('javac', '-version', r'\bjavac ([0-9.]+)'),
         ('gradle', '--version', r'(?m)^Gradle ([0-9.]+)\s*$')]


def binary(name):
    if WINDOWS:
        return name + ('.bat' if name in ('gradle', 'd8', 'apksigner') else '.exe')
    return name


def resolve(name, env):
    home = env.get('GRADLE_HOME' if name == 'gradle' else 'JAVA_HOME')
    if home:
        root = Path(home)
        return root / 'bin' / binary(name) if root.is_absolute() else None
    # Only search explicit absolute PATH entries, never the project directory.
    for directory in env.get('PATH', '').split(os.pathsep):
        path = Path(directory) / binary(name)
        if path.is_absolute() and path.is_file():
            return path
    return None


def version(path, flag, pattern, env):
    if not path or not path.is_file():
        return None
    try:
        with tempfile.TemporaryDirectory() as work:
            p = subprocess.run([str(path), flag], cwd=work, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=15, encoding='utf-8', errors='replace')
        match = re.search(pattern, p.stdout) if p.returncode == 0 else None
        if match and re.fullmatch(r'\d{1,4}(\.\d{1,4}){0,4}', match[1]):
            return match[1]
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    return None


def installed_sdk(root):
    result = {'platform': None, 'tools': None}
    if not root or not Path(root).is_absolute():
        return result
    sdk = Path(root)
    platform = sdk / 'platforms' / 'android-35'
    tools = sdk / 'build-tools' / '35.0.0'
    try:
        with ZipFile(platform / 'android.jar') as jar:
            if jar.getinfo('android/app/Activity.class').file_size > 0:
                result['platform'] = '35'
    except (OSError, KeyError, BadZipFile):
        pass
    try:
        rev = (tools / 'source.properties').read_text(encoding='utf-8')
        required = [binary(tool) for tool in ('aapt2', 'zipalign', 'apksigner', 'd8')]
        required += ['lib/apksigner.jar', 'lib/d8.jar']
        if re.search(r'(?m)^Pkg\.Revision\s*=\s*35\.0\.0\s*$', rev) and all(
                (tools / f).is_file() and (tools / f).stat().st_size > 0 for f in required):
            result['tools'] = '35.0.0'
    except (OSError, UnicodeError):
        pass
    return result


def inspect(env=None):
    env = dict(os.environ if env is None else env)
    found = {name: version(resolve(name, env), flag, pattern, env) for name, flag, pattern in TOOLS}
    found.update(installed_sdk(env.get('ANDROID_HOME') or env.get('ANDROID_SDK_ROOT')))
    return {'format': 'LanternTools/1', 'versions': found}


def write_report(report, folder):
    folder.mkdir(parents=True, exist_ok=True)
    # A new file on each run keeps a previous result from masquerading as a fresh scan.
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=folder,
                                     prefix='android-tools-', suffix='.json', delete=False) as out:
        json.dump(report, out, indent=2)
    return Path(out.name)


if __name__ == '__main__':
    report = inspect()
    saved = write_report(report, Path(__file__).resolve().parent / 'private')
    print('Open in Lantern > Android tools:', saved.name)
    for key, value in report['versions'].items():
        print(key, value or 'missing or unverified')
