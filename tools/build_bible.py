"""Build data/bible/*.json and the pages in bible/ from the sources."""
import sys, json, re, math, html, collections
from pathlib import Path
from sayings import *
import early_quotes
NOTES = json.loads((ROOT / 'curated/notes.json').read_text(encoding='utf8'))
DATES = json.loads((ROOT / 'curated/manuscript_dates.json').read_text(encoding='utf8'))
FULL = {'Genesis':'Gen','Exodus':'Exod','Leviticus':'Lev','Numbers':'Num','Deuteronomy':'Deut','1 Samuel':'1Sam','1 Kings':'1Kgs','2 Kings':'2Kgs','Psalm':'Ps','Psalms':'Ps','Proverbs':'Prov','Ecclesiastes':'Eccl','Isaiah':'Isa','Jeremiah':'Jer','Ezekiel':'Ezek','Daniel':'Dan','Hosea':'Hos','Joel':'Joel','Jonah':'Jonah','Micah':'Mic','Zechariah':'Zech','Malachi':'Mal'}
ENG = [('kjv', 'King James Version (1769 text)'), ('asv', 'American Standard Version (1901)'), ('bsb', 'Berean Standard Bible'), ('dra', 'Douay-Rheims (1899)'), ('darby', 'Darby Bible'), ('bbe', 'Bible in Basic English'), ('oeb', 'Open English Bible')]

# ---------- Old Testament Hebrew ----------
def wlc():
    H = {}
    for ab in set(FULL.values()):
        t = (SRC / f'morphhb/wlc/{ab}.xml').read_text(encoding='utf8')
        for m in re.finditer(r'<verse osisID="([^"]+)">(.*?)</verse>', t, re.S):
            b = re.sub(r'<note\b.*?</note>', '', m[2], flags=re.S); out = ''
            for x in re.finditer(r'<w\b[^>]*>(.*?)</w>|<seg type="x-(\w+)"[^>]*>(.*?)</seg>', b, re.S):
                if x[1] is not None: out += ('' if out.endswith('־') else ' ') + x[1].replace('/', '')
                elif x[2] in ('maqqef', 'sof-pasuq', 'paseq'): out += (' ' if x[2] == 'paseq' else '') + x[3]
            H[m[1]] = squash(re.sub('<[^>]+>', '', out))
    M = {}
    for m in re.finditer(r'<verse wlc="([^"]+)" kjv="([^"]+)" type="(\w+)"', (SRC / 'morphhb/wlc/VerseMap.xml').read_text(encoding='utf8')):
        M.setdefault(m[2], []).append(m[1])
    return H, M

def parse_ot(s):
    """'Exodus 20:12-16; Deuteronomy 5:16' -> [(label, [osis refs])]"""
    out = []; book = None; ch = None
    for part in re.split(r';', s):
        part = part.strip()
        m = re.match(r'((?:[12] )?[A-Z][a-z]+)\s+(.*)', part)
        if m: book, part = m[1], m[2]
        if book not in FULL: continue
        m = re.match(r'(\d+):([\d,\- ]+)$', part)
        if not m: continue
        vs = []
        for r in m[2].split(','):
            a, _, b = r.strip().partition('-'); vs += list(range(int(a), int(b or a) + 1))
        out.append((f"{'Psalm' if book == 'Psalms' else book} {m[1]}:{m[2].strip()}", [f'{FULL[book]}.{m[1]}.{v}' for v in vs]))
    return out

def ot_refs(k, notes):
    r = ref(k); src = 'wj'
    if r in NOTES['ot_fix']: q = parse_ot(NOTES['ot_fix'][r]) if NOTES['ot_fix'][r] else []
    else:
        q = []
        for n in notes.get(k, []):
            x = squash(''.join(n))
            for y in re.findall(r'(?:(?:[12] )?[A-Z][a-z]+ )?\d+:[\d,\- ]*\d(?:; *(?:(?:[12] )?[A-Z][a-z]+ )?\d+:[\d,\- ]*\d)*', x): q += parse_ot(y)
    e = parse_ot(NOTES['ot_extra'].get(r, '')); have = {l for l, _ in q}
    return q + [x for x in e if x[0] not in have]

# ---------- Hebrew New Testament ----------
MERGED = {('MAT', 5, 36): 37, ('MRK', 7, 21): 22, ('LUK', 5, 30): 31, ('LUK', 12, 47): 48, ('LUK', 22, 46): 47, ('REV', 3, 19): 20}
def hebrew_nt():
    L = git('ebible', 'corpus/heb-heb.txt').split('\n'); R = git('ebible', 'metadata/vref.txt').split('\n'); H = {}
    for r, x in zip(R, L):
        m = re.match(r'(\w{3}) (\d+):(\d+)$', r)
        if m and m[1] in BOOKS: H[(m[1], int(m[2]), m[3])] = squash(x)
    out = {}
    for (b, c, v), x in H.items():
        x = re.sub(r'\][\d\- ]+\[', '', x)
        if (b, c, int(v)) in (('MAT', 18, 10), ('LUK', 17, 2)): x = re.sub(r'w(?=[א-ת])', 'מה', x)
        out[(b, c, v)] = squash(x)
    span = {}
    for (b, c, v), w in MERGED.items(): span[(b, c, str(v))] = span[(b, c, str(w))] = f'{b} {c}:{v}-{w}'; out[(b, c, str(w))] = out[(b, c, str(v))]
    return out, span

def syriac():
    names = {'Matthew': 'MAT', 'Mark': 'MRK', 'Luke': 'LUK', 'John': 'JHN', 'Acts': 'ACT', 'I Corinthians': '1CO', 'II Corinthians': '2CO', 'I Timothy': '1TI', 'Revelation of John': 'REV'}
    d = json.loads(git('bible_databases', 'sources/syr/Peshitta/Peshitta.json'))
    out = {(names[b['name']], c['chapter'], str(v['verse'])): squash(v['text']) for b in d['books'] if b['name'] in names for c in b['chapters'] for v in c['verses']}
    x, y = out[('MRK', 9, '49')].split(' 50 ')  # the source file runs these two verses together
    out[('MRK', 9, '49')], out[('MRK', 9, '50')] = x, y
    return out

def vulgate_key(k):
    b, c, v = k; v = int(v)
    if b == 'MAT' and c == 5 and v in (4, 5): v = 9 - v
    elif b == 'MAT' and c == 17 and v >= 15: v -= 1
    elif b == 'MRK' and c == 4 and v == 41: v = 40
    elif b == 'MRK' and c == 9: c, v = (8, 39) if v == 1 else (9, v - 1)
    elif b == 'LUK' and c == 17 and v == 36: v = 35
    elif b == 'LUK' and c == 17 and v == 37: return [(b, c, '36'), (b, c, '37')]
    elif b == 'JHN' and c == 6 and v == 51: return [(b, c, '51'), (b, c, '52')]
    elif b == 'JHN' and c == 6 and v > 51: v += 1
    return [(b, c, str(v))]

# ---------- manuscripts ----------
def cntr(folder):
    out = collections.defaultdict(dict); byn = {v[1]: k for k, v in BOOKS.items()}
    for f in sorted((SRC / 'cntr' / folder).glob('*.txt')):
        for l in open(f, encoding='utf8'):
            m = re.match(r'(\d\d)(\d{3})(\d{3})\t(.*)', l.rstrip('\n'))
            if m and int(m[1]) in byn:
                k = (byn[int(m[1])], int(m[2]), str(int(m[3])))
                out[k][f.stem] = (out[k].get(f.stem, '') + ' ' + m[4]).strip()
    return out

def survival(raw, full):
    if raw.strip() == '-': return 'absent'
    t = re.sub(r'[0-9a-z]\{([^}]*)\}', lambda m: m[1], raw, count=0) if False else re.sub(r'(?<=[ /\\|])1\{[^}]*\}|(?<=[ /\\|])[ab]\{[^}]*\}', '', raw)
    t = re.sub(r'0\{([^}]*)\}', r'\1', t); n = 0
    for w in t.split():
        w = w.strip('/\\|')
        if '~' in w: continue
        w = re.sub(r'.\^', '', w); n += sum(c.isalpha() or c == '¯' for c in w) + (2 if '=' in w else 0)
    p = n / max(1, full)
    return 'whole' if p > .9 else 'most' if p > .5 else 'part'

def ms_sort(s):
    return (0, int(s[1:])) if s[0] == 'P' else (1, int(s)) if s[0] == '0' else (2, int(re.sub(r'\D', '', s) or 0))

QNAMES = {'ClmR': '1 Clement', 'Barn': 'Epistle of Barnabas', 'Tat': 'Tatian (Diatessaron)', 'Or': 'Origen', 'Ir': 'Irenaeus', 'ClmA': 'Clement of Alexandria', 'ClmP': '2 Clement', 'Mel': 'Melito of Sardis', 'Ath': 'Ath (CNTR siglum)', 'ThnA': 'ThnA (CNTR siglum)', 'MrcA': 'MrcA (CNTR siglum)'}

# ---------- parallels ----------
def parallels(B, J):
    toks = lambda t: [norm(w)[:6] for w in t.split() if norm(w)]
    T = {k: toks(t) for k, t in B.items() if k[0] in ('MAT', 'MRK', 'LUK', 'JHN', '1CO', 'ACT', '1TI')}; n = len(T)
    df = collections.Counter(w for t in T.values() for w in set(t)); idf = lambda w: math.log(n / df[w]); inv = collections.defaultdict(set)
    for k, t in T.items():
        for w in t: inv[w].add(k)
    gos = {'Matt': 'MAT', 'Mark': 'MRK', 'Luke': 'LUK', 'John': 'JHN', 'Acts': 'ACT', '1Cor': '1CO', '1Tim': '1TI'}
    xr = collections.defaultdict(list); xv = collections.defaultdict(dict); osis_id = {v[4]: k for k, v in BOOKS.items()}
    for l in git('bible_databases', 'sources/extras/cross_references.txt').split('\n')[1:]:
        p = l.split('\t')
        if len(p) < 3: continue
        b, c, v = p[0].split('.')
        if b not in osis_id: continue
        k = (osis_id[b], int(c), v)
        if k not in J or int(p[2]) < 1: continue
        xr[k].append((int(p[2]), p[1])); a, _, z = p[1].partition('-'); ab, ac, av = a.split('.')
        if ab in gos:
            zb, zc, zv = (z or a).split('.')
            for x in range(int(av), (int(zv) if zc == ac and zb == ab else int(av)) + 1): xv[k][(gos[ab], int(ac), str(x))] = int(p[2])
    big = lambda t: set(zip(t, t[1:])); out = {}
    for k in J:
        t = T.get(k)
        if not t: out[k] = []; continue
        a = set(t); A = sum(idf(w) for w in a); cand = collections.Counter()
        for w in a:
            if df[w] < 400:
                for q in inv[w]:
                    if q[0] != k[0]: cand[q] += idf(w)
        res = {}
        for q, s in cand.items():
            if s < 6 and q not in xv[k]: continue
            E = sum(idf(w) for w in set(T[q])); bg = len(big(T[q]) & big(t)); sc = s / min(A, E) * .6 + s / max(A, E) * .4
            if (s > 11 and (sc > .5 or (sc > .36 and bg >= 3))) or (q in xv[k] and sc > .22 and s > 6): res[q] = sc
        order = list(BOOKS); out[k] = sorted(sorted(res, key=res.get, reverse=True)[:8], key=lambda q: (order.index(q[0]), q[1], int(q[2])))
    return out, {k: [r for _, r in sorted(v, reverse=True)[:10]] for k, v in xr.items()}

OSISNAME = {'Matt':'Matthew','Mark':'Mark','Luke':'Luke','John':'John','Rom':'Romans','1Cor':'1 Corinthians','2Cor':'2 Corinthians','Gal':'Galatians','Eph':'Ephesians','Phil':'Philippians','Col':'Colossians','1Thess':'1 Thessalonians','2Thess':'2 Thessalonians','1Tim':'1 Timothy','2Tim':'2 Timothy','Heb':'Hebrews','Jas':'James','1Pet':'1 Peter','2Pet':'2 Peter','1John':'1 John','2John':'2 John','3John':'3 John','Rev':'Revelation','Gen':'Genesis','Exod':'Exodus','Lev':'Leviticus','Num':'Numbers','Deut':'Deuteronomy','Josh':'Joshua','Judg':'Judges','1Sam':'1 Samuel','2Sam':'2 Samuel','1Kgs':'1 Kings','2Kgs':'2 Kings','1Chr':'1 Chronicles','2Chr':'2 Chronicles','Neh':'Nehemiah','Esth':'Esther','Ps':'Psalm','Prov':'Proverbs','Eccl':'Ecclesiastes','Song':'Song of Songs','Isa':'Isaiah','Jer':'Jeremiah','Lam':'Lamentations','Ezek':'Ezekiel','Dan':'Daniel','Hos':'Hosea','Obad':'Obadiah','Mic':'Micah','Nah':'Nahum','Hab':'Habakkuk','Zeph':'Zephaniah','Hag':'Haggai','Zech':'Zechariah','Mal':'Malachi','Phlm':'Philemon'}
def human(o):
    a, _, z = o.partition('-'); b, c, v = a.split('.'); s = f'{OSISNAME.get(b, b)} {c}:{v}'
    if z:
        zb, zc, zv = z.split('.'); s += f'-{zv}' if (zb, zc) == (b, c) else f'-{zc}:{zv}' if zb == b else f' to {OSISNAME.get(zb, zb)} {zc}:{zv}'
    return s

def in_range(k, table):
    for r, note in table.items():
        b, rest = r.split(' '); m = re.match(r'(\d+):(\d+)(?:-(?:(\d+):)?(\d+))?$', rest)
        lo = (int(m[1]), int(m[2])); hi = (int(m[3] or m[1]), int(m[4] or m[2]))
        if k[0] == b and lo <= (k[1], int(k[2])) <= hi: yield note

def build():
    WEB, wnotes = usfx('eng-web.usfx.xml'); B = byzantine(); S = sblgnt(); C = clear_depths()
    plain = lambda V: {k: squash(''.join(x for _, x in r)) for k, r in V.items()}
    red = {'web': {k: merge(r) for k, r in WEB.items()}, 'kjv': {k: merge(r) for k, r in osis('eng-kjv.osis.xml').items()}, 'oeb': {k: merge(r) for k, r in osis('eng-us-oeb.osis.xml').items()}}
    # The Open English Bible file repeats John 8:38 at John 7:38 by mistake; eBible's copy has the right words.
    line = git('ebible', 'metadata/vref.txt').split('\n').index('JHN 7:38')
    red['oeb'][('JHN', 7, '38')] = [(True, git('ebible', 'corpus/eng-engoebus.txt').split('\n')[line].strip())]
    E = {'asv': zefania('eng-asv.zefania.xml'), 'darby': zefania('eng-darby.zefania.xml'), 'bsb': plain(usfx('eng-bsb.usfx.xml')[0]), 'dra': plain(usfx('eng-dra.usfx.xml')[0]), 'bbe': plain(usfx('eng-bbe.usfx.xml')[0])}
    LAT = plain(usfx('lat-clementine.usfx.xml')[0]); SYR = syriac(); HEB, hspan = hebrew_nt(); OT, omap = wlc()
    MS = cntr('manuscripts'); QU = cntr('quotations'); KJTR = {}
    for l in open(SRC / 'cntr/critical texts/KJTR.txt', encoding='utf8'):
        m = re.match(r'(\d\d)(\d{3})(\d{3})\t(.*)', l.rstrip('\n'))
        if m: KJTR[m[1] + m[2] + m[3]] = m[4]
    J = [k for k, s in red['web'].items() if any(j for j, _ in s)]
    extra = ('LUK', 17, '36')          # printed in red in the KJV, absent from the WEB and the Byzantine text
    J.insert(J.index(('LUK', 17, '35')) + 1, extra) ; B[extra] = KJTR['42017036']; red['web'][extra] = []
    flags = {k: mark_greek(k, red['web'][k] or [(True, 'x')], B[k], C) for k in J}
    words = {k: [norm(w) for w, x in zip(B[k].split(), flags[k]) if x and norm(w)] for k in J}
    early = early_quotes.find(words); PAR, XR = parallels(B, set(J)); recs = []
    seg = lambda rr: [{'jesus': j, 'text': x} for j, x in rr]
    for k in J:
        r = {'ref': f'{BOOKS[k[0]][0]} {k[1]}:{k[2]}', 'id': f'{k[0]}.{k[1]}.{k[2]}', 'book': k[0], 'chapter': k[1], 'verse': int(k[2])}
        gw = B[k].split(); gr = runs(gw, flags[k])
        r['all_jesus'] = all(flags[k])
        r['english'] = {'web': seg(red['web'][k])}
        for a, _ in ENG:
            if a in red: x = seg(red[a].get(k, []))
            elif a == 'dra': x = squash(' '.join(E['dra'].get(q, '') for q in vulgate_key(k)))
            else: x = E[a].get(k, '')
            if x and x != '[]': r['english'][a] = x
        r['greek'] = {('byzantine' if k != extra else 'textus_receptus'): seg(gr)}
        s = S.get(k)
        if s:
            sw = s.split(); r['greek']['sblgnt'] = seg(runs(sw, carry_marks(gw, flags[k], sw)))
            if ref(k) == 'MRK 10:49':
                i = sw.index('Φωνήσατε'); r['greek']['sblgnt'] = seg(runs(sw, [x in (i, i + 1) for x in range(len(sw))]))
            r['greek']['same_words'] = [norm(w) for w in gw if norm(w)] == [norm(w) for w in sw if norm(w)]
        else: r['greek']['sblgnt'] = None
        if HEB.get(k): r['hebrew_nt'] = {'text': HEB[k], **({'covers': hspan[k]} if k in hspan else {})}
        if SYR.get(k): r['syriac'] = SYR[k]
        l = squash(' '.join(LAT.get(q, '') for q in vulgate_key(k)))
        if l: r['latin'] = l
        ar = [{x: a[x] for x in ('greek', 'script', 'read', 'means')} for a in NOTES['aramaic'] if ref(k) in a['at']]
        ar += [{x: a[x] for x in ('greek', 'script', 'read', 'means')} for a in NOTES['aramaic_words'] if any(w.startswith(a['stem']) for w in words[k])]
        if ar: r['aramaic'] = ar
        ot = []
        for lab, os_ in ot_refs(k, wnotes):
            hs = [h for o in os_ for h in omap.get(o, [o])]
            hs = list(dict.fromkeys(hs)); miss = [h for h in hs if h not in OT]
            if miss: raise ValueError((k, lab, miss))
            ot.append({'ref': lab, 'hebrew': [{'wlc': h, 'text': OT[h]} for h in hs]})
        if ot: r['old_testament'] = ot
        r['parallels'] = [f'{BOOKS[q[0]][0]} {q[1]}:{q[2]}' for q in PAR[k]]
        r['cross_references'] = [human(o) for o in XR.get(k, [])]
        full = sum(c.isalpha() for c in B[k]); ms = {m: survival(raw, full) for m, raw in MS.get(k, {}).items() if m not in NOTES['manuscript_fix'].get(ref(k), [])}  # listed in the source by mistake
        r['manuscripts'] = [{'id': m, 'century': DATES.get(m, ''), 'extent': ms[m]} for m in sorted(ms, key=ms_sort) if ms[m] != 'absent']
        ab = [m for m in sorted(ms, key=ms_sort) if ms[m] == 'absent']
        if ab: r['absent_from'] = ab
        r['early_quotations'] = [{'author': a, 'work': w, 'places': [{'ref': p, 'words': n} for p, n in pl]} for (a, w), pl in early.get(k, {}).items()]
        qd = sorted(QU.get(k, {}))
        if qd: r['early_quotation_manuscripts'] = [QNAMES.get(q, 'Papyrus or amulet TM ' + q) for q in qd]
        nt = [('Who is speaking', x) for x in in_range(k, NOTES['speaker'])] + [('Repeated by someone else', x) for x in in_range(k, NOTES['repeated'])] + [('Different manuscripts', x) for x in in_range(k, NOTES['variants'])]
        if k == extra: nt.append(('Different manuscripts', 'This verse is in the KJV and the Greek text behind it, and in Codex Bezae, but not in the other early manuscripts, the Byzantine text or the WEB. Compare Matthew 24:40.'))
        elif not s: nt.append(('Different manuscripts', 'The SBL Greek New Testament leaves this verse out.'))
        if nt: r['notes'] = [{'kind': a, 'text': b} for a, b in nt]
        q = r['ref'].replace(' ', '+').replace(':', '%3A')
        r['links'] = {'NIV': f'https://www.biblegateway.com/passage/?search={q}&version=NIV', 'ESV': f'https://www.esv.org/{r["ref"].replace(" ", "+")}/', 'NASB': f'https://www.biblegateway.com/passage/?search={q}&version=NASB'}
        recs.append(r)
    return recs

# ---------- pages ----------
esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('*', '\\*')
def bold(sg):
    if isinstance(sg, str): return esc(sg)
    out = ''
    for x in sg:
        t = esc(x['text']); core = t.strip()
        out += t[:len(t) - len(t.lstrip())] + (f'<b>{core}</b>' if x['jesus'] else core) + t[len(t.rstrip()):]
    return squash(out)
slug = lambda b: BOOKS[b][0].lower().replace(' ', '-')
def msname(m):
    i = m['id']; n = NOTES['manuscript_names'].get(i) or (f'𝔓{i[1:]}' if i[0] == 'P' else i if i[0] == '0' else f'TM {i}' if i.isdigit() else i)
    c = m['century']; o = lambda x: x + ('th' if x not in '123' else {'1': 'st', '2': 'nd', '3': 'rd'}[x])
    c = '-'.join(o(x) for x in c.split('-')) + ' c.' if c else ''
    e = '' if m['extent'] == 'whole' else m['extent']
    return n + (f" ({', '.join(x for x in (c, e) if x)})" if c or e else '')

def link(rf, have, here):
    b, cv = rf.rsplit(' ', 1); c, v = cv.split(':'); key = (b, int(c), int(v))
    if key not in have: return rf
    s = b.lower().replace(' ', '-'); p = '' if (s, int(c)) == here else f'../{s}/{int(c):02d}.md'
    return f'[{rf}]({p}#v{v})'

def page(recs, have):
    b, c = recs[0]['book'], recs[0]['chapter']; here = (slug(b), c)
    o = [f'# {BOOKS[b][0]} {c}: the words of Jesus', '', f'[All books](../README.md) · [About the texts](../../README.md) · [Credits](../../CREDITS.md)', '',
         'Words of Jesus are in <b>bold</b>. Plain words are the narrator or someone else. The Hebrew, Syriac and Latin are translations of the Greek.', '']
    for r in recs:
        o += [f'<a id="v{r["verse"]}"></a>', f'## {r["ref"]}', '']
        if r['english']['web']: o += [f'> {bold(r["english"]["web"])}', '>', '> <sub>World English Bible</sub>', '']
        else: o += [f'> {bold(r["english"]["kjv"])}', '>', '> <sub>King James Version (this verse is not in the World English Bible)</sub>', '']
        g = r['greek']; first = g.get('byzantine') or g['textus_receptus']
        o.append(f'- **Greek** ({"Byzantine text" if "byzantine" in g else "Textus Receptus"}): {bold(first)}')
        if g['sblgnt']: o.append('- **Greek** (SBLGNT): same words' if g['same_words'] else f'- **Greek** (SBLGNT, wording differs): {bold(g["sblgnt"])}')
        if 'hebrew_nt' in r:
            h = r['hebrew_nt']; o.append(f'- **Hebrew** (translation by Franz Delitzsch{", verses joined in the source" if "covers" in h else ""}): <span dir="rtl" lang="he">{esc(h["text"])}</span>')
        for a in r.get('aramaic', []): o.append(f'- **His own Semitic word**: {a["greek"]} = <span dir="rtl">{a["script"]}</span> ({a["read"]}), “{a["means"]}”')
        for n in r.get('notes', []): o.append(f'- **{n["kind"]}**: {n["text"]}')
        for q in r.get('old_testament', []):
            hb = ' '.join(x['text'] for x in q['hebrew']); o.append(f'- **Old Testament** {q["ref"]}: <span dir="rtl" lang="he">{esc(hb)}</span>')
        if r['parallels']: o.append('- **Parallels**: ' + ', '.join(link(x, have, here) for x in r['parallels']))
        o += ['', '<details><summary>Other translations and sources</summary>', '']
        for a, n in ENG:
            if a in r['english'] and not (a == 'kjv' and not r['english']['web']): o.append(f'- {n}: {bold(r["english"][a])}')
        o.append(f'- Read online: [NIV]({r["links"]["NIV"]}), [ESV]({r["links"]["ESV"]}), [NASB]({r["links"]["NASB"]})')
        if 'latin' in r: o.append(f'- Latin (Clementine Vulgate): {esc(r["latin"])}')
        if 'syriac' in r: o.append(f'- Syriac (Peshitta): <span dir="rtl" lang="syc">{r["syriac"]}</span>')
        o.append('- Early manuscripts: ' + ('; '.join(msname(m) for m in r['manuscripts']) or 'none in the collection used here'))
        if r.get('absent_from'): o.append('- Verse not in: ' + '; '.join(msname({'id': m, 'century': DATES.get(m, ''), 'extent': 'whole'}) for m in r['absent_from']))
        for q in r['early_quotations']: o.append(f'- Quoted by {q["author"]}{", " + q["work"] if q["work"] else ""}: ' + ', '.join(p['ref'] for p in q['places']))
        if r.get('early_quotation_manuscripts'): o.append('- Also quoted in early manuscripts of: ' + ', '.join(r['early_quotation_manuscripts']))
        if r['cross_references']: o.append('- Related passages: ' + ', '.join(link(x, have, here) if re.fullmatch(r'[^:]* \d+:\d+', x) else x for x in r['cross_references']))
        o += ['', '</details>', '']
    return '\n'.join(o)

if __name__ == '__main__':
    recs = build(); (ROOT / 'data/bible').mkdir(parents=True, exist_ok=True); (ROOT / 'bible').mkdir(exist_ok=True)
    have = {(BOOKS[r['book']][0], r['chapter'], r['verse']) for r in recs}; idx = ['# The words of Jesus in the Bible', '', f'{len(recs):,} verses, by book and chapter.', '', '[Back to the main page](../README.md)', '']
    for b in BOOKS:
        rs = [r for r in recs if r['book'] == b]
        (ROOT / f'data/bible/{slug(b)}.json').write_text(json.dumps(rs, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
        d = ROOT / 'bible' / slug(b); d.mkdir(exist_ok=True); chs = sorted({r['chapter'] for r in rs})
        for c in chs: (d / f'{c:02d}.md').write_text(page([r for r in rs if r['chapter'] == c], have), encoding='utf8')
        idx.append(f'- **{BOOKS[b][0]}** ({len(rs):,} {"verse" if len(rs) == 1 else "verses"}): ' + ' · '.join(f'[{c}]({slug(b)}/{c:02d}.md)' for c in chs))
    idx += ['', '- [Sayings the New Testament reports without quoting](reported.md)', '']
    (ROOT / 'bible/README.md').write_text('\n'.join(idx), encoding='utf8')
    print(len(recs), 'verses;', sum(bool(r['early_quotations']) for r in recs), 'quoted early;', sum(bool(r['parallels']) for r in recs), 'with parallels;', sum('old_testament' in r for r in recs), 'with OT;', sum('aramaic' in r for r in recs), 'aramaic')
