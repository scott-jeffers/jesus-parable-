"""Find Jesus' words quoted in Greek by early Christian writers, by matching runs of identical words."""
import sys, re, html, collections, math
from multiprocessing import Pool
from sayings import *
AUTH = {'tlg0555': 'Clement of Alexandria (c. 200)', 'tlg0645': 'Justin Martyr (c. 155)', 'tlg1447': 'Irenaeus (c. 180), surviving Greek',
        'tlg2018': 'Eusebius of Caesarea (c. 320)', 'tlg2042': 'Origen (c. 230)', 'tlg2115': 'Hippolytus (c. 225)', 'tlg2021': 'Epiphanius (c. 377)'}
AF = {'001-i_clement': ('1 Clement (c. 96)', ''), '002-ii_clement': ('2 Clement (2nd century)', ''), '010-polycarp-philippians': ('Polycarp (c. 110-140)', 'To the Philippians'),
      '011-didache': ('Didache (c. 100)', ''), '012-barnabas': ('Epistle of Barnabas (c. 100-130)', ''), '003-ignatius-ephesians': ('Ignatius (c. 110)', 'To the Ephesians'),
      '004-ignatius-magnesians': ('Ignatius (c. 110)', 'To the Magnesians'), '005-ignatius-trallians': ('Ignatius (c. 110)', 'To the Trallians'), '006-ignatius-romans': ('Ignatius (c. 110)', 'To the Romans'),
      '007-ignatius-philadelphians': ('Ignatius (c. 110)', 'To the Philadelphians'), '008-ignatius-smyrnaeans': ('Ignatius (c. 110)', 'To the Smyrnaeans'), '009-ignatius-polycarp': ('Ignatius (c. 110)', 'To Polycarp')}

def tei(path):
    t = open(path, encoding='utf8').read(); t = t[t.find('<body'):]
    t = re.sub(r'<(note|bibl|app|rdg|head)\b[^>]*(?<!/)>.*?</\1>', '', t, flags=re.S); path = []; d = collections.OrderedDict()
    for tok in re.findall(r'<[^>]+>|[^<]+', t):
        if tok[0] == '<':
            if re.match(r'<div\b', tok) and not tok.endswith('/>'):
                m = re.search(r'\bn="([^"]*)"', tok); path.append(m[1] if m and 'edition' not in tok and 'translation' not in tok else '')
            elif tok.startswith('</div') and path: path.pop()
        elif tok.strip():
            r = '.'.join(x for x in path if x); d[r] = squash(d.get(r, '') + ' ' + html.unescape(tok))
    return d

def works():
    out = []; seen = set()
    for a, name in AUTH.items():
        for base in ('canonical-greekLit', 'First1KGreek'):
            for f in sorted((SRC / base / 'data' / a).glob('tlg*/*grc*.xml')):
                if f.parent.name in seen and (a, f.parent.name) in seen: continue
                key = (a, f.parent.name)
                if key in seen: continue
                seen.add(key); c = (f.parent / '__cts__.xml').read_text(encoding='utf8')
                out.append((name, squash(re.search(r'<ti:title[^>]*>([^<]*)', c)[1]).rstrip('.').replace('Quis Dis', 'Quis Dives'), str(f)))
    for f, (n, w) in AF.items(): out.append((n, w, str(SRC / f'apostolic-fathers/texts/{f}.txt')))
    return out

N = 5; IDX = {}; TXT = {}; IDF = {}
def setup(verses):
    """verses: {key: [norm words of Jesus]}"""
    df = collections.Counter(w for t in verses.values() for w in set(t)); n = len(verses)
    for w in df: IDF[w] = math.log(n / df[w])
    for k, t in verses.items():
        TXT[k] = t
        for i in range(len(t) - N + 1): IDX.setdefault(tuple(t[i:i + N]), []).append((k, i))

def scan(w):
    name, title, f = w
    d = tei(f) if f.endswith('.xml') else {l.split(' ', 1)[0]: l.strip().split(' ', 1)[-1] for l in open(f, encoding='utf8') if l.strip()}
    res = {}
    for r, x in d.items():
        t = [norm(y) for y in x.split()]; t = [y for y in t if y]
        for i in range(len(t) - N + 1):
            for k, p in IDX.get(tuple(t[i:i + N]), ()):
                q = TXT[k]
                if i and p and t[i - 1] == q[p - 1]: continue
                L = N
                while i + L < len(t) and p + L < len(q) and t[i + L] == q[p + L]: L += 1
                wt = sum(IDF[y] for y in t[i:i + L])
                if (L >= 7 and wt > 16) or wt > 19 or (L == len(q) and wt > 12):
                    kk = (k, name, title, r); res[kk] = max(res.get(kk, 0), L)
    return [(k, n_, ti, r, L) for (k, n_, ti, r), L in res.items()]

def find(verses):
    setup(verses); out = collections.defaultdict(lambda: collections.OrderedDict())
    with Pool(8) as p:
        for res in p.map(scan, works(), chunksize=2):
            for k, n, ti, r, L in res: out[k].setdefault((n, ti), []).append([r, L])
    return out
