"""Build outside-the-bible/ and data/outside-the-bible/ from the sources and the curated files."""
import json, re, html, subprocess
from outside_sources import *
OUT, DATA, CUR = ROOT / 'outside-the-bible', ROOT / 'data/outside-the-bible', ROOT / 'curated'
OURS = 'Our own translation'
DIR = 'These texts are not in the Bible. Most historians think only a few of these sayings, if any, go back to Jesus himself.'
esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('*', '\\*').replace('[', '\\[').replace(']', '\\]')
INDEX = []

def head(title, about, up='README.md', depth='..'):
    return [f'# {title}', '', f'[Sayings outside the Bible]({up}) · [Main page]({depth}/README.md) · [Credits]({depth}/CREDITS.md)', '', DIR, '', about, '']

def save(name, title, date, lang, lines, recs, english):
    (OUT / f'{name}.md').write_text('\n'.join(lines).rstrip() + '\n', encoding='utf8')
    (DATA / f'{name}.json').write_text(json.dumps({'title': title, 'date': date, 'english_by': english, 'passages': recs}, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    INDEX.append((name, title, date, lang, len(recs), english))

def source_id(f): return str(f.relative_to(SRC)).replace('\\', '/')

def passages():
    pages = []; spec = None
    for l in (CUR / 'passages.txt').read_text(encoding='utf8').split('\n'):
        p = [x.strip() for x in l.split('||' if '||' in l else '|')]
        if l.startswith('@page'): pages.append({'name': p[0][6:], 'title': p[1], 'about': p[2], 'works': []})
        elif l.startswith('@work'): pages[-1]['works'].append({'title': p[0][6:], 'date': p[1], 'spec': p[2], 'note': p[3], 'items': []})
        elif l and l[0] != '#':
            assert len(p) == 5, l
            w = pages[-1]['works'][-1]; f, d = load(w['spec']); a, b = p[1].split(' ... ')
            w['items'].append({'work': w['title'], 'date': w['date'], 'ref': p[0].split('+')[0], 'original': cut(section(d, p[0]), a, b), 'english': p[2],
                               **({'near_bible': p[3]} if p[3] else {}), **({'note': p[4]} if p[4] else {}), 'source_file': source_id(f), 'source_ref': p[0]})
    for pg in pages:
        o = head(pg['title'], pg['about'] + ' The English is our own translation.'); recs = []
        for w in pg['works']:
            o += [f'## {w["title"]}', '', f'*{w["date"]}.*' + (f' {w["note"]}' if w['note'] else ''), '']
            for i in w['items']:
                o += [f'### {w["title"].split(" (Latin)")[0].split(", ")[-1]} {i["ref"]}', '', f'> {esc(i["english"])}', '>', f'> <sub>{OURS}</sub>', '',
                      f'- **{"Latin" if "Latin" in w["title"] else "Greek"}**: {esc(i["original"])}']
                if 'near_bible' in i: o.append(f'- **Compare in the Bible**: {i["near_bible"]}')
                if 'note' in i: o.append(f'- **Note**: {i["note"]}')
                o.append(''); recs.append(i)
        save(pg['name'], pg['title'], {'acts-of-philip': 'probably 4th century', 'apostolic-fathers': 'about AD 95 to 150'}.get(pg['name'], '2nd to 5th century'), 'Greek' + (' and Latin' if 'church' in pg['name'] else ''), o, recs, OURS)

def thomas():
    path = 'thomas-gospel/thomas.gospel_TT/thomas_gospel.tt'; _, segs = coptic(path); cop = {}
    for c, v, e, t in segs: cop[c] = squash(cop.get(c, '') + ' ' + t)
    en = dict(l.split('\t', 1) for l in (CUR / 'thomas.en.tsv').read_text(encoding='utf8').strip().split('\n'))
    par = json.loads((CUR / 'thomas_parallels.json').read_text(encoding='utf8')); G = json.loads((CUR / 'thomas_greek.json').read_text(encoding='utf8')); gr = {}
    for num, g in G.items():
        t = ' '.join(x for x in papyrus(g['file']) if re.search('[α-ω]', x) and 'supplemented' not in x); at = []; i = 0
        pos = [j for j, c in enumerate(t) if c not in '[]']; bare = ''.join(t[j] for j in pos)
        for n, a, e in g['parts']: i = bare.find(re.sub(r'[\[\]]', '', a), i); assert i >= 0, (num, n, a); at.append(pos[i]); i += 1
        def piece(s, z):
            x = t[s:z]; x = '[' * (t[:s].count('[') > t[:s].count(']')) + x; return (x + ']' * (x.count('[') > x.count(']'))).replace(' ]', ']').replace('[]', '').strip()
        for (n, a, e), s, z in zip(g['parts'], at, at[1:] + [len(t)]):
            for k in n.split(' and '): gr[k] = {'papyrus': g['name'], 'date': g['date'], 'saying': n, 'greek': piece(s, z), 'english': e, 'source_file': f'idp.data/DCLP/62/{g["file"]}.xml'}
    o = head('The Gospel of Thomas', 'A list of 114 sayings of Jesus, written in Greek, probably in the 2nd century. The only complete copy is in Coptic, in Codex II from Nag Hammadi in Egypt (4th century). Three older Greek pieces were found at Oxyrhynchus. About half of the sayings are close to ones in the Gospels. The English is our own translation. Square brackets mark words lost in the manuscript and restored by the editors.')
    recs = []
    for n in range(115):
        k = str(n); r = {'saying': n, 'english': en[k], 'coptic': cop[k]}
        o += [f'<a id="s{n}"></a>', '## ' + ('Opening words' if n == 0 else f'Saying {n}'), '', f'> {esc(en[k])}', '>', f'> <sub>{OURS}, from the Coptic</sub>', '', f'- **Coptic**: {esc(cop[k])}']
        if k in gr:
            g = gr[k]; r['greek_papyrus'] = g; w = f' (joined there with part of saying {"77" if k == "30" else "30"})' if 'and' in g['saying'] else ''
            o += [f'- **Greek** ({g["papyrus"]}, {g["date"]}{w}): {esc(g["greek"])}', f'- **The Greek in English** (our own translation): {esc(g["english"])}']
        if k in par: r['near_bible'] = par[k]; o.append(f'- **Compare in the Bible**: {par[k]}')
        o.append(''); recs.append(r)
    save('gospel-of-thomas', 'The Gospel of Thomas', '2nd century; copies from the 3rd and 4th centuries', 'Coptic and Greek', o, recs, OURS)

def acts():
    for name, a in json.loads((CUR / 'acts.json').read_text(encoding='utf8')).items():
        w = F / a['work']; g, e = tei(next(w.glob('*grc1.xml'))), tei(next(w.glob('*eng1.xml')))
        o = head(a['title'], a['about'] + ' Whole chapters are given, so they also hold narration and the words of others.'); recs = []
        for c, note in a['chapters'].items():
            gt, et = re.sub(rf'^{c} ', '', g[c]), re.sub(rf'^{c} ', '', e[c])
            o += [f'## Chapter {c}', ''] + ([note, ''] if note else []) + [f'> {esc(et)}', '>', '> <sub>M. R. James, 1924</sub>', '', f'- **Greek**: {esc(gt)}', '']
            recs.append({'work': a['title'], 'ref': c, 'original': gt, 'english': et, **({'note': note} if note else {}), 'source_file': source_id(next(w.glob('*grc1.xml')))})
        save(name, a['title'], a['date'], 'Greek', o, recs, 'M. R. James, 1924')

def variants():
    V = json.loads((CUR / 'variants.json').read_text(encoding='utf8')); recs = []
    o = head('Sayings found only in some New Testament manuscripts', 'A few old copies of the Gospels have words of Jesus that the other copies lack. They are not in most Bibles. Passages that some manuscripts leave out are marked on the Bible pages instead. The English is our own translation. The Greek has no accents because it is copied letter by letter from the manuscript. A line over letters marks a short form of a holy name.')
    for v in V:
        L = dict(l.rstrip('\n').split('\t', 1) for l in open(SRC / f'cntr/manuscripts/{v["file"]}.txt', encoding='utf8') if '\t' in l)
        t = L[v['line']]; t = re.sub(r'\s*/\s*(?=\S)', lambda m: ' ' if ' ' in m[0] else '', t).replace('¯', 'ν')
        t = re.sub(r'=(\w+)', lambda m: ''.join(c + '\u0305' for c in m[1]), t); t = re.sub(r'\$(\w+)', r'\1', t)
        t = re.sub(r'σ(?=\s|$)', 'ς', t); w = t.split(); a, b = v['start'].split(), v['end'].split(); pl = [x.replace('\u0305', '') for x in w]
        i = next(i for i in range(len(pl)) if pl[i:i + len(a)] == a); j = next(j for j in range(i, len(pl)) if pl[j:j + len(b)] == b) + len(b); t = ' '.join(w[i:j])
        o += [f'## {v["title"]}', '', v['about'], '', f'> {v["english"]}', '>', f'> <sub>{OURS}</sub>', '', f'- **Greek** ({v["manuscript"]}): {t}', f'- **Compare in the Bible**: {v["near"]}', '']
        recs.append({'work': v['manuscript'], 'ref': v['title'], 'original': t, 'english': v['english'], 'near_bible': v['near'], 'note': v['about'], 'source_file': f'cntr/manuscripts/{v["file"]}.txt'})
    save('manuscript-additions', 'Sayings found only in some New Testament manuscripts', '4th and 5th century copies', 'Greek', o, recs, OURS)

def long_coptic(name, title, date, about, files, english, who):
    d = OUT / name; d.mkdir(exist_ok=True); ch = {}; order = []
    for f in files:
        for c, v, e, t in coptic(f)[1]:
            c = c or '1'
            if c not in ch: ch[c] = []; order.append(c)
            ch[c].append((v, e, t, f))
    recs = []; o = head(title, about); links = []
    for c in order:
        safe = re.sub(r'\D', '', c).zfill(3) + ('' if c.isdigit() else '-end'); lab = f'Chapter {c}' if c.isdigit() else f'Note after chapter {re.sub(chr(92) + "D", "", c)}'
        p = [f'# {title}: {lab.lower()}', '', f'[All chapters](README.md) · [Sayings outside the Bible](../README.md) · [Credits](../../CREDITS.md)', '', f'English: {english}. {who}', '']
        for v, e, t, f in ch[c]:
            p += ([f'> **{v}** {esc(e)}', ''] if e and e != '...' else []) + ([f'{"" if e else "**" + str(v) + "** "}{esc(t)}', ''] if t else [])
            recs.append({'chapter': c, 'part': v, 'english': e, 'coptic': t, 'source_file': 'coptic-corpora/' + f})
        (d / f'{safe}.md').write_text('\n'.join(p).rstrip() + '\n', encoding='utf8'); links.append(f'[{c if c.isdigit() else "note after " + links[-1].split("]")[0][1:]}]({safe}.md)')
    o = [x.replace('(README.md)', '(../README.md)').replace('(../CREDITS', '(../../CREDITS').replace('· [Main page](../README.md)', '· [Main page](../../README.md)') if x.startswith('[Sayings') else x for x in o]
    (d / 'README.md').write_text('\n'.join(o + ['Chapters: ' + ' · '.join(links), '']), encoding='utf8')
    (DATA / f'{name}.json').write_text(json.dumps({'title': title, 'date': date, 'english_by': english, 'passages': recs}, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    INDEX.append((name + '/README', title, date, 'Coptic', len(recs), english))

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True); DATA.mkdir(parents=True, exist_ok=True)
    thomas(); variants(); passages(); acts()
    fs = subprocess.run(['git', '-C', str((SRC / 'coptic-corpora').resolve()), 'ls-tree', '-r', '--name-only', 'HEAD'], capture_output=True, text=True).stdout.split('\n')
    ps = sorted((f for f in fs if re.search(r'pistis\.sophia_book.*\.tt$', f)), key=lambda f: [int(x) for x in re.findall(r'\d+', f)]) + [f for f in fs if f.endswith('Postscript_part1.tt')]
    long_coptic('pistis-sophia', 'Pistis Sophia', '3rd or 4th century', 'A long book in Coptic in which the risen Jesus answers his disciples over many years. It comes from a group later called Gnostic. The Coptic is from the Askew Codex in the British Library (4th or 5th century). The English comes with the Coptic file, which credits G. R. S. Mead (1896) and G. Horner (1924).', ps, 'G. R. S. Mead (1896) and G. Horner (1924), as supplied with the Coptic text', 'Jesus is the main speaker, but the text also has narration and questions from his disciples.')
    long_coptic('mysteries-of-john', 'The Mysteries of John', 'copy dated 1005; the text is older', 'A Coptic text in which Jesus sends the apostle John to heaven to learn its secrets. Jesus speaks in the opening part; an angel answers most of the questions after that. The English is by E. A. Wallis Budge (1913).', [f for f in fs if re.search(r'mysteries\.john\.\d+\.tt$', f)], 'E. A. Wallis Budge (1913)', 'Jesus speaks in the opening part. After that an angel answers most of the questions.')
    import build_later; build_later.run(coptic, head, save, esc, squash)
    order = ['gospel-of-thomas', 'manuscript-additions', 'apostolic-fathers', 'church-fathers', 'acts-of-john', 'acts-of-thomas', 'acts-of-philip', 'pistis-sophia/README', 'mysteries-of-john/README', 'acts-of-pilate', 'book-of-bartholomew']
    INDEX.sort(key=lambda x: order.index(x[0]) if x[0] in order else 99)
    o = ['# Sayings of Jesus outside the Bible', '', '[Main page](../README.md) · [What is missing and why](../COVERAGE.md) · [Credits](../CREDITS.md)', '', DIR + ' They are kept apart from the Bible pages, with the date and source of each.', '', '| Text | Date | Language | Passages | English |', '|---|---|---|---|---|']
    o += [f'| [{t}]({n}.md) | {d or "see page"} | {l} | {c:,} | {e} |' for n, t, d, l, c, e in INDEX]
    (OUT / 'README.md').write_text('\n'.join(o) + '\n', encoding='utf8')
    for x in INDEX: print(x)
