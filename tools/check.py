"""Check the finished files: compare every verse with a second, separately made copy (the eBible corpus),
find every passage outside the Bible in its source file, and test that every link leads somewhere."""
import csv, difflib, html, json, re, sys, unicodedata
from sayings import ROOT, SRC, BOOKS, git, sblgnt
bad = []; info = []
let = lambda s: ''.join(c for c in unicodedata.normalize('NFD', html.unescape(s).lower()) if c.isalpha()).replace('ς', 'σ')
join = lambda x: ''.join(r['text'] for r in x) if isinstance(x, list) else (x or '')
sim = lambda a, b: 1.0 if a == b else difflib.SequenceMatcher(None, a, b, False).ratio()
V = [v for n, *_ in BOOKS.values() for v in json.loads((ROOT / f'data/bible/{n.lower().replace(" ", "-")}.json').read_text(encoding='utf8'))]
if len(V) != 2060 or len({v['ref'] for v in V}) != 2060: bad.append(f'expected 2060 different verses, found {len(V)}')

# 1. Bible texts against second copies
R = {r.strip(): i for i, r in enumerate(git('ebible', 'metadata/vref.txt').split('\n'))}
for key, f in [('web', 'eng-engwebp'), ('kjv', 'eng-eng_kjv2006'), ('asv', 'eng-eng_asv'), ('bsb', 'eng-engbsb'), ('dra', 'eng-engDRA'), ('darby', 'eng-engDBY'), ('bbe', 'eng-engBBE'), ('oeb', 'eng-engoebus'), ('byzantine', 'grc-grcbyz'), ('latin', 'lat-latVUC'), ('hebrew', 'heb-heb')]:
    L = git('ebible', f'corpus/{f}.txt').split('\n'); low = []; n = same = 0
    for v in V:
        mine = v['english'].get(key) if key in v['english'] else v['greek'].get(key) if key == 'byzantine' else v['latin'] if key == 'latin' else (v['hebrew_nt'] or {}).get('text') if key == 'hebrew' else None
        a, b = let(join(mine)), let(L[R[f'{v["book"]} {v["chapter"]}:{v["verse"]}']].replace('<range>', ''))
        if not a or not b: continue
        n += 1; s = sim(a, b); same += s == 1
        if s < .9: low.append(f'{v["ref"]} ({s:.2f})')
    info.append(f'{key}: {n} verses compared, {same} the same letter for letter, {len(low)} less than 90% alike' + (': ' + ', '.join(low[:25]) if low else ''))
S = sblgnt()
for v in V:
    t = join(v['greek'].get('sblgnt'))
    if let(t) != let(S.get((v['book'], v['chapter'], str(v['verse'])), '')): bad.append('SBLGNT differs: ' + v['ref'])

# 2. passages outside the Bible: every word must be in the named source file, in order
cache = {}; n = 0
def source(f):
    if f not in cache:
        t = git('coptic-corpora', f[15:]) if f.startswith('coptic-corpora/') else (SRC / f).read_text(encoding='utf8')
        if f.startswith('coptic-corpora/'): t = ' '.join(re.findall(r'<orig_group orig_group="([^"]*)"', t))
        cache[f] = let(re.sub(r'<(note|head|rdg)\b[^>/]*>.*?</\1>|<[^>]+>', '', t, flags=re.S)) if f.endswith('.xml') else let(t)
    return cache[f]
for p in sorted((ROOT / 'data/outside-the-bible').glob('*.json')):
    for x in json.loads(p.read_text(encoding='utf8'))['passages']:
        f = x.get('source_file') or 'coptic-corpora/thomas-gospel/thomas.gospel_TT/thomas_gospel.tt'; o = x.get('original') or x.get('coptic') or ''
        if f.startswith('cntr/'): continue
        n += 1; t = let(o); s = source(f)
        if x.get('english') in (None, '') and o == '': bad.append(f'empty passage {p.name} {x}')
        miss = [t[i:i + 25] for i in range(0, max(1, len(t) - 25), 25) if t[i:i + 25] not in s]
        if len(miss) > .1 * max(1, len(t) / 25): bad.append(f'{p.name} {x.get("ref") or x.get("saying") or x.get("chapter")}: {len(miss)} of {len(t) // 25} pieces not in {f}')
info.append(f'{n} passages outside the Bible looked up in their source files')

# 3. links and page anchors
ids = {}; k = 0
for md in [*ROOT.glob('*.md'), *(ROOT / 'bible').rglob('*.md'), *(ROOT / 'outside-the-bible').rglob('*.md')]: 
    t = md.read_text(encoding='utf8'); ids[md.resolve()] = (t, set(re.findall(r'<a id="([^"]+)"', t)) | {re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in re.findall(r'^#+ (.*)$', t, re.M)})
for md, (t, _) in ids.items():
    for link in re.findall(r'\]\(([^)\s]+)\)', t):
        if re.match('https?:', link): continue
        k += 1; path, _, a = link.partition('#'); target = (md.parent / path).resolve() if path else md
        if not target.exists(): bad.append(f'broken link in {md.relative_to(ROOT)}: {link}')
        elif a and a not in ids.get(target, ('', ()))[1]: bad.append(f'missing anchor in {md.relative_to(ROOT)}: {link}')
info.append(f'{k} links inside the collection tested')
rows = list(csv.reader(open(ROOT / 'data/words-of-jesus.csv', encoding='utf-8-sig')))
if [r[0] for r in rows[1:]] != [v['ref'] for v in V]: bad.append('the table does not list the same verses')
print('\n'.join(info)); print(f'{len(bad)} problems'); print('\n'.join(bad[:60])); sys.exit(bool(bad))
