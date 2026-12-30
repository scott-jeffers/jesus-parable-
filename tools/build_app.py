"""Build app/data/: the collection in the small form the app loads. Every text that is not in English is paired
with an English translation of that same text, and the build stops if one is missing."""
import csv, html, json, re, shutil
from sayings import ROOT, BOOKS, git
OUT = ROOT / 'app/data'; shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
slug = lambda s: s.lower().replace(' ', '-')
load = lambda p: json.loads((ROOT / p).read_text(encoding='utf8'))
tsv = lambda p: dict(csv.reader(open(ROOT / p, encoding='utf8'), delimiter='\t', quoting=csv.QUOTE_NONE))
missing = []

def save(name, rows):
    """One record per line, so that changes are easy to read."""
    d = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    (OUT / name).write_text('[\n' + ',\n'.join(d(r) for r in rows) + '\n]\n' if isinstance(rows, list) else d(rows) + '\n', encoding='utf8')

def save_chapters(name, rows):
    """One small file per chapter, so that a phone loads only what it shows."""
    (OUT / name).mkdir(); ch = {}
    for o in rows: ch.setdefault(o['c'], []).append(o)
    for c, x in ch.items(): save(f'{name}/{c}.json', x)
    return ch

def runs(x):
    """[not Jesus, Jesus, not Jesus, ...]"""
    out = ['']
    for r in x or []:
        if bool(r['jesus']) != (len(out) % 2 == 0): out.append('')
        out[-1] += r['text']
    return out if len(out) > 1 or out[0] else None
plain = lambda x: ''.join(x) if isinstance(x, list) else x or ''

# English translations that are not in data/
VREF = {r.strip(): i for i, r in enumerate(git('ebible', 'metadata/vref.txt').split('\n'))}
corpus = lambda n: git('ebible', f'corpus/{n}.txt').split('\n')
JPS, KJV = corpus('eng-engjps'), corpus('eng-eng_kjv2006')
CODE = {'Genesis': 'GEN', 'Exodus': 'EXO', 'Leviticus': 'LEV', 'Numbers': 'NUM', 'Deuteronomy': 'DEU', '1 Samuel': '1SA', '2 Samuel': '2SA', '1 Kings': '1KI', '2 Kings': '2KI',
        'Psalm': 'PSA', 'Psalms': 'PSA', 'Proverbs': 'PRO', 'Job': 'JOB', 'Ecclesiastes': 'ECC', 'Joshua': 'JOS', 'Judges': 'JDG', 'Lamentations': 'LAM', 'Amos': 'AMO', 'Zephaniah': 'ZEP', 'Habakkuk': 'HAB', 'Haggai': 'HAG', '1 Chronicles': '1CH', '2 Chronicles': '2CH', 'Nehemiah': 'NEH', 'Isaiah': 'ISA', 'Jeremiah': 'JER', 'Ezekiel': 'EZK', 'Daniel': 'DAN', 'Hosea': 'HOS', 'Joel': 'JOL', 'Jonah': 'JON',
        'Micah': 'MIC', 'Zechariah': 'ZEC', 'Malachi': 'MAL', '1 Thessalonians': '1TH', 'Hebrews': 'HEB', '2 Peter': '2PE', **{v[0]: k for k, v in BOOKS.items()}}
def verses(lines, ref):
    book, ch, nums = re.fullmatch(r'(.+) (\d+):([\d,-]+)', ref).groups(); out = []
    for v in (n for x in nums.split(',') for n in range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)):
        i = VREF[f'{CODE[book]} {ch}:{v}']
        while lines[i].strip() == '<range>': i -= 1
        t = html.unescape(lines[i]).replace('¶', '').strip()
        if t and t not in out: out.append(t)
    return re.sub(r'\s+', ' ', ' '.join(out))
TAGS = re.compile(r'\((\d+)-(\d+)\)')
HEBREW_NUMBER = {}                         # the JPS file marks verses whose Hebrew number differs, for example "(41-10)"
for (r, i) in VREF.items():
    if r and i < len(JPS):
        x = TAGS.split(html.unescape(JPS[i]))
        if x[0].strip(): HEBREW_NUMBER.setdefault(r, x[0].strip())  # same number in both
        for c, v, t in zip(x[1::3], x[2::3], x[3::3]): HEBREW_NUMBER[f'{r[:3]} {c}:{v}'] = t.strip()
JPS2 = dict(re.findall(r"<verse osisID='([^']+)'>(.*?)</verse>", git('gratis-bible', 'en/jps.xml'), re.S))
def old_testament(q):
    """JPS 1917 for each Hebrew verse, by its Hebrew number. Two verses that file lacks come from a second copy."""
    book, cv = q['ref'].rsplit(' ', 1); out = []
    for h in q['hebrew']:
        b, c, v = h['wlc'].split('.'); t = HEBREW_NUMBER.get(f'{CODE[book]} {c}:{v}')
        if (b, c) in (('Exod', '20'), ('Deut', '5')):      # the Ten Commandments: here our Hebrew is numbered like the English
            t = TAGS.sub('', JPS[VREF[f'{CODE[book]} {c}:{v}']]).strip()
        if q['ref'] in ('Jonah 1:17', 'Joel 3:13'): t = html.unescape(JPS2[q['ref'].replace(' ', '.').replace(':', '.')])
        out.append(t or '')
    return re.sub(r'\s+', ' ', ' '.join(out)) if all(out) else ''
ETH = {}
for i, t in re.findall(r"<verse osisID='([^']+)'>(.*?)</verse>", git('gratis-bible', 'en/etheridge.xml'), re.S):
    b, c, v = i.split('.'); n = next((x[0] for x in BOOKS.values() if x[4] == b), None)
    if n: ETH[f'{n} {c}:{v}'] = re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', '', t))).strip()
for a, b, text in (('John 8:15', 'John 8:14', 'But you know not from whence I am, nor whither I go.'), ('Luke 24:48', 'Luke 24:49', 'And I will send upon you the promise of my Father.')):
    assert text in ETH[a]; ETH[a] = ETH[a].replace(text, '').strip()      # Etheridge divides these two verses elsewhere than the Syriac here
    ETH[b] = f'{ETH[b]} {text}' if b < a else f'{text} {ETH[b]}'
HEB, SYR = tsv('curated/hebrew_nt.en.tsv'), tsv('curated/syriac_gaps.en.tsv')

def pair(where, lang, name, text, english, by, own=False):
    """A text and its English. `own` marks a translation made by Claude."""
    if not plain(text): return None
    if not plain(english): missing.append(f'{where}: {name}')
    return {'l': lang, 'n': name, 't': text, 'e': english, 'by': by, **({'own': 1} if own else {})}

search = []; books = []
for name, *_ in BOOKS.values():
    rows = []
    for v in load(f'data/bible/{slug(name)}.json'):
        r, E, G = v['ref'], v['english'], v['greek']
        web, kjv, oeb = (runs(E.get(k)) for k in ('web', 'kjv', 'oeb'))
        T = [pair(r, 'grc', 'Byzantine text', runs(G.get('byzantine')), web, 'web'),
             pair(r, 'grc', 'Textus Receptus', runs(G.get('textus_receptus')), kjv, 'kjv'),
             pair(r, 'grc', 'SBL Greek New Testament', runs(G.get('sblgnt')), E.get('bsb') or oeb, 'bsb' if E.get('bsb') else 'oeb')]
        h = (v['hebrew_nt'] or {}).get('text')
        T += [pair(r, 'he', 'Delitzsch’s translation', h, HEB.get(r), 'heb', True),
              pair(r, 'syc', 'Peshitta', v['syriac'], ETH.get(r) or SYR.get(r), 'eth' if ETH.get(r) else 'syr', not ETH.get(r)),
              pair(r, 'la', 'Vulgate', v['latin'], E.get('dra'), 'dra')]
        if (c := (v['hebrew_nt'] or {}).get('covers')): next(t for t in T if t and t['l'] == 'he')['covers'] = c.split(' ')[1]
        o = {'c': v['chapter'], 'v': v['verse'], 'all': int(v['all_jesus']), 'en': [[k, x] for k, x in [('web', web), ('kjv', kjv), ('asv', E.get('asv')), ('bsb', E.get('bsb')),
             ('dra', E.get('dra')), ('darby', E.get('darby')), ('bbe', E.get('bbe')), ('oeb', oeb)] if x], 'tx': [t for t in T if t]}
        if G.get('same_words'): o['same'] = 1
        if v.get('old_testament'): o['ot'] = [{'r': q['ref'], **pair(r, 'arc' if re.match('Daniel [2-7]:', q['ref']) else 'he', q['ref'], '\n'.join(x['text'] for x in q['hebrew']), old_testament(q), 'jps')} for q in v['old_testament']]
        if v.get('aramaic'): o['ar'] = [[a.get('greek', ''), a.get('script', ''), a.get('read', ''), a.get('means', '')] for a in v['aramaic']]
        if v['parallels']: o['par'] = v['parallels']
        if v['cross_references']: o['xr'] = v['cross_references']
        if v['manuscripts']: o['ms'] = [[m['id'], m['century'] or '', m['extent']] for m in v['manuscripts']]
        if v.get('absent_from'): o['abs'] = v['absent_from']
        if v['early_quotations']: o['eq'] = [[q['author'], q['work'], [str(p['ref']) for p in q['places']]] for q in v['early_quotations']]
        if v.get('early_quotation_manuscripts'): o['eqm'] = v['early_quotation_manuscripts']
        if v.get('notes'): o['notes'] = [[n['kind'], n['text']] for n in v['notes']]
        rows.append(o); search.append([f'{slug(name)}-{v["chapter"]}-{v["verse"]}', r, plain(web or kjv).strip()])
    ch = save_chapters(slug(name), rows)
    books.append({'id': slug(name), 'name': name, 'count': len(rows), 'chapters': [[c, [o['v'] for o in x]] for c, x in ch.items()]})

save('reported.json', [{'r': x['ref'], 'note': x['note'], 'en': x['web'], 'cmp': x['compare'],
     'tx': [pair(x['ref'], 'grc', 'Textus Receptus', x['greek_textus_receptus'].replace('¶', ''), verses(KJV, x['ref']), 'kjv')]} for x in load('data/bible/reported.json')])

works = []
ORDER = ['gospel-of-thomas', 'manuscript-additions', 'apostolic-fathers', 'church-fathers', 'acts-of-john', 'acts-of-thomas', 'acts-of-philip', 'pistis-sophia', 'mysteries-of-john', 'acts-of-pilate', 'book-of-bartholomew']
assert sorted(ORDER) == sorted(p.stem for p in (ROOT / 'data/outside-the-bible').glob('*.json'))
for w in ORDER:
    d = load(f'data/outside-the-bible/{w}.json'); own = d['english_by'] == 'Our own translation'; rows = []; ch = {}
    for i, p in enumerate(d['passages'], 1):
        t = p.get('original') or p.get('coptic') or ''
        lang = 'cop' if re.search('[Ⲁ-⳿ϣ-ϯ]', t) else 'grc' if re.search('[α-ωἀ-ῼ]', t) else 'la'
        o = {'id': i, 'tx': [pair(f'{w} {i}', lang, {'cop': 'Coptic', 'grc': 'Greek', 'la': 'Latin'}[lang], t, p['english'], 'own' if own else 'work', own)]}
        if not o['tx'][0]: o['tx'] = []; o['en'] = p['english']
        if 'saying' in p: o['id'] = p['saying']; o['h'] = 'Opening words' if str(p['saying']) == '0' else f'Saying {p["saying"]}'
        elif 'chapter' in p:
            o['c'] = p['chapter']; n = sum(x.get('c') == o['c'] and re.sub('[a-z]', '', x['h']) == p['part'] for x in rows)
            o['h'] = p['part'] + ('' if not n else chr(97 + n))
        else: o['h'] = (p['work'] + ', ' if p['work'].lower().replace('the ', '') != d['title'].lower().replace('the ', '') else '') + (p['ref'] if not re.match(r'[\d.]+', p['ref']) or p['work'].lower().replace('the ', '') != d['title'].lower().replace('the ', '') else 'Section ' + p['ref'])
        if p.get('date') and p['date'] != d['date']: o['date'] = p['date']
        if p.get('near_bible'): o['near'] = p['near_bible']
        if p.get('note'): o['note'] = p['note']
        if (g := p.get('greek_papyrus')): o['tx'].append({**pair(f'{w} {i} papyrus', 'grc', f'Older Greek copy, {g["papyrus"]}, {g["date"]}', g['greek'], g['english'], 'own', True)})
        rows.append(o)
        search.append([f'{w}-{o["c"]}-{o["h"]}' if 'c' in o else f'{w}-{o["id"]}', d['title'] + (f' {o["c"]}.{o["h"]}' if 'c' in o else f', {o["h"]}'), p['english'].strip()])
    if 'c' in rows[0]: ch = save_chapters(w, rows)
    else: save(w + '.json', rows)
    works.append({'id': w, 'name': d['title'], 'date': d['date'], 'by': d['english_by'], 'count': len(rows), **({'chapters': [[c, len(x)] for c, x in ch.items()]} if ch else {})})
save('index.json', {'books': books, 'works': works, 'manuscripts': load('curated/notes.json')['manuscript_names']}); save('search.json', search)
import build_topics   # needs index.json
if missing: raise SystemExit('No English for:\n' + '\n'.join(missing))
print(f'{len(search)} passages; {sum(f.stat().st_size for f in OUT.rglob("*.json")) / 1e6:.1f} MB')
