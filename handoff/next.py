"""Read the execution log, independent of the order of legacy design examples."""
from collections import Counter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
ORDER = (*range(1, 105), *range(125, 165), *range(205, 261),
         *range(175, 185), *range(165, 175), *range(105, 125), *range(185, 205))


def remaining(text):
    headings = re.findall(r'^## ([0-9]{3})\b', text, re.M)
    invalid = [v for v, k in Counter(headings).items() if k != 1 or int(v) not in ORDER]
    if invalid:
        raise ValueError('Duplicate or out of range: ' + ', '.join(invalid))
    done = set(map(int, headings))
    return [n for n in ORDER if n not in done]


def check():
    if sorted(ORDER) != list(range(1, 261)):
        raise ValueError('Invalid execution order')
    for n in ORDER[164:]:
        page = ROOT / 'handoff' / f'{n:03}.md'
        body = page.read_text(encoding='utf-8')
        if re.findall(r'^(\d+)\. ', body, re.M) != list(map(str, range(1, 21))):
            raise ValueError(f'Check steps for {n}')
        if not body.startswith(f'# {n} ') or '```js' not in body:
            raise ValueError(f'Check title and code for {n}')
    print('Plan OK: 260 unique slots, 96 implementation briefs, 1920 steps')


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        check()
    elif sys.argv[1:]:
        sys.exit('Usage: python handoff/next.py [--check]')
    todo = remaining((ROOT / 'PATCHES.md').read_text(encoding='utf-8'))
    print(f'Recorded: {260 - len(todo)}/260 | Remaining: {len(todo)}')
    if todo:
        name = f'handoff/{todo[0]:03}.md'
        print('Next:', f'{todo[0]:03}', name if (ROOT/name).is_file() else 'Review PATCHES.md')
    else:
        print('No gaps in the log. Verify pending checks, devices and integration before closure.')
