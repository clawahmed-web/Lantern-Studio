"""Embed the exact Android pairing component inside the editor's author-only section."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'android/app/src/main/assets'
START, END = '// BEGIN LOCAL PAIR\n', '// END LOCAL PAIR\n'

def embed(source):
    assert source.count(START) == source.count(END) == 1
    shared = (ASSETS / 'pair.js').read_text(encoding='utf-8')
    assert all(x not in shared for x in ['</script', '/*author*/', '/*/author*/', START, END])
    return source.split(START)[0] + START + shared + END + source.split(END)[1]

if __name__ == '__main__':
    studio = ROOT / 'Studio.html'
    studio.write_text(embed(studio.read_text(encoding='utf-8')), encoding='utf-8')
