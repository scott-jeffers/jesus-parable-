"""Build app/data/topics.json from curated/topics.txt. It stops if a passage has no verse of Jesus in the collection."""
import json, re
from sayings import ROOT
index = json.loads((ROOT / 'app/data/index.json').read_text(encoding='utf8'))
HAVE = {b['name']: (b['id'], {c: v for c, v in b['chapters']}) for b in index['books']}

def passage(ref):
    """[book id, chapter, first verse, last verse], narrowed to the verses the collection holds"""
    m = re.fullmatch(r'(.+) (\d+):(\d+)(?:-(\d+))?', ref)
    if not m or m[1] not in HAVE: raise SystemExit(f'topics.txt: cannot read "{ref}"')
    book, c, a = HAVE[m[1]], int(m[2]), int(m[3]); b = int(m[4] or a)
    got = [v for v in book[1].get(c, []) if a <= v <= b]
    if not got: raise SystemExit(f'topics.txt: Jesus does not speak in {ref}')
    return [book[0], c, got[0], got[-1]]

topics = []
for line in (ROOT / 'curated/topics.txt').read_text(encoding='utf8').splitlines():
    if line.startswith('## '):
        id, name, group, about = line[3:].split(' | ')
        topics.append({'id': id, 'name': name.lstrip('*'), 'group': group, 'about': about, **({'top': 1} if name[0] == '*' else {}), 'passages': []})
    elif line and line[0] != '#':
        title, refs = line.split(' || '); first, *others = [passage(r) for r in refs.split('; ')]
        topics[-1]['passages'].append({'t': title, 'at': first, **({'also': others} if others else {})})
assert len({t['id'] for t in topics}) == len(topics)
(ROOT / 'app/data/topics.json').write_text('[\n' + ',\n'.join(json.dumps(t, ensure_ascii=False, separators=(',', ':')) for t in topics) + '\n]\n', encoding='utf8')
print(f'{len(topics)} topics, {sum(len(t["passages"]) for t in topics)} passages')
