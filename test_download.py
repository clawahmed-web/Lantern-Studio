from pathlib import Path
from tempfile import TemporaryDirectory

def read_download(download):
    with TemporaryDirectory(prefix='lantern-download-') as folder:
        path=Path(folder)/'download'
        download.save_as(str(path))
        return path.read_bytes()
