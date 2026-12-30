"""Readers for the texts outside the Bible."""
import sys, re, json, html
from functools import lru_cache
from sayings import *
from early_quotes import tei
P, F = SRC / 'canonical-greekLit/data', SRC / 'First1KGreek/data'

@lru_cache(None)
def load(spec):
    """'tei:tlg0555/tlg004' or 'af:001' or 'csel:…' -> (path, {ref: text})"""
    kind, w = spec.split(':')
    if kind == 'af':
        f = next((SRC / 'apostolic-fathers/texts').glob(w + '*'))
        return f, {l.split(' ', 1)[0]: l.strip().split(' ', 1)[1] for l in open(f, encoding='utf8') if ' ' in l.strip()}
    if kind == 'csel': f = next(f for f in sorted((SRC / 'csel-dev/data' / w).glob('*.xml')) if 'cts' not in f.name)
    else:
        f = next(iter(sorted((P / w).glob('*grc*.xml'), reverse=True)), None) or next(f for f in sorted((F / w).glob('*.xml')) if re.search('grc[12]|lat1', f.name))
    return f, tei(f)

def section(d, ref):
    if '+' in ref: return ' '.join(d[r] for r in ref.split('+'))
    m = re.match(r'(.*?)(\d+)-(\d+)$', ref)
    if m: return ' '.join(d[f'{m[1]}{i}'] for i in range(int(m[2]), int(m[3]) + 1))
    return d[ref]

def cut(text, a, b):
    """The words of text from the first run matching a to the next run matching b."""
    w = text.split(); at = [i for i, x in enumerate(w) if norm(x)]; n = [norm(w[i]) for i in at]; a, b = a.split(), b.split()
    hit = lambda p, i: all(i + j < len(n) and n[i + j] == norm(x) for j, x in enumerate(p))
    i = next((i for i in range(len(n)) if hit(a, i)), None)
    if i is None: raise ValueError(f'start not found: {a}')
    e = next((j for j in range(i, len(n)) if hit(b, j)), None)
    if e is None: raise ValueError(f'end not found: {b} after {a}')
    return ' '.join(w[at[i]:at[e + len(b) - 1] + 1])

def papyrus(n):
    """papyri.info edition -> [text of each side or column]; [ ] marks letters lost and restored by editors."""
    t = (SRC / f'idp.data/DCLP/62/{n}.xml').read_text(encoding='utf8')
    t = re.search(r'<div[^>]*type="edition".*?>(.*?)\n\s*</div>\s*(?:<div[^>]*type="(?:commentary|bibliography)|</body>)', t, re.S)[1]
    t = re.sub(r'<head>.*?</head>', '', t, flags=re.S); t = re.sub(r'<(rdg|orig|del|note)\b[^>/]*>.*?</\1>', '', t, flags=re.S)
    t = re.sub(r'\s*<lb\b[^>]*break="no"[^>]*/>\s*', '', t); t = re.sub(r'<lb\b[^>]*/>', ' ', t)
    out = []
    for part in re.split(r'<div\b[^>]*>', t):
        part = re.sub(r'<gap\b[^>]*/>', '[…]', part); part = re.sub(r'<supplied reason="lost">', '⟦', part)
        depth = []; s = ''
        for tok in re.findall(r'<[^>]+>|⟦|[^<⟦]+', part):
            if tok == '⟦': depth.append('l'); s += '['
            elif tok.startswith('<supplied') and not tok.endswith('/>'): depth.append('o')
            elif tok.startswith('</supplied'): s += ']' if depth.pop() == 'l' else ''
            elif tok[0] != '<': s += tok
        s = squash(html.unescape(s)); s = re.sub(r'\]\s*\[', lambda m: ' ' if ' ' in m[0] else '', s)
        if s: out.append(s)
    return out

def coptic(path):
    """Coptic Scriptorium TreeTagger file -> (meta, [[chapter, verse, english, coptic]])"""
    t = git('coptic-corpora', path); meta = dict(re.findall(r'(\w+)="([^"]*)"', t.split('\n', 1)[0])); segs = []; ch = v = None; cur = None
    for m in re.finditer(r'<chapter_n chapter_n="([^"]*)"|<verse_n verse_n="([^"]*)"|<translation translation="([^"]*)"|<orig_group orig_group="([^"]*)"', t):
        if m[1] is not None or m[2] is not None:
            if m[1] is not None: ch = m[1]
            else: v = m[2]
            if cur and not cur[3]: cur[0], cur[1] = ch, v      # the translation tag can come just before the number
            else: cur = None
        elif m[3] is not None: cur = [ch, v, html.unescape(m[3]), []]; segs.append(cur)
        else:
            if cur is None: cur = [ch, v, '', []]; segs.append(cur)
            cur[3].append(html.unescape(m[4]))
    return meta, [[a, b, squash(c), squash(' '.join(d))] for a, b, c, d in segs]
