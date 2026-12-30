"""Build app/data/compare.json from curated/compare.json: the sayings people disagree about, each in every language side by side.
The texts are not typed in there. They are cut from the app's own data, and it stops if a marked word is not in them.
Copyrighted Bibles are only described and linked, never copied (see COPYRIGHT.md). Run it after build_app.py.
In curated/compare.json: "mark" holds the disputed words of each text, "cut" the first and last words of Jesus where the verse has others too,
"syce", "lae" and "sble" our own translations of the Syriac, the Latin and the SBL Greek, with * around the disputed words."""
import csv, json, re
from sayings import ROOT
load = lambda p: json.loads((ROOT / p).read_text(encoding='utf8'))
tsv = lambda p: dict(csv.reader(open(ROOT / p, encoding='utf8'), delimiter='\t', quoting=csv.QUOTE_NONE))
GRE, HEE = tsv('curated/greek_nt.en.tsv'), tsv('curated/hebrew_nt.en.tsv')
FREE = ('kjv', 'web', 'bsb', 'dra'); curly = lambda s: s.replace("'", '’')
his = lambda t: ''.join(t[1::2]) if isinstance(t, list) else t

def trim(id, key, text, cut, mark):
    """the words of Jesus only, with * around the disputed words"""
    text = re.sub(r'\s+', ' ', text).strip()
    if key in cut:
        a, z = cut[key]
        if text.count(a) != 1 or z not in text[text.index(a):]: raise SystemExit(f'compare.json: {id} {key}: cannot find where his words begin or end')
        text = text[text.index(a):text.rindex(z) + len(z)]
    if key in FREE: text = re.sub(r'^“|”$', '', text) if not re.search('“.*“', text) else text
    done = 0
    for m in mark.get(key, []):
        if m not in text[done:]: raise SystemExit(f'compare.json: {id} {key}: "{m}" is not in the text')
        i = text.index(m, done); text = f'{text[:i]}*{m}*{text[i + len(m):]}'; done = i + len(m) + 2
    return text

out = []
for x in load('curated/compare.json'):
    at = [re.fullmatch(r'(\w+) (\d+):(\d+)', r).groups() for r in x['refs']]; id, cut, mark = x['id'], x.get('cut', {}), x['mark']
    rows = [next(o for o in load(f'app/data/{b.lower()}/{c}.json') if o['v'] == int(v)) for b, c, v in at]
    tx = lambda l, n='': ' '.join(his(next(t['t'] for t in o['tx'] if t['l'] == l and n in t['n'])).strip() for o in rows)
    gre = ' '.join(''.join(re.findall('«(.*?)»', GRE[r])) for r in x['refs']); hee = ' '.join(HEE[r] for r in x['refs'])
    T = lambda l, k, original, e, by='near': {'l': l, 't': trim(id, k, original, cut, mark), 'e': curly(e), 'by': by, **({'n': x['titles'][k]} if k in x.get('titles', {}) else {})}
    texts = [T('grc', 'grc', tx('grc', 'Byzantine'), trim(id, 'gre', gre, cut, mark))]
    if 'sble' in x: texts.append(T('grc', 'sbl', tx('grc', 'SBL'), x['sble']))
    texts += [T('he', 'he', tx('he'), trim(id, 'hee', hee, cut, mark)), T('syc', 'syc', tx('syc'), x['syce']), T('la', 'la', tx('la'), x['lae'])]
    english = [[k, trim(id, k, ' '.join(his(next(t for n, t in o['en'] if n == k)).strip() for o in rows), cut, mark)] for k in FREE]
    b, c, v = at[0]; last = at[-1][2]
    out.append({**{k: x[k] for k in ('id', 'name', 'group', 'question', 'about', 'sides', 'closed', 'sources')}, **({'note': x['note']} if 'note' in x else {}),
                'ref': f'{b} {c}:{v}' + (f'-{last}' if last != v else ''), 'at': [b.lower(), int(c), int(v), int(last)], 'tx': texts, 'en': english})
assert len({x['id'] for x in out}) == len(out)
(ROOT / 'app/data/compare.json').write_text('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in out) + '\n]\n', encoding='utf8')
print(f'{len(out)} sayings compared, {sum(len(x["tx"]) + len(x["en"]) for x in out)} texts')
