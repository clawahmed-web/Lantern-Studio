"""Embed the exact Android pairing component inside the editor's author-only section."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'android/app/src/main/assets'
START, END = '// BEGIN LOCAL PAIR\n', '// END LOCAL PAIR\n'

def embed(source):
    assert source.count(START) == source.count(END) == 1
    shared = ''.join((ASSETS / name).read_text(encoding='utf-8') for name in ('link.js','pair.js'))
    # Only the editor needs the QR encoder.
    vendor = ROOT / 'pairing'
    notice = (vendor / 'LICENSE-qrcode.txt').read_text(encoding='utf-8')
    qr = (vendor / 'qrcode.js').read_text(encoding='utf-8')
    shared += ("function makePairSymbol(text){\n/*\n"+notice+"*/\n"+qr+
               "const symbol=qrcode(0,'M'); symbol.addData(text); symbol.make(); return symbol\n}\n")
    assert all(x not in shared for x in ['</script', '/*author*/', '/*/author*/', START, END])
    return source.split(START)[0] + START + shared + END + source.split(END)[1]

if __name__ == '__main__':
    studio = ROOT / 'Studio.html'
    studio.write_text(embed(studio.read_text(encoding='utf-8')), encoding='utf-8')
