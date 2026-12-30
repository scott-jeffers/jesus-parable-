"""Check the app's data: every text of the collection that is not in English must be there, letter for letter,
with an English translation that sits at the right verse, and every page the app links to must exist."""
import json, re, sys
from sayings import ROOT, BOOKS
load = lambda p: json.loads((ROOT / p).read_text(encoding='utf8'))
plain = lambda x: ''.join(r['text'] if isinstance(r, dict) else r for r in x) if isinstance(x, list) else x or ''
words = lambda s: set(re.findall('[a-z]{4,}', s.lower()))
alike = lambda a, b: len(words(a) & words(b)) / max(1, min(len(words(a)), len(words(b))))
FOREIGN = re.compile('[\u0370-\u03ff\u0590-\u05ff\u0700-\u074f\u1f00-\u1fff\u2c80-\u2cff]')
bad = []; far = []; n = 0; pages = set()

def test(where, original, texts):
    global n
    if not plain(original): return
    t = next((t for t in texts if plain(t['t']) == plain(original)), None); n += 1
    if not t: bad.append(f'{where}: text missing from the app')
    elif len(plain(t['e']).strip()) < 2 or not t.get('by'): bad.append(f'{where}: no English')
    elif FOREIGN.search(plain(t['e'])): bad.append(f'{where}: the English still has other letters in it')
    return t

for name, *_ in BOOKS.values():
    s = name.lower().replace(' ', '-'); V = load(f'data/bible/{s}.json')
    app = {(o['c'], o['v']): o for c in {v['chapter'] for v in V} for o in load(f'app/data/{s}/{c}.json')}
    if len(app) != len(V): bad.append(f'{name}: {len(app)} verses in the app, {len(V)} in data')
    near = {k: ' '.join(plain(x) for _, x in o['en']) for k, o in app.items()}
    for v in V:
        o = app[v['chapter'], v['verse']]; r = v['ref']; pages.add(f'{s}-{v["chapter"]}-{v["verse"]}')
        for k in ('byzantine', 'textus_receptus', 'sblgnt'): test(f'{r} Greek {k}', v['greek'].get(k), o['tx'])
        for k, x in (('Hebrew', (v['hebrew_nt'] or {}).get('text')), ('Syriac', v['syriac']), ('Latin', v['latin'])):
            t = test(f'{r} {k}', x, o['tx'])
            if t and 'covers' not in t:
                mine = alike(t['e'], near[v['chapter'], v['verse']]); best = max((alike(t['e'], near.get((v['chapter'], v['verse'] + d), '')) for d in (-1, 1)))
                if mine < .5 or best > mine + .1: far.append(f'{r} {k} {mine:.2f}/{best:.2f}: {t["e"][:90]}')
        for q in v.get('old_testament', []): test(f'{r} {q["ref"]}', '\n'.join(x['text'] for x in q['hebrew']), o['ot'])
for x, o in zip(load('data/bible/reported.json'), load('app/data/reported.json')): test(x['ref'], x['greek_textus_receptus'].replace('¶', ''), o['tx'])
index = load('app/data/index.json')
for w in index['works']:
    P = load(f'data/outside-the-bible/{w["id"]}.json')['passages']
    A = [o for c, _ in w['chapters'] for o in load(f'app/data/{w["id"]}/{c}.json')] if 'chapters' in w else load(f'app/data/{w["id"]}.json')
    if len(A) != len(P): bad.append(f'{w["name"]}: {len(A)} passages in the app, {len(P)} in data')
    for p, o in zip(P, A):
        k = f'{w["id"]}-{o["c"]}-{o["h"]}' if 'c' in o else f'{w["id"]}-{o["id"]}'; pages.add(k)
        test(k, p.get('original') or p.get('coptic'), o['tx'])
        if p.get('greek_papyrus'): test(k + ' papyrus', p['greek_papyrus']['greek'], o['tx'])
S = [x[0] for x in load('app/data/search.json')]
if set(S) != pages or len(S) != len(pages): bad.append('search does not list the same passages')
for t in load('app/data/topics.json'):
    for x in t['passages']:
        for b, c, a, z in [x['at'], *x.get('also', [])]:
            if not {f'{b}-{c}-{a}', f'{b}-{c}-{z}'} <= pages: bad.append(f'topic {t["name"]}: {b} {c}:{a}-{z} is not in the collection')
print(f'{n} texts that are not in English, each with its English; {len(S)} passages in search')
print(f'{len(far)} translations whose words differ a lot from the other English versions of that verse')
if '-v' in sys.argv: print('\n'.join(far))
print(f'{len(bad)} problems'); print('\n'.join(bad[:60])); sys.exit(bool(bad))
