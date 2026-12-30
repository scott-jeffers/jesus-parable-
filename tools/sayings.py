"""Readers for the source files, and the marking of which words are Jesus' words."""
import re, html, collections, csv, difflib, unicodedata, subprocess, json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / '.sources'
BOOKS = collections.OrderedDict([  # id: (name, number, Byzantine file, SBLGNT file, OSIS id)
    ('MAT', ('Matthew', 40, 'MAT', 'Matt', 'Matt')), ('MRK', ('Mark', 41, 'MAR', 'Mark', 'Mark')),
    ('LUK', ('Luke', 42, 'LUK', 'Luke', 'Luke')), ('JHN', ('John', 43, 'JOH', 'John', 'John')),
    ('ACT', ('Acts', 44, 'ACT', 'Acts', 'Acts')), ('1CO', ('1 Corinthians', 46, '1CO', '1Cor', '1Cor')),
    ('2CO', ('2 Corinthians', 47, '2CO', '2Cor', '2Cor')), ('1TI', ('1 Timothy', 54, '1TI', '1Tim', '1Tim')),
    ('REV', ('Revelation', 66, 'REV', 'Rev', 'Rev'))])
NT = collections.OrderedDict((k, BOOKS.get(k) or (n, 40 + i, f, None, None)) for i, (k, n, f) in enumerate([  # the whole New Testament
    ('MAT', 'Matthew', 'MAT'), ('MRK', 'Mark', 'MAR'), ('LUK', 'Luke', 'LUK'), ('JHN', 'John', 'JOH'), ('ACT', 'Acts', 'ACT'), ('ROM', 'Romans', 'ROM'),
    ('1CO', '1 Corinthians', '1CO'), ('2CO', '2 Corinthians', '2CO'), ('GAL', 'Galatians', 'GAL'), ('EPH', 'Ephesians', 'EPH'), ('PHP', 'Philippians', 'PHP'),
    ('COL', 'Colossians', 'COL'), ('1TH', '1 Thessalonians', '1TH'), ('2TH', '2 Thessalonians', '2TH'), ('1TI', '1 Timothy', '1TI'), ('2TI', '2 Timothy', '2TI'),
    ('TIT', 'Titus', 'TIT'), ('PHM', 'Philemon', 'PHM'), ('HEB', 'Hebrews', 'HEB'), ('JAS', 'James', 'JAM'), ('1PE', '1 Peter', '1PE'), ('2PE', '2 Peter', '2PE'),
    ('1JN', '1 John', '1JO'), ('2JN', '2 John', '2JO'), ('3JN', '3 John', '3JO'), ('JUD', 'Jude', 'JUD'), ('REV', 'Revelation', 'REV')]))
norm = lambda w: ''.join(c for c in unicodedata.normalize('NFD', w.lower()) if c.isalpha()).replace('ς', 'σ')
squash = lambda s: re.sub(r'\s+', ' ', s).strip()
git = lambda repo, path: subprocess.run(['git', '-C', str(SRC / repo), 'show', 'HEAD:' + path], capture_output=True, text=True, check=True).stdout

def merge(raw):
    """[(is_jesus, text)] -> joined runs, spaces kept outside the runs."""
    out = []
    for j, x in raw:
        x = re.sub(r'\s+', ' ', x)
        if not x: continue
        if not x.strip():
            if out: out[-1][1] += ' '
            continue
        if out and out[-1][0] == j: out[-1][1] += x
        else: out.append([j, x])
    return [(j, re.sub(r' +', ' ', x)) for j, x in out]

def usfx(name, books=BOOKS):
    t = (SRC / 'open-bibles' / name).read_text(encoding='utf8'); V = collections.OrderedDict(); notes = collections.defaultdict(list)
    for b in re.split(r'(?=<book id=)', t)[1:]:
        bk = b[10:13]
        if bk not in books: continue
        ch = vs = None; wj = False; skip = None; cur = []
        for tok in re.findall(r'<[^>]+>|[^<]+', b):
            if tok[0] == '<':
                m = re.match(r'<(/?)(\w+)([^>]*?)(/?)>', tok)
                if not m: continue
                cl, n, a, sc = m.groups()
                if skip:
                    if n == skip and cl: skip = None
                    continue
                if n in ('f', 'x', 's', 'd', 'h', 'toc', 'id', 'cl') and not cl and not sc:
                    skip = n; cur = []; notes[(bk, ch, vs)].append(cur); continue
                if n == 'c' and not cl: ch = int(re.search(r'id="(\d+)"', a)[1]); vs = None
                elif n == 'v': vs = re.search(r'\bid="([^"]+)"', a)[1]; V[(bk, ch, vs)] = []
                elif n == 've': vs = None
                elif n == 'wj': wj = not cl
                elif n in ('p', 'q', 'b') and vs: V[(bk, ch, vs)].append((wj, ' '))
            elif skip: cur.append(html.unescape(tok))
            elif vs: V[(bk, ch, vs)].append((wj, html.unescape(tok)))
    return V, notes

def osis(name):
    t = (SRC / 'open-bibles' / name).read_text(encoding='utf8'); V = collections.OrderedDict()
    ids = {v[4]: k for k, v in BOOKS.items()}; cur = None; st = []; note = 0; jes = False
    for tok in re.findall(r'<[^>]+>|[^<]+', t):
        if tok[0] == '<':
            m = re.search(r'osisID="(\w+)\.(\d+)\.(\d+)"', tok) if tok.startswith('<verse') else None
            if m: cur = (ids[m[1]], int(m[2]), m[3]) if m[1] in ids else None; V.setdefault(cur, [])
            elif tok.startswith('</verse') or (tok.startswith('<verse') and ' eID=' in tok): cur = None
            elif re.match(r'<(note|title)\b', tok) and not tok.endswith('/>'): note += 1
            elif re.match(r'</(note|title)', tok): note -= 1
            elif tok.startswith('<q'):
                if tok.endswith('/>'):
                    if ' eID=' in tok: jes = False
                    elif 'who="Jesus"' in tok: jes = True
                else: st.append('Jesus' in tok); jes = any(st)
            elif tok.startswith('</q'):
                if st: st.pop()
                jes = any(st)
        elif cur and not note: V[cur].append((jes, html.unescape(tok)))
    V.pop(None, None)
    return V

def zefania(name):
    t = (SRC / 'open-bibles' / name).read_text(encoding='utf8'); num = {v[1]: k for k, v in BOOKS.items()}; V = {}
    for b in re.finditer(r'<BIBLEBOOK bnumber="(\d+)".*?</BIBLEBOOK>', t, re.S):
        if int(b[1]) not in num: continue
        for c in re.finditer(r'<CHAPTER cnumber="(\d+)".*?</CHAPTER>', b[0], re.S):
            for v in re.finditer(r'<VERS vnumber="(\d+)"[^>]*>(.*?)</VERS>', c[0], re.S):
                x = re.sub(r'<(NOTE|note)\b.*?</\1>', '', v[2], flags=re.S)
                V[(num[int(b[1])], int(c[1]), v[1])] = squash(html.unescape(re.sub(r'<[^>]+>', '', x)))
    return V

def byzantine(books=BOOKS):
    G = {}
    for b, m in books.items():
        with open(SRC / f'byzantine-majority-text/editions/rp2018-2023/csv/accented/no-variants/{m[2]}.csv', encoding='utf8') as f:
            for r in csv.DictReader(f): G[(b, int(r['chapter']), r['verse'])] = squash(r['text'].replace('¶', ''))
    return G

def sblgnt():
    G = {}
    for b, m in BOOKS.items():
        for l in open(SRC / f'sblgnt/data/sblgnt/text/{m[3]}.txt', encoding='utf8'):
            r = re.match(r'\S+(?: \S+)? (\d+):(\d+)\t(.*)', l.rstrip('\n')) or re.match(r'.*?(\d+):(\d+)\t(.*)', l.rstrip('\n'))
            if r: G[(b, int(r[1]), r[2])] = squash(re.sub('[⸀⸁⸂⸃⸄⸅⟦⟧]', '', r[3]))
    return G

# Jesus' words in the Byzantine text where the automatic alignment was wrong.
# Every partly-spoken verse was read by eye; these are the ones that needed correcting.
FIX = {
 'MAT 13:51': ['Συνήκατε ταῦτα πάντα;'], 'MAT 19:18': ['Τὸ Οὐ φονεύσεις· οὐ μοιχεύσεις· οὐ κλέψεις· οὐ ψευδομαρτυρήσεις·'],
 'MRK 5:41': ['Ταλιθά, κοῦμι·', 'Τὸ κοράσιον, σοὶ λέγω, ἔγειραι.'], 'MRK 10:49': ['αὐτὸν φωνηθῆναι·'],
 'MRK 14:72': ['Πρὶν ἀλέκτορα φωνῆσαι δίς, ἀπαρνήσῃ με τρίς.'], 'LUK 8:45': ['Τίς ὁ ἁψάμενός μου;', 'Τίς ὁ ἁψάμενός μου;'],
 'LUK 18:41': ['Τί σοι θέλεις ποιήσω;'], 'JHN 4:50': ['Πορεύου· ὁ υἱός σου ζῇ.'], 'JHN 5:11': ['Ἆρον τὸν κράββατόν σου καὶ περιπάτει.'],
 'JHN 5:12': ['Ἆρον τὸν κράββατόν σου καὶ περιπάτει;'], 'JHN 7:36': ['Ζητήσετέ με, καὶ οὐχ εὑρήσετε· καὶ ὅπου εἰμὶ ἐγώ, ὑμεῖς οὐ δύνασθε ἐλθεῖν;'],
 'JHN 8:22': ['Ὅπου ἐγὼ ὑπάγω, ὑμεῖς οὐ δύνασθε ἐλθεῖν;'], 'JHN 8:33': ['Ἐλεύθεροι γενήσεσθε;'],
 'JHN 9:11': ['Ὕπαγε εἰς τὴν κολυμβήθραν τοῦ Σιλωάμ, καὶ νίψαι.'],
 'JHN 16:17': ['Μικρὸν καὶ οὐ θεωρεῖτέ με, καὶ πάλιν μικρὸν καὶ ὄψεσθέ με;', 'Ἐγὼ ὑπάγω πρὸς τὸν πατέρα;'], 'JHN 16:18': ['μικρόν;'],
 'JHN 20:16': ['Μαρία.'], 'ACT 1:4': ['ἀπὸ Ἱεροσολύμων μὴ χωρίζεσθαι, ἀλλὰ περιμένειν τὴν ἐπαγγελίαν τοῦ πατρός, Ἣν ἠκούσατέ μου·'],
 'ACT 9:5': ['Ἐγώ εἰμι Ἰησοῦς ὃν σὺ διώκεις·'], 'ACT 9:10': ['Ἀνανία.'], 'ACT 20:35': ['Μακάριόν ἐστιν μᾶλλον διδόναι ἢ λαμβάνειν.'],
 'ACT 22:10': ['Ἀναστὰς πορεύου εἰς Δαμασκόν· κἀκεῖ σοι λαληθήσεται περὶ πάντων ὧν τέτακταί σοι ποιῆσαι.'],
 'ACT 22:21': ['Πορεύου, ὅτι ἐγὼ εἰς ἔθνη μακρὰν ἐξαποστελῶ σε.'],
 'REV 1:8': ['Ἐγώ εἰμι τὸ Ἄλφα καὶ τὸ Ὦ,', 'ὁ ὢν καὶ ὁ ἦν καὶ ὁ ἐρχόμενος, ὁ παντοκράτωρ.']}
ref = lambda k: f'{k[0]} {k[1]}:{k[2]}'

def clear_depths():
    C = collections.defaultdict(list); byn = {v[1]: k for k, v in BOOKS.items()}
    for l in open(SRC / 'speaker-quotations/tsv/alignment-quotations-clear.tsv', encoding='utf8'):
        p = l.rstrip('\n').split('\t')
        if len(p) == 5 and re.match(r'n\d{8}', p[2]):
            C[(byn.get(int(p[2][1:3])), int(p[2][3:6]), str(int(p[2][6:9])))].append((norm(p[4]), int(p[0]) > 1))
    return C

def mark_greek(k, segs, text, clear):
    """Give each Greek word True/False: is it Jesus speaking?  Guided by the WEB red letters and the MACULA quotation data."""
    t = text.split(); n = len(t)
    if ref(k) in FIX:
        f = [False] * n; at = 0
        for s in FIX[ref(k)]:
            w = s.split()
            for i in range(at, n - len(w) + 1):
                if t[i:i + len(w)] == w: f[i:i + len(w)] = [True] * len(w); at = i + len(w); break
            else: raise ValueError(f'correction not found: {ref(k)} {s}')
        return f
    s = [(j, squash(x)) for j, x in segs]
    if len(s) == 1: return [s[0][0]] * n
    m = [None] * n; cl = clear.get(k, [])
    for a, b, z in difflib.SequenceMatcher(None, [norm(x) for x in t], [x for x, _ in cl], False).get_matching_blocks():
        for i in range(z): m[a + i] = cl[b + i][1]
    L = [len(x) for _, x in s]; T = sum(L); cut = [0]; acc = 0
    for q in range(1, len(s)):
        acc += L[q - 1]; e = acc / T * n; best = None
        for i in range(cut[-1] + 1, n):
            pc = t[i - 1][-1] in '.,;·—-)'; cap = next((c for c in t[i] if c.isalpha()), 'a').isupper()
            chg = m[i] is not None and m[i - 1] is not None and m[i] != m[i - 1] and m[i] == s[q][0]
            x = abs(i - e) * .5 + (0 if chg else 3) + ((0 if cap else 4) + (0 if pc else 2) if s[q][0] else (0 if pc else 5))
            if best is None or x < best[0]: best = (x, i)
        cut.append(best[1])
    cut.append(n); f = []
    for q in range(len(s)): f += [s[q][0]] * (cut[q + 1] - cut[q])
    return f

def carry_marks(words_a, flags, words_b):
    """Copy the marks from one Greek text to another by aligning the words."""
    A = [norm(x) for x in words_a]; B = [norm(x) for x in words_b]; out = [None] * len(B)
    for op, a, a2, b, b2 in difflib.SequenceMatcher(None, A, B, False).get_opcodes():
        for i in range(b, b2):
            if op == 'equal': out[i] = flags[a + i - b]
            elif a2 > a: out[i] = flags[min(a2 - 1, a + (i - b) * (a2 - a) // max(1, b2 - b))]
    for i in range(len(out)):
        if out[i] is None: out[i] = out[i - 1] if i else next((x for x in out if x is not None), flags[0])
    return out

def runs(words, flags):
    out = []
    for w, f in zip(words, flags):
        if out and out[-1][0] == f: out[-1][1].append(w)
        else: out.append([f, [w]])
    return [(f, ' '.join(w) + ' ') for f, w in out]
