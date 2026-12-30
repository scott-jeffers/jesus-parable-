"""Two later Coptic texts with no open English translation: our own translation of the parts where Jesus speaks."""
import json, re
from outside_sources import ROOT

def run(coptic, head, save, esc, squash):
    page = None; pages = []
    for l in (ROOT / 'curated/later_coptic.txt').read_text(encoding='utf8').split('\n'):
        if l.startswith('@page'): name, title, date, files, about = [x.strip() for x in l[6:].split(' | ')]; page = {'name': name, 'title': title, 'date': date, 'files': files.split(), 'about': about, 'items': []}; pages.append(page)
        elif l and l[0] != '#':
            h, en, near, note = [x.strip() for x in l.split('||')]; ref, span = h.split(' | '); a, b = (span.split('-') * 2)[:2] if '-' not in span else span.split('-'); page['items'].append((ref, int(a), int(b), en, near, note))
    for p in pages:
        segs = [(f, i, s) for f in p['files'] for i, s in enumerate(coptic(f)[1])]; o = head(p['title'], p['about'] + ' The English is our own translation.'); recs = []; seen = {}
        for ref, a, b, en, near, note in p['items']:
            part = segs[a:b + 1]; assert part and all(s[0] == ref for _, _, s in part), (p['name'], ref, a, b, {s[0] for _, _, s in part})
            cop = squash(' '.join(s[3] for _, _, s in part)); seen[ref] = seen.get(ref, 0) + 1
            o += [f'## Chapter {ref}' + (f', part {seen[ref]}' if sum(x[0] == ref for x in p['items']) > 1 else ''), '', f'> {esc(en)}', '>', '> <sub>Our own translation</sub>', '', f'- **Coptic**: {esc(cop)}']
            if near: o.append(f'- **Compare in the Bible**: {near}')
            if note: o.append(f'- **Note**: {note}')
            o.append(''); recs.append({'work': p['title'], 'date': p['date'], 'ref': ref, 'original': cop, 'english': en, **({'near_bible': near} if near else {}), **({'note': note} if note else {}),
                                       'source_file': 'coptic-corpora/' + part[0][0], 'segments': f'{a}-{b}'})
        save(p['name'], p['title'], p['date'], 'Coptic', o, recs, 'Our own translation')
