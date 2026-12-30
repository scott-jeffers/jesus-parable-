"""One table of every Bible verse where Jesus speaks: data/words-of-jesus.csv (opens in Excel or Google Sheets)."""
import csv, json
from sayings import ROOT, BOOKS, squash
runs = lambda x: x if isinstance(x, list) else [{'jesus': None, 'text': x or ''}]
all_ = lambda x: squash(''.join(r['text'] for r in runs(x)))
his = lambda x: squash(' … '.join(r['text'].strip() for r in runs(x) if r['jesus']))
rows = [v for n, *_ in BOOKS.values() for v in json.loads((ROOT / f'data/bible/{n.lower().replace(" ", "-")}.json').read_text(encoding='utf8'))]
with open(ROOT / 'data/words-of-jesus.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['verse', 'his words (World English Bible; King James for Luke 17:36)', 'his words (Greek, Byzantine text)', 'his words (Greek, SBLGNT)', 'whole verse (World English Bible)', 'whole verse (King James Version)', 'whole verse (Hebrew translation, Delitzsch)',
                'whole verse (Syriac Peshitta)', 'whole verse (Latin Vulgate)', 'parallels', 'Old Testament quoted', 'early manuscripts', 'early writers'])
    for v in rows:
        e, g = v['english'], v['greek']
        w.writerow([v['ref'], his(e.get('web')) or his(e.get('kjv')), his(g.get('byzantine')), his(g.get('sblgnt')), all_(e.get('web')), all_(e.get('kjv')), (v.get('hebrew_nt') or {}).get('text', ''), v.get('syriac') or '', v.get('latin') or '',
                    '; '.join(v['parallels']), '; '.join(q['ref'] for q in v.get('old_testament', [])), '; '.join(m['id'] for m in v['manuscripts']),
                    '; '.join(f'{q["author"]}, {q["work"]} {", ".join(str(p["ref"]) for p in q["places"])}' for q in v['early_quotations'])])
print(len(rows), 'rows')
