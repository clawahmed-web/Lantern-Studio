"""Stage only the single-story Android player in a fresh build directory."""
from contextlib import contextmanager
import argparse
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
            or set(config) != {'format', 'applicationId'}):
        raise ValueError('Expected a LanternApp.json file exported by the editor')
    app_id = config['applicationId']
    if (not isinstance(app_id, str) or len(app_id) > 223 or '.' not in app_id
            or app_id == 'studio.lantern.reader'):
        raise ValueError('Invalid Android application ID')
    for number, part in enumerate(app_id.split('.'), 1):
        if part in RESERVED or not re.fullmatch('[a-z][a-z0-9_]*', part):
            raise ValueError(f'Invalid application ID segment {number}')


def configure(work, config):
    validate_config(config)
    gradle = work/'app/build.gradle.kts'
    text = gradle.read_text(encoding='utf-8')
    original = 'applicationId = "studio.lantern.player"'
    if text.count(original) != 1:
        raise ValueError('Unexpected Gradle template')
    value = config['applicationId']
    gradle.write_text(text.replace(original, f'applicationId = "{value}"'), encoding='utf-8')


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
        yield work


def export_template(output, *, config=None):
    """Archive only expected files. Never merge into an earlier project."""
    output.mkdir(parents=True, exist_ok=True)
    with stage_player(config=config) as work:
        fd, name = mkstemp(dir=output, prefix='LanternPlayer-', suffix='.part')
        pending = Path(name)
        try:
            with os.fdopen(fd, 'wb') as raw, ZipFile(raw,'w',ZIP_DEFLATED) as z:
                for rel in FILES:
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
    parser.add_argument('--config', type=Path, help='LanternApp.json from the editor')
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
