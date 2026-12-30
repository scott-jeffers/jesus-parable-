"""Build bible/reported.md: places where the New Testament reports words of Jesus without quoting them as speech."""
import json
from sayings import *
import build_bible as bb
X = {'1TH': ('1Thess', '52'), 'HEB': ('Heb', '58'), '2PE': ('2Pet', '61')}
web = (SRC / 'open-bibles/eng-web.usfx.xml').read_text(encoding='utf8')
def english(b, c, v):
    bk = web.split(f'<book id="{b}">')[1].split('</book>')[0]
    ch = re.split(rf'<c id="{c}" ?/>', bk)[1]; ch = re.split(r'<c id="', ch)[0]
    t = re.split(rf'<v id="{v}"[^>]*/>', ch)[1]; t = re.split(r'<v(?:e| id)', t)[0]
    t = re.sub(r'<(f|x)\b.*?</\1>', '', t, flags=re.S); return squash(html.unescape(re.sub('<[^>]+>', '', t)))
import html
O = ['# Sayings the New Testament reports without quoting', '', '[All books](README.md)', '',
     'In these places a writer reports something Jesus said, applies scripture to him as his words, or says that he spoke without giving the words. They are kept apart because they are not direct speech.', '']
S = json.loads((ROOT / 'curated/reported.json').read_text(encoding='utf8'))
kj = {}
for l in open(SRC / 'cntr/critical texts/KJTR.txt', encoding='utf8'):
    m = re.match(r'(\d\d)(\d{3})(\d{3})\t(.*)', l.rstrip('\n'))
    if m: kj[(int(m[1]), int(m[2]), int(m[3]))] = m[4]
num = {'1TH': 52, 'HEB': 58, '2PE': 61, **{k: v[1] for k, v in BOOKS.items()}}; data = []
for name, b, c, vs, note, see in S:
    en = ' '.join(english(b, c, v) for v in vs); gr = ' '.join(kj[(num[b], c, v)] for v in vs)
    O += [f'## {name}', '', note, '', f'> {en}', '>', '> <sub>World English Bible</sub>', '', f'- **Greek** (Textus Receptus): {gr}'] + ([f'- **Compare**: {see}'] if see else []) + ['']
    data.append({'ref': name, 'note': note, 'web': en, 'greek_textus_receptus': gr, 'compare': see})
(ROOT / 'bible/reported.md').write_text('\n'.join(O), encoding='utf8')
(ROOT / 'data/bible/reported.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
