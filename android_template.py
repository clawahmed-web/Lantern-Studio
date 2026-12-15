"""Stage only the single-story Android player in a fresh build directory."""
from contextlib import contextmanager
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


@contextmanager
def stage_player(source=TEMPLATE):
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
        yield work


def export_template(output):
    """Archive only expected files. Never merge into an earlier project."""
    output.mkdir(parents=True, exist_ok=True)
    with stage_player() as work:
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
    print('Clean Android project in private:', export_template(ROOT/'private').name)
