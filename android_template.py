"""Stage only the single-story Android player in a fresh build directory."""
from contextlib import contextmanager
from android_permissions import audit_manifest
import argparse
from android_upgrade import version_code
import base64
import io
import json
import re
import os
from pathlib import Path
from tempfile import TemporaryDirectory, mkstemp
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / 'android' / 'standalone'
PLAYER = 'app/src/main/assets/Story.html'
FILES = ('settings.gradle.kts', 'build.gradle.kts', 'app/build.gradle.kts',
         'app/src/main/AndroidManifest.xml', PLAYER,
         'app/src/main/java/studio/lantern/player/PlayerActivity.kt')


RESERVED = set('abstract actual as assert boolean break byte case catch char class const continue default do double else enum extends false final finally float for fun goto if implements import in instanceof int interface is long native new null object package private protected public return short static strictfp super switch synchronized this throw throws transient true try typealias typeof val var void volatile when while'.split())


def validate_config(config):
    if (not isinstance(config, dict) or config.get('format') != 'LanternAndroid/1'
            or 'applicationId' not in config or set(config) - {'format', 'applicationId', 'label', 'icon', 'story', 'versionCode'}):
        raise ValueError('Expected a LanternStory.json or LanternApp.json file exported by the editor')
    version_code(config)
    if 'label' in config:
        label = config['label']
        if (not isinstance(label, str) or not label or label.strip()!=label
                or len(label.encode('utf-16-le', 'surrogatepass'))>120
                or re.search(r'[\x00-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]',label)):
            raise ValueError('Invalid Android app name')
    app_id = config['applicationId']
    if (not isinstance(app_id, str) or len(app_id) > 223 or '.' not in app_id
            or app_id == 'studio.lantern.reader'):
        raise ValueError('Invalid Android application ID')
    for number, part in enumerate(app_id.split('.'), 1):
        if part in RESERVED or not re.fullmatch('[a-z][a-z0-9_]*', part):
            raise ValueError(f'Invalid application ID segment {number}')


DENSITIES = {'mdpi':48,'hdpi':72,'xhdpi':96,'xxhdpi':144,'xxxhdpi':192}
ICON_PREFIX = 'data:image/png;base64,'


def icon_image(value):
    try:
        from PIL import Image
    except ImportError:
        raise ValueError('Install Pillow to generate launcher icons: python -m pip install Pillow') from None
    if not isinstance(value,str) or not value.startswith(ICON_PREFIX) or len(value)>1600000:
        raise ValueError('Expected a 512px PNG from the editor')
    try:
        raw = base64.b64decode(value[len(ICON_PREFIX):], validate=True)
        with Image.open(io.BytesIO(raw), formats=['PNG']) as image:
            if image.size != (512,512):
                raise ValueError('Unexpected icon dimensions')
            return image.convert('RGBA')
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Invalid launcher icon') from exc


def write_brand(work, config):
    from xml.sax.saxutils import escape
    root = work/'app/src/main'
    manifest = root/'AndroidManifest.xml'
    template = manifest.read_text(encoding='utf-8')
    label = config.get('label')
    attributes = 'android:label="فانوس"'
    if label:
        value = label.replace('\\', '\\\\').replace('"', '\\"').replace("'", "\\'")
        strings = root/'res/values/strings.xml'
        strings.parent.mkdir(parents=True,exist_ok=True)
        strings.write_text('<resources><string name="app_name" formatted="false">"'+
                           escape(value)+'"</string></resources>\n',encoding='utf-8')
        attributes = 'android:label="@string/app_name"'
    if 'icon' in config:
        image = icon_image(config['icon'])
        from PIL import Image
        for density,size in DENSITIES.items():
            dest = root/'res'/('mipmap-'+density)/'lantern_player.png'
            dest.parent.mkdir(parents=True, exist_ok=True)
            image.resize((size,size),Image.Resampling.LANCZOS).save(dest, format='PNG')
        attributes += ' android:icon="@mipmap/lantern_player"'
    if 'android:label="فانوس"' not in template:
        raise ValueError('Unexpected Android manifest')
    manifest.write_text(template.replace('android:label="فانوس"',attributes),encoding='utf-8')


def output_files(config):
    yield from FILES
    if config and config.get('label'):
        yield 'app/src/main/res/values/strings.xml'
    if config and 'icon' in config:
        for density in DENSITIES:
            yield f'app/src/main/res/mipmap-{density}/lantern_player.png'


def validate_story(story):
    """Accept a v3 audience payload, never a source project or supplied HTML."""
    allowed = {'name','scenes','schemaVersion','gameResults','findEndings','manualOnly'}
    if (not isinstance(story, dict) or set(story) - allowed or story.get('schemaVersion') != 3
            or not isinstance(story.get('name'),str) or not isinstance(story.get('scenes'),list)
            or not story['scenes']):
        raise ValueError('Expected a version 3 audience story')
    ids = set()
    for scene in story['scenes']:
        key = scene.get('sceneId') if isinstance(scene,dict) else None
        if not isinstance(key,str) or not re.fullmatch('[a-zA-Z0-9_-]{1,80}',key) or key in ids:
            raise ValueError('Invalid or duplicate scene ID')
        ids.add(key)
    for scene in story['scenes']:
        choices=scene.get('choices')
        if not isinstance(choices,list):
            raise ValueError('Missing decisions')
        for choice in choices:
            if (not isinstance(choice,list) or len(choice) not in (3,5)
                    or any(not isinstance(target,str) or target not in ids for target in choice[2::2])):
                raise ValueError('Missing destination')
        for key in ('sound','music','bg','hero'):
            value=scene.get(key,'')
            prefix='data:audio/' if key in ('sound','music') else 'data:image/'
            if not isinstance(value,str) or (value and not value.startswith(prefix)):
                raise ValueError('Missing embedded scene media')
        if 'cutSource' in scene:
            raise ValueError('Unexpected author media')
        for group in ('cast','layers'):
            items=scene.get(group) or []
            if not isinstance(items,list):
                raise ValueError('Invalid media list')
            for item in items:
                if (not isinstance(item,dict) or 'cutSource' in item or not isinstance(item.get('src'),str)
                        or not item['src'].startswith('data:image/')):
                    raise ValueError('Missing image in story')


def write_story(work, story):
    from build_story import audience_source
    validate_story(story)
    source = audience_source((ROOT/'Studio.html').read_text(encoding='utf-8'))
    marker = '<script type="application/json" id="payload">'
    if source.count(marker+'null</script>') != 1:
        raise ValueError('Unexpected player source')
    data = json.dumps(story,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    data = re.sub(r'[<>&\u2028\u2029]',lambda m:f'\\u{ord(m[0]):04x}',data)
    html = source.replace(marker+'null</script>',marker+data+'</script>')
    (work/PLAYER).write_bytes(html.encode('utf-8'))


def configure(work, config):
    validate_config(config)
    write_brand(work, config)
    if 'story' in config:
        write_story(work, config['story'])
    gradle = work/'app/build.gradle.kts'
    text = gradle.read_text(encoding='utf-8')
    original = 'applicationId = "studio.lantern.player"'
    if text.count(original) != 1:
        raise ValueError('Unexpected Gradle template')
    value = config['applicationId']
    if text.count('versionCode = 1') != 1:
        raise ValueError('Unexpected Gradle version template')
    text = text.replace(original, f'applicationId = "{value}"')
    gradle.write_text(text.replace('versionCode = 1', f'versionCode = {version_code(config)}'), encoding='utf-8')


@contextmanager
def stage_player(source=TEMPLATE, *, config=None):
    """Give each build its own clean directory and remove it even after cancellation."""
    if source.is_symlink() or source.resolve() != source.absolute():
        raise ValueError('Use the original template folder')
    with TemporaryDirectory(prefix='LanternPlayer-') as temp:
        work = Path(temp)
        for name in FILES:
            item = source / name
            if item.resolve(strict=True) != item or not item.is_file() or item.stat().st_nlink != 1:
                raise ValueError('Expected an ordinary template file: ' + name)
            dest = work / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(item.read_bytes())
        if config is not None:
            configure(work, config)
        audit_manifest(work/'app/src/main/AndroidManifest.xml')
        yield work


def export_template(output, *, config=None):
    """Archive only expected files. Never merge into an earlier project."""
    output.mkdir(parents=True, exist_ok=True)
    with stage_player(config=config) as work:
        fd, name = mkstemp(dir=output, prefix='LanternPlayer-', suffix='.part')
        pending = Path(name)
        try:
            with os.fdopen(fd, 'wb') as raw, ZipFile(raw,'w',ZIP_DEFLATED) as z:
                for rel in output_files(config):
                    z.write(work/rel, 'LanternPlayer/'+rel)
            with ZipFile(pending) as z:
                if z.testzip() is not None:
                    raise ValueError('Incomplete template archive')
            final = pending.with_suffix('.zip')
            if final.exists():
                raise FileExistsError('Output already exists')
            pending.rename(final)
            return final
        finally:
            pending.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, help='LanternStory.json or LanternApp.json from the editor')
    args = parser.parse_args()
    try:
        config = None
        if args.config:
            config = json.loads(args.config.read_text(encoding='utf-8-sig'))
            validate_config(config)
        result = export_template(ROOT/'private', config=config)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print('Android project in private:', result.name)
