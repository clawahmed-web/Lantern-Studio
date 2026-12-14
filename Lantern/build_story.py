"""Rebuild the standalone player from Studio while preserving the exact public story."""
from pathlib import Path
import re
import json

def audience_source(source):
    for start,end in [('/*author*/','/*/author*/'),('<!--author-->','<!--/author-->')]:
        assert source.count(start)==source.count(end)>0
        source=re.sub(re.escape(start)+'.*?'+re.escape(end),'',source,flags=re.S)
        assert start not in source and end not in source
    return source

def payload(text):
    return re.search('id="payload">(.*?)</script>',text,re.S)[1]

def build():
    dest=Path('Story.html')
    original=payload(dest.read_text())
    if '<' in original or not isinstance(json.loads(original),dict):
        raise ValueError('Invalid embedded story. The original file was left untouched.')
    source=audience_source(Path('Studio.html').read_text())
    assert source.count('id="payload">null')==1
    updated=source.replace('id="payload">null','id="payload">'+original)
    assert payload(updated)==original
    dest.write_text(updated)
if __name__=='__main__':
    build()
