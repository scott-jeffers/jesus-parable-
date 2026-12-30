"""Build app/data/nt/: the whole New Testament, chapter by chapter, in Greek, Hebrew and English. Run it after build_app.py.
In curated/greek_nt.en.tsv the marks « and » stand around words of Jesus; the other marks come from data/bible."""
import csv, json, re, shutil
from sayings import ROOT, NT, BOOKS, git, usfx, byzantine, squash
OUT = ROOT / 'app/data/nt'; shutil.rmtree(OUT, ignore_errors=True)
slug = lambda s: s.lower().replace(' ', '-')
tsv = lambda p: dict(csv.reader(open(ROOT / p, encoding='utf8'), delimiter='\t', quoting=csv.QUOTE_NONE))
GRE, HEE, NOTES = tsv('curated/greek_nt.en.tsv'), tsv('curated/hebrew_nt.en.tsv'), tsv('curated/nt_notes.tsv')
WEB, BSB = ({k: squash(''.join(t for _, t in x)) for k, x in usfx(f, NT)[0].items()} for f in ('eng-web.usfx.xml', 'eng-bsb.usfx.xml'))
GRC = byzantine(NT); HEB = {}; COVERS = {}
for r, x in zip(git('ebible', 'metadata/vref.txt').split('\n'), git('ebible', 'corpus/heb-heb.txt').split('\n')):
    if r[:3] not in NT or not x.strip(): continue
    b, c, v = re.fullmatch(r'(\w+) (\d+):(\d+)', r).groups(); k = (b, int(c), v)
    x = squash(re.sub(r'\][\d\- ]+\[|\[ \([^)]*\)|\]$', '', x))       # verse numbers that the source file put in the text
    if x == '׃':                                                      # joined to the verse before
        p = (b, int(c), str(int(v) - 1)); HEB[k] = HEB[p]; COVERS[k] = COVERS[p] = f'{p[1]}:{p[2]}-{v}'
    else: HEB[k] = x
# the same words under other numbers
BSB[('MAT', 23, '14')], BSB[('MAT', 23, '13')] = BSB[('MAT', 23, '13')], ''
BSB[('PHP', 1, '16')], BSB[('PHP', 1, '17')] = BSB[('PHP', 1, '17')], BSB[('PHP', 1, '16')]
MOVED = {('ROM', 16, str(v)): ('ROM', 14, str(v - 1)) for v in (25, 26, 27)}
for a, b in MOVED.items():
    for T in (BSB, HEB): T[b] = T.pop(a)
    HEE[f'Romans 14:{b[2]}'] = HEE.pop(f'Romans 16:{a[2]}')

def runs(x):
    """[not Jesus, Jesus, not Jesus, ...], or plain text where he does not speak"""
    if isinstance(x, str): x = re.split('[«»]', x)
    else:
        out = ['']
        for r in x or []:
            if bool(r['jesus']) != (len(out) % 2 == 0): out.append('')
            out[-1] += r['text']
        x = out
    x = [t for t in x]
    while len(x) > 1 and not x[-1].strip(): x.pop()
    return x if len(x) > 1 else x[0]

books = []; search = []; total = 0; missing = []
for code, (name, *_) in NT.items():
    J = {(v['chapter'], v['verse']): v for v in json.loads((ROOT / f'data/bible/{slug(name)}.json').read_text(encoding='utf8'))} if code in BOOKS else {}
    chapters = {}; keys = {(c, int(v)) for T in (GRC, HEB, WEB, BSB) for (b, c, v), x in T.items() if b == code and x}
    for c, v in sorted(keys):
        k, r, j = (code, c, str(v)), f'{name} {c}:{v}', J.get((c, v)); o = {'c': c, 'v': v}
        if j:
            o['j'] = 1
            if j['all_jesus']: o['all'] = 1
        if GRC.get(k): o['grc'] = runs(j['greek']['byzantine']) if j else GRC[k]; o['gre'] = runs(GRE.get(r, ''))
        if j and j['hebrew_nt']: o['he'] = j['hebrew_nt']['text']
        elif HEB.get(k): o['he'] = HEB[k]
        if 'he' in o: o['hee'] = HEE.get(r, '')
        if k in COVERS: o['covers'] = COVERS[k]
        if WEB.get(k): o['web'] = runs(j['english']['web']) if j else WEB[k]
        if BSB.get(k): o['bsb'] = BSB[k]
        if r in NOTES: o['note'] = NOTES[r]
        elif 'bsb' not in o: o['note'] = 'The Berean Standard Bible leaves this verse out, because the Greek it follows does not have it.'
        for e in ('gre', 'hee'):
            if e in o: o[e] = [t.replace("'", '’') for t in o[e]] if isinstance(o[e], list) else o[e].replace("'", '’')
        missing += [f'{r} {a}' for a, e in (('grc', 'gre'), ('he', 'hee')) if a in o and not ''.join(o[e]).strip()]
        chapters.setdefault(c, []).append(o); total += 1
        search.append([f'nt/{slug(name)}/{c}/{v}', r, ''.join(o.get('web') or o.get('hee')).strip()])
    for c, rows in chapters.items():
        p = OUT / slug(name) / f'{c}.json'; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('[\n' + ',\n'.join(json.dumps(o, ensure_ascii=False, separators=(',', ':')) for o in rows) + '\n]\n', encoding='utf8')
    books.append({'id': slug(name), 'name': name, 'chapters': [len(x) for x in chapters.values()]})
    assert list(chapters) == list(range(1, len(chapters) + 1))
if missing: raise SystemExit('No English for:\n' + '\n'.join(missing))
save = lambda n, rows: (OUT / n).write_text('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n]\n', encoding='utf8')
save('index.json', books); save('search.json', search)
print(f'{total} verses, {sum(len(b["chapters"]) for b in books)} chapters; {sum(f.stat().st_size for f in OUT.rglob("*.json")) / 1e6:.1f} MB')
