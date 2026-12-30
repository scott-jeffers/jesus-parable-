const REPO = 'https://github.com/scott-jeffers/jesus-parable-/blob/main/';
const main = document.getElementById('main');
const LANG = { grc: 'Greek', he: 'Hebrew', arc: 'Aramaic', syc: 'Syriac', la: 'Latin', cop: 'Coptic' };
const RTL = ['he', 'arc', 'syc'];
const VERSIONS = { web: 'World English Bible', kjv: 'King James Version', asv: 'American Standard Version', bsb: 'Berean Standard Bible', dra: 'Douay-Rheims Bible', darby: 'Darby Bible', bbe: 'Bible in Basic English', oeb: 'Open English Bible' };
const ai = t => `Translated from this ${LANG[t.l]} by Claude, an AI model. No scholar has checked it yet.`;
const BY = {
  web: () => 'English: World English Bible, which is based on this form of the Greek text.',
  kjv: () => 'English: King James Version, translated from this form of the Greek text.',
  bsb: () => 'English: Berean Standard Bible. It follows a very similar Greek text, so a few words may differ.',
  oeb: () => 'English: Open English Bible. It follows a similar Greek text, so a few words may differ.',
  dra: () => 'English: Douay-Rheims Bible, translated from the Latin.',
  eth: () => 'English: J. W. Etheridge, 1846 to 1849, translated from the Syriac.',
  jps: t => `English: Jewish Publication Society Bible, 1917, translated from the ${LANG[t.l]}.`,
  heb: ai, near: t => `Close translation of this ${LANG[t.l]} by Claude (AI), not checked by a scholar.`, syr: ai, own: ai, work: (t, w) => `English: ${w.by}.`,
};

/* small helpers */
function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...kids.flat(9).filter(k => k != null && k !== false));
  return e;
}
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem('woj-' + k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem('woj-' + k, JSON.stringify(v)); } catch { /* private window: nothing is remembered */ } },
};
const cache = {};
function load(name) {
  return cache[name] ||= fetch(new URL(`data/${name}.json`, import.meta.url)).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .catch(e => { delete cache[name]; throw e; });
}
const number = n => n.toLocaleString('en');
const verses = n => `${number(n)} ${n === 1 ? 'verse' : 'verses'}`;
/* runs of text: the 2nd, 4th... are words of Jesus */
const words = (t, all) => Array.isArray(t) ? t.map((x, i) => i % 2 ? h('b', {}, x) : x) : all ? h('b', {}, t) : t;

/* text with * around the words in dispute */
const disputed = t => t.split('*').map((x, i) => i % 2 ? h('mark', {}, x) : x);

/* verses that are all his words in the World English Bible, while another version adds "he said" or someone else's words */
const SHARED = ['matthew-11-21', 'mark-10-33', 'luke-7-31', 'luke-7-41', 'luke-9-44', 'luke-12-54', 'luke-13-24', 'luke-14-26', 'acts-9-6'];
const allHis = (b, o) => o.all && !SHARED.includes(`${b.id}-${o.c}-${o.v}`);

let index, books, nt, view = store.get('view') || 'all', lang = store.get('lang') || 'en', convertAll = false;

/* a text in another language with its "Convert to English" button */
function block(t, { all, work, title, extra, solid } = {}) {
  const p = h('p', { class: 'text' }), by = h('p', { class: 'by' });
  const button = h('button', { type: 'button', class: solid ? 'solid' : 'convert', onclick: () => show(!on) });
  const box = h('div', { class: 'block' }, title && h('h3', {}, title), p, by, h('div', { class: 'acts' }, button, extra));
  let on;
  function show(english) {
    on = english;
    box.classList.toggle('on', on);
    p.lang = on ? 'en' : t.l; p.dir = !on && RTL.includes(t.l) ? 'rtl' : 'ltr';
    p.replaceChildren(...[words(on ? t.e : typeof t.t === 'string' ? t.t.replace(/ (?=[܀:;?!])/g, '\u00a0') : t.t, all)].flat());
    by.textContent = on ? BY[t.by](t, work) : t.covers ? `This text joins verses ${t.covers.split(':')[1].replace('-', ' and ')}.` : '';
    by.hidden = !by.textContent;
    button.textContent = on ? `Show the ${LANG[t.l]}` : 'Convert to English';
  }
  box.show = show; show(!!convertAll);
  return box;
}

/* references such as "Matthew 5:7; 6:14" become links when the verse is in the collection */
function find(book, c, v, to = v) {
  const b = books[book], ch = b?.chapters.find(x => x[0] === c);
  const hit = ch?.[1].find(x => x >= v && x <= to);
  return hit && `#${b.id}-${c}-${hit}`;
}
function refs(text) {
  let book = '';
  return h('span', { class: 'refs' }, text.split(/;\s*/).filter(Boolean).map(part => {
    const m = part.match(/^((?:\d )?[A-Za-z]+(?: [A-Za-z]+)*)? ?(\d+):(\d+)(?:-(\d+))?/);
    if (m?.[1]) book = m[1];
    const url = m && find(book, +m[2], +m[3], +(m[4] || m[3])), label = m && !m[1] ? `${book} ${part}` : part;
    return url ? h('a', { href: url }, label) : h('span', {}, label);
  }));
}
const list = (title, items) => items?.length ? h('details', {}, h('summary', {}, `${title} (${items.length})`), h('ul', {}, items.map(x => h('li', {}, x)))) : null;

/* language switch above a chapter */
function bar(choices, current, pick) {
  const convert = h('button', { type: 'button', class: 'solid whole', onclick: () => {
    convertAll = !convertAll; label();
    main.querySelectorAll('.block').forEach(b => b.show(convertAll));
  } });
  const label = () => { convert.textContent = convertAll ? 'Show the original language' : 'Convert the whole page to English'; };
  label();
  return [h('div', { class: 'bar' }, h('div', { class: 'tabs', role: 'group', 'aria-label': 'Language' }, choices.map(([k, name]) =>
    h('button', { type: 'button', 'aria-pressed': String(k === current), onclick: () => { convertAll = false; pick(k); } }, name)))),
    current !== 'en' && convert];
}
function pager(items, i, url, name) {
  const link = (j, word) => items[j] ? h('a', { href: url(items[j]) }, `${word}: ${name(items[j])}`) : h('span');
  return h('nav', { class: 'pager', 'aria-label': 'Chapters' }, link(i - 1, 'Previous'), link(i + 1, 'Next'));
}

/* on a wide screen, a list beside the text: the other chapters, books or topics */
const beside = (label, list, ...text) => {
  main.className = 'side';
  return [h('nav', { class: 'aside', 'aria-label': label }, h('h2', {}, label), list), h('div', { class: 'column' }, text)];
};
const links = (items, now) => h('ul', {}, items.map(x => h('li', {}, h('a', { href: x.url, 'aria-current': x.id === now ? 'page' : null }, x.name))));

/* pages: each returns [title, content...] */
async function home() {
  const last = store.get('last'), topics = await load('topics'), seven = (await load('matthew/7')).find(x => x.v === 7);
  const pick = { grc: 0, he: 0, syc: 0, la: 0 }, demo = h('div'), tabs = h('div', { class: 'tabs', role: 'group', 'aria-label': 'Language of the example' });
  const turn = l => {
    tabs.replaceChildren(...Object.keys(pick).map(k => h('button', { type: 'button', 'aria-pressed': String(k === l), onclick: () => turn(k) }, LANG[k])));
    demo.replaceChildren(block(seven.tx.find(t => t.l === l), { all: true, solid: true, extra: h('a', { href: '#matthew-7-7' }, 'Matthew 7:7') }));
  };
  turn('grc');
  main.className = 'wide';
  return ['The words of Jesus', h('h1', {}, 'The words of Jesus'),
    h('p', { class: 'lead' }, 'Every verse of the New Testament where he speaks, and sayings from outside the Bible. Read them in the old languages, and convert any of them to English.'),
    h('section', { class: 'hero', 'aria-label': 'Example' }, tabs, demo),
    last && h('p', { style: 'margin:-1rem 0 2rem' }, h('a', { href: last[0] }, `Continue reading ${last[1]}`)),
    h('section', { class: 'shelf topics' }, h('h2', {}, 'Find a teaching'), h('p', {}, 'What Jesus said about:'),
      topicList(topics.filter(t => t.top)), h('p', {}, h('a', { class: 'all', href: '#topics' }, `See all ${topics.length} topics`))),
    h('section', { class: 'shelf topics' }, h('h2', {}, 'Compare translations'), h('p', {}, 'The sayings people disagree about most, in every language, with what each side says.'),
      h('p', {}, h('a', { class: 'all', href: '#compare' }, 'See the sayings compared'))),
    h('div', { class: 'shelves' },
      h('div', {}, h('section', { class: 'shelf' }, h('h2', {}, 'In the Bible'), h('p', {}, 'In the English and Greek, the words of Jesus are in red.'),
        h('ul', { class: 'rows' }, index.books.map(b => h('li', {}, h('a', { href: '#' + b.id }, h('b', {}, b.name), h('span', {}, verses(b.count))))),
          h('li', {}, h('a', { href: '#reported' }, h('b', {}, 'Reported by the apostles'), h('span', {}, '9 passages'))))),
        h('section', { class: 'shelf whole-nt' }, h('h2', {}, 'The whole New Testament'),
          h('p', {}, 'All 27 books in Greek, Hebrew and English, side by side, with the words of Jesus still in red.'),
          h('p', {}, h('a', { class: 'all', href: '#nt' }, 'Open the whole New Testament')))),
      h('section', { class: 'shelf' }, h('h2', {}, 'Outside the Bible'), h('p', {}, 'Most historians think only a few of these sayings, if any, go back to Jesus himself.'),
        h('ul', { class: 'rows' }, index.works.map(w => h('li', {}, h('a', { href: '#' + w.id }, h('b', {}, w.name), h('span', {}, w.name.includes(w.date) ? `${w.count} passages` : w.date.split(';')[0]))))))),
    h('footer', {}, h('a', { href: '#about' }, 'About the texts and translations'), h('a', { href: 'https://github.com/scott-jeffers/jesus-parable-' }, 'The full collection on GitHub'))];
}

const topicList = topics => h('ul', { class: 'cards' }, topics.map(t => h('li', {}, h('a', { href: '#topics/' + t.id }, t.name))));
async function topicsPage(id) {
  const topics = await load('topics'), t = topics.find(x => x.id === id);
  if (!id) main.className = 'wide';
  if (!id) return ['Topics', h('h1', {}, 'Topics'), h('p', { class: 'lead soft' }, 'Find what Jesus said about something. Claude, an AI model, chose the topics and passages, so these are not complete lists.'),
    [...new Set(topics.map(x => x.group))].map(g => h('section', { class: 'shelf topics' }, h('h2', {}, g), topicList(topics.filter(x => x.group === g))))];
  if (!t) return null;
  const book = Object.fromEntries(index.books.map(b => [b.id, b])), cite = ([b, c, from, to]) => `${book[b].name} ${c}:${from}${to > from ? '-' + to : ''}`;
  const place = at => `#${at[0]}-${at[1]}/${at[2]}`;
  const texts = await Promise.all(t.passages.map(async ({ at: [b, c, from, to] }) => (await load(`${b}/${c}`)).filter(o => o.v >= from && o.v <= to)));
  return [t.name, beside('Topics', links(topics.map(x => ({ id: x.id, name: x.name, url: '#topics/' + x.id })), id),
    h('a', { class: 'back', href: '#topics' }, 'All topics'), h('h1', {}, t.name), h('p', { class: 'lead soft' }, `${t.about} Only the verses where Jesus speaks are shown.`),
    t.passages.map((p, i) => h('article', { class: 'verse passage' }, h('h2', {}, p.t),
      h('p', { class: 'text' }, texts[i].map(o => [h('sup', {}, o.v), words(o.en[0][1]), ' '])),
      h('p', { class: 'by' }, h('a', { href: place(p.at), 'aria-label': `Read ${cite(p.at)} in its chapter` }, cite(p.at)), p.also && [' Also in ', p.also.map((x, j) => [j ? ', ' : '', h('a', { href: place(x) }, cite(x))])]))),
    h('p', { class: 'by' }, `English: ${VERSIONS.web}. Open a passage to read it in Greek, Hebrew, Syriac or Latin.`))];
}

/* sayings that people disagree about, in every language beside each other */
async function comparePage(id) {
  const all = await load('compare'), x = all.find(o => o.id === id);
  const label = o => h('li', {}, h('a', { href: '#compare/' + o.id }, h('b', {}, o.name), h('span', {}, o.ref)));
  if (!id) return ['Compare translations', h('h1', {}, 'Compare translations'),
    h('p', { class: 'lead soft' }, `${all.length} sayings that people disagree about. Each page shows the old texts, their English, and what each side says.`),
    [...new Set(all.map(o => o.group))].map(g => h('section', { class: 'shelf compare-list' }, h('h2', {}, g),
      h('p', {}, g === 'Did he say it?' ? 'The old manuscripts do not all have the same words.' : 'The manuscripts mostly agree on the words, but people read them differently.'), h('ul', { class: 'rows' }, all.filter(o => o.group === g).map(label))))];
  if (!x) return null;
  const [b, c, v] = x.at, place = encodeURIComponent(x.ref), gate = `https://www.biblegateway.com/passage/?search=${place}&version=`;
  const closed = [['NIV', gate + 'NIV'], ['ESV', `https://www.esv.org/${place}/`], ['NASB', gate + 'NASB'], ['New American Bible', `https://bible.usccb.org/bible/${b}/${c}`], ['New World Translation', `https://www.jw.org/en/library/bible/study-bible/books/${b}/${c}/`]];
  const i = all.indexOf(x);
  return [x.name, beside('Compare translations', links(all.map(o => ({ id: o.id, name: o.name, url: '#compare/' + o.id })), id),
    h('a', { class: 'back', href: '#compare' }, 'All the sayings compared'), h('h1', {}, x.name),
    h('p', { class: 'lead soft' }, h('a', { href: `#${b}-${c}/${v}` }, x.ref)),
    h('p', { class: 'question' }, x.question), h('p', { class: 'lead' }, x.about),
    h('section', { class: 'panel' }, h('h2', {}, 'What each side says'), x.sides.map(([who, says]) => h('div', {}, h('h3', {}, who), h('p', {}, says)))),
    h('section', { class: 'panel' }, h('h2', {}, 'In the old languages'), h('p', { class: 'by' }, 'All of this is spoken by Jesus, and the highlighted words are the ones in dispute. The Hebrew, Syriac and Latin are translations from the Greek. Under each text is a close English translation by Claude, an AI model, that no scholar has checked.', x.note && ' ' + x.note),
      h('div', { class: 'stack' }, x.tx.map(t => h('div', {}, h('h3', {}, t.n || LANG[t.l]),
        h('p', { class: 'text', lang: t.l, dir: RTL.includes(t.l) ? 'rtl' : 'ltr' }, disputed(t.t.replace(/ (?=[܀:;?!])/g, '\u00a0'))), h('p', { class: 'text english-of' }, disputed(t.e)))))),
    h('section', { class: 'panel' }, h('h2', {}, 'In English Bibles that are free to share'),
      h('dl', { class: 'english' }, x.en.map(([k, t]) => [h('dt', {}, VERSIONS[k]), h('dd', {}, disputed(t))]))),
    h('section', { class: 'panel' }, h('h2', {}, 'In Bibles under copyright'), h('p', {}, closed.map(([n, u], j) => [j ? ', ' : '', h('a', { href: u }, n)]), '. We describe these five and link to them, but do not copy them. ', h('a', { href: REPO + 'COPYRIGHT.md' }, 'Why?')),
      h('p', {}, x.closed)),
    h('section', { class: 'panel' }, h('h2', {}, 'Where this comes from'), h('ul', {}, x.sources.map(([n, u]) => h('li', {}, h('a', { href: u }, n)))),
      h('p', { class: 'by' }, 'Claude, an AI model, wrote the summaries from these pages and from general knowledge. No scholar has checked them.')),
    pager(all, i, o => '#compare/' + o.id, o => o.name))];
}

const grid = (b, items, now, sep = '-') => h('nav', { class: 'chapters', 'aria-label': 'Chapters' }, items.map(([c]) => h('a', { href: `#${b.id}${sep}${c}`, 'aria-current': c === now ? 'page' : null, 'aria-label': `Chapter ${c}` }, c)));
function bookPage(b) {
  return [b.name, h('h1', {}, b.name), h('p', { class: 'lead soft' }, `Jesus speaks in ${verses(b.count)} here. Choose a chapter.`), grid(b, b.chapters)];
}

async function chapter(b, c, at) {
  const rows = await load(`${b.id}/${c}`), i = b.chapters.findIndex(x => x[0] === c), name = `${b.name} ${c}`;
  store.set('last', ['#' + b.id + '-' + c, name]);
  const current = ['grc', 'he', 'syc', 'la'].includes(lang) ? lang : 'en';
  return [name, beside(b.name, grid(b, b.chapters, c), h('a', { class: 'back', href: '#' + b.id }, `All chapters of ${b.name}`), h('h1', {}, name),
    bar([['en', 'English'], ['grc', 'Greek'], ['he', 'Hebrew'], ['syc', 'Syriac'], ['la', 'Latin']], current, k => { lang = k; store.set('lang', k); render(true); }),
    h('p', { class: 'by' }, 'Only the verses where Jesus speaks are here. ', h('a', { href: `#nt/${b.id}/${c}` }, `Read all of ${name}`)),
    ['he', 'syc', 'la'].includes(current) && h('p', { class: 'by' }, `The ${LANG[current]} does not mark who is speaking. A verse is red when all of it is the words of Jesus, and black when the story or another speaker shares the verse.`),
    rows.map(o => {
      const more = h('a', { href: `#${b.id}-${c}-${o.v}`, 'aria-label': `All texts and sources for ${name}:${o.v}` }, 'All texts and sources');
      const t = current !== 'en' && o.tx.find(x => x.l === current);
      return h('article', { class: 'verse' + (o.v === at ? ' here' : ''), id: `at-${o.v}` }, h('span', { class: 'name' }, `${c}:${o.v}`),
        t ? block(t, { all: allHis(b, o), extra: more }) : [h('p', { class: 'text' }, words(o.en[0][1])), h('div', { class: 'acts' }, more)]);
    }),
    pager(b.chapters, i, x => `#${b.id}-${x[0]}`, x => `${b.name} ${x[0]}`))];
}

/* the whole New Testament: every verse, in Greek, Hebrew and English beside each other */
const GROUPS = [['Gospels and Acts', 0, 5], ['Letters of Paul', 5, 18], ['Other letters and Revelation', 18, 27]];
const ntBook = b => ({ ...b, id: 'nt/' + b.id });
const ntChapters = b => b.chapters.map((n, i) => [i + 1]);
async function newTestament(id, c, at) {
  nt ||= await load('nt/index');
  if (!id) {
    main.className = 'wide';
    return ['The whole New Testament', h('h1', {}, 'The whole New Testament'),
      h('p', { class: 'lead soft' }, 'Every verse, not only the ones where Jesus speaks. The Greek is the original. The Hebrew is Franz Delitzsch’s translation of it.'),
      GROUPS.map(([name, a, z]) => h('section', { class: 'shelf topics' }, h('h2', {}, name), h('ul', { class: 'cards' }, nt.slice(a, z).map(b => h('li', {}, h('a', { href: '#nt/' + b.id }, b.name)))))),
      h('p', {}, h('a', { class: 'all', href: '#about' }, 'About the texts and translations'))];
  }
  const n = nt.findIndex(b => b.id === id), b = nt[n];
  if (!b || (c && !b.chapters[c - 1])) return null;
  if (!c) return [b.name, h('a', { class: 'back', href: '#nt' }, 'The whole New Testament'), h('h1', {}, b.name), h('p', { class: 'lead soft' }, 'Choose a chapter.'), grid(ntBook(b), ntChapters(b), null, '/')];
  const rows = await load(`nt/${id}/${c}`), name = `${b.name} ${c}`, key = '#nt/' + id + '/' + c;
  store.set('last', [key, name]);
  const his = (o, t) => !!o.all && (Array.isArray(t) || !SHARED.includes(`${id}-${o.c}-${o.v}`));
  const cell = {
    grc: o => o.grc && block({ l: 'grc', t: o.grc, e: o.gre, by: 'near' }, { all: his(o, o.grc) }),
    he: o => o.he && block({ l: 'he', t: o.he, e: o.hee, by: 'near', covers: o.covers }, { all: his(o, o.he) }),
  };
  for (const k of ['web', 'bsb', 'gre']) cell[k] = o => o[k] && h('p', { class: 'text' }, words(o[k], his(o, o[k])));
  const VIEW = { all: ['Side by side', { grc: 'Greek', he: 'Hebrew', web: 'English' }], en: ['English', { gre: 'New translation from the Greek', web: VERSIONS.web, bsb: VERSIONS.bsb }], grc: ['Greek', { grc: 'Greek' }], he: ['Hebrew', { he: 'Hebrew' }] };
  if (!VIEW[view]) view = 'all';
  const cols = Object.entries(VIEW[view][1]), three = cols.length > 1;
  const flat = nt.flatMap(x => x.chapters.map((_, i) => ({ x, c: i + 1 }))), i = flat.findIndex(x => x.x === b && x.c === c);
  const page = beside(b.name, grid(ntBook(b), ntChapters(b), c, '/'), h('a', { class: 'back', href: '#nt/' + id }, `All chapters of ${b.name}`), h('h1', {}, name),
    bar(Object.entries(VIEW).map(([k, x]) => [k, x[0]]), view, k => { view = k; store.set('view', k); render(true); }),
    h('p', { class: 'by' }, { all: 'The English beside them is the World English Bible, made from this form of the Greek. “Convert to English” shows a close translation of that same text by Claude, an AI model. No scholar has checked it yet.',
      en: 'The new translation keeps close to the Greek. Claude, an AI model, made it, and no scholar has checked it yet.', grc: 'The Byzantine text, edited by Robinson and Pierpont.', he: 'Franz Delitzsch’s translation from the Greek.' }[view],
      rows.some(o => o.j) && (view === 'grc' ? '' : view === 'en' ? ' The Berean does not mark who is speaking here, so a verse that Jesus shares with the story stays black in it.' : ' The Hebrew does not mark who is speaking, so a verse that Jesus shares with the story stays black in it.')),
    three && h('div', { class: 'three heads', 'aria-hidden': 'true' }, cols.map(([, x]) => h('div', {}, x))),
    rows.map(o => h('article', { class: 'verse' + (o.v === at ? ' here' : ''), id: `at-${o.v}` }, h('span', { class: 'name' }, `${c}:${o.v}`),
      h('div', { class: three && 'three' }, cols.map(([k, x]) => h('div', {}, three && h('span', { class: 'which' }, x), cell[k](o) || h('p', { class: 'by' }, 'Not in this text.')))),
      o.note && (three || !cell[cols[0][0]](o) || o.note.includes(LANG[view])) && h('p', { class: 'by' }, o.note),
      books[b.name]?.chapters.some(([x, vs]) => x === c && vs.includes(o.v)) && h('div', { class: 'acts' }, h('a', { href: `#${id}-${c}-${o.v}`, 'aria-label': `All texts and sources for ${name}:${o.v}` }, 'All texts and sources')))),
    pager(flat, i, x => `#nt/${x.x.id}/${x.c}`, x => `${x.x.name} ${x.c}`));
  if (three) main.className = 'side three-up';
  return [name, page];
}

const century = c => c ? c.split('-').map(x => x + (['', 'st', 'nd', 'rd'][x] || 'th')).join(' or ') + ' century' : '';
const msName = id => index.manuscripts[id] || (id[0] === 'P' ? `Papyrus ${id.slice(1)}` : /^[1-9]\d*$/.test(id) ? `Manuscript TM ${id}` : id[0] === '0' ? `Uncial ${id}` : id);
async function verse(b, c, v) {
  const o = (await load(`${b.id}/${c}`)).find(x => x.v === v), ref = `${b.name} ${c}:${v}`;
  const other = (await load('compare')).find(({ at }) => at[0] === b.id && at[1] === c && v >= at[2] && v <= at[3]);
  const flat = b.chapters.flatMap(([ch, vs]) => vs.map(x => [ch, x])), i = flat.findIndex(x => x[0] === c && x[1] === v);
  main.className = 'wide';
  const tx = o.same ? o.tx.filter(t => t.n !== 'SBL Greek New Testament') : o.tx;
  const place = encodeURIComponent(ref), sbl = { 'Byzantine text': o.same ? 'Greek, in both editions' : 'Greek, Byzantine text' };
  return [ref, h('a', { class: 'back', href: `#${b.id}-${c}` }, `All of ${b.name} ${c}`), h('h1', {}, ref),
    h('p', { class: 'text', style: 'margin-top:1rem;font-size:1.45rem;max-width:42rem' }, words(o.en[0][1])), h('p', { class: 'by' }, VERSIONS[o.en[0][0]], '. ', h('a', { href: `#nt/${b.id}/${c}/${v}` }, 'Read it with the verses around it')),
    other && h('p', { style: 'margin-top:1rem' }, h('a', { class: 'all', href: '#compare/' + other.id }, 'People disagree about this verse. Compare the translations')),
    o.notes?.map(([k, t]) => h('p', { style: 'margin-top:1rem;max-width:42rem' }, h('strong', {}, k + ': '), t)),
    o.ar && h('section', { class: 'panel' }, h('h2', {}, 'His own words, kept in the Greek'), h('ul', {}, o.ar.map(([g, s, r, m]) =>
      h('li', {}, h('span', { lang: 'grc' }, g), s && [' is ', h('span', { lang: 'arc', dir: 'rtl' }, s)], `, said “${r}”. In English: “${m}”.`)))),
    h('section', { class: 'panel' }, h('h2', {}, 'In the old languages'), h('div', { class: 'grid' }, tx.map(t => block(t, { all: allHis(b, o), title: sbl[t.n] || `${LANG[t.l]}, ${t.n}` })))),
    o.ot && h('section', { class: 'panel' }, h('h2', {}, 'The Old Testament behind it'), h('div', { class: 'grid' }, o.ot.map(t => block(t, { title: `${t.r}, in ${LANG[t.l]}` })))),
    h('section', { class: 'panel' }, h('h2', {}, 'In other English Bibles'),
      h('dl', { class: 'english' }, o.en.slice(1).map(([k, t]) => [h('dt', {}, VERSIONS[k]), h('dd', {}, words(t, allHis(b, o)))])),
      h('p', {}, 'Under copyright, so linked and not copied: ', [['NIV', `https://www.biblegateway.com/passage/?search=${place}&version=NIV`], ['ESV', `https://www.esv.org/${place}/`], ['NASB', `https://www.biblegateway.com/passage/?search=${place}&version=NASB`]]
        .map(([n, u], j) => [j ? ', ' : '', h('a', { href: u }, n)]), '.')),
    h('section', { class: 'panel' }, h('h2', {}, 'Sources'),
      o.par && h('div', {}, h('h3', {}, 'The same saying elsewhere'), refs(o.par.join('; '))),
      o.xr && h('details', {}, h('summary', {}, `Related verses (${o.xr.length})`), refs(o.xr.join('; '))),
      list('Early manuscripts with this verse', o.ms?.map(([id, cent, ext]) => [msName(id), century(cent), ext !== 'whole' && `${ext} of the verse`].filter(Boolean).join(', '))),
      list('Early manuscripts without it', o.abs?.map(msName)),
      list('Early writers who quote it', o.eq?.map(([a, w, p]) => `${a}${w ? ', ' + w : ''}: ${p.join(', ')}`)),
      list('Also quoted in manuscripts of', o.eqm)),
    pager(flat, i, x => `#${b.id}-${x[0]}-${x[1]}`, x => `${b.name} ${x[0]}:${x[1]}`)];
}

async function reported() {
  const rows = await load('reported');
  return ['Reported by the apostles', h('h1', {}, 'Reported by the apostles'), h('p', { class: 'lead soft' }, 'These verses pass on what Jesus taught, or put words in his mouth, without quoting him speaking directly.'),
    rows.map(o => h('article', { class: 'verse' }, h('h2', {}, o.r), h('p', { style: 'margin:.4rem 0 .8rem' }, o.note), h('p', { class: 'text' }, o.en), h('p', { class: 'by' }, VERSIONS.web),
      h('div', { style: 'margin-top:1.1rem' }, block(o.tx[0], { title: 'Greek, Textus Receptus' })), o.cmp && h('div', { class: 'near' }, 'Compare ', refs(o.cmp))))];
}

async function work(w, c, part) {
  if (w.chapters && !c) return [w.name, h('h1', {}, w.name), h('p', { class: 'lead soft' }, `${w.date}. English by ${w.by}. Choose a chapter.`), grid(w, w.chapters)];
  const rows = await load(w.chapters ? `${w.id}/${c}` : w.id), i = w.chapters?.findIndex(x => x[0] === c), name = w.chapters ? `${w.name} ${c}` : w.name;
  store.set('last', [`#${w.id}${w.chapters ? '-' + c : ''}`, name]);
  const original = lang !== 'en', first = rows.find(o => o.tx.length).tx[0], own = rows.some(o => o.tx[0]?.own);
  const mixed = new Set(rows.flatMap(o => o.tx.slice(0, 1).map(t => t.l))).size > 1;
  return [name, beside(w.chapters ? w.name : 'Outside the Bible', w.chapters ? grid(w, w.chapters, c) : links(index.works.map(x => ({ id: x.id, name: x.name, url: '#' + x.id })), w.id), w.chapters && h('a', { class: 'back', href: '#' + w.id }, `All chapters of ${w.name}`), h('h1', {}, name),
    h('p', { class: 'lead soft' }, `${w.date[0].toUpperCase() + w.date.slice(1)}. ${own ? 'The English was made by Claude, an AI model, and no scholar has checked it yet.' : `English by ${w.by}.`}`),
    bar([['en', 'English'], ['orig', mixed ? 'Greek and Latin' : LANG[first.l]]], original ? 'orig' : 'en', k => { lang = k; store.set('lang', k); render(true); }),
    rows.map(o => h('article', { class: 'verse' + (String(part) === String(w.chapters ? o.h : o.id) ? ' here' : ''), id: `at-${w.chapters ? o.h : o.id}` },
      h('span', { class: 'name' }, w.chapters ? `${c}.${o.h}` : o.h, o.date && `, ${o.date}`),
      original && o.tx.length ? block(o.tx[0], { work: w }) : [h('p', { class: 'text', lang: 'en' }, o.en || o.tx[0].e), o.tx[0] && original === false && peek(o.tx[0], w)],
      o.tx.slice(1).map(t => h('div', { style: 'margin-top:1rem' }, block(t, { title: t.n }))),
      o.note && h('p', { style: 'margin:.3rem 0' }, o.note),
      o.near && h('div', { class: 'near' }, 'Near in the Bible ', refs(o.near)))),
    w.chapters && pager(w.chapters, i, x => `#${w.id}-${x[0]}`, x => `chapter ${x[0]}`))];
}
/* in English mode the original can be opened under the English */
function peek(t, w) {
  const b = h('button', { type: 'button', class: 'convert', onclick: () => { const x = block(t, { work: w }); box.replaceChildren(x); } }, `Show the ${LANG[t.l]}`), box = h('div', { class: 'acts' }, b);
  return box;
}

const flat = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase();
function jump(q, whole) {
  const m = flat(q).trim().match(/^(.+?)\.?(?:\s+(\d+)(?:\s*[:.\s]\s*(\d+))?)?$/);
  if (!m) return null;
  const all = whole ? nt : [...index.books, ...index.works], key = m[1].replace(/^(the )?gospel of /, '').replace(/^st\.? /, '');
  const short = { mt: 'matthew', mk: 'mark', lk: 'luke', jn: 'john', rev: 'revelation', thomas: 'gospel-of-thomas', '1 cor': '1-corinthians', '2 cor': '2-corinthians', '1 tim': '1-timothy' };
  const b = all.find(x => x.id === short[key] || flat(x.name) === key || flat(x.name) === m[1]) || (m[2] && key.length > 2 && all.find(x => flat(x.name).startsWith(key)));
  if (!b) return null;
  if (whole) {
    const c = +m[2] || 0, v = +m[3] || 0, name = b.name + (c ? ` ${c}` : '') + (v ? `:${v}` : '');
    return !c || (b.chapters[c - 1] && v <= 176) ? { url: `#nt/${b.id}${c ? '/' + c : ''}${v ? '/' + v : ''}`, name } : { none: name, url: `#nt/${b.id}`, name: b.name };
  }
  if (!m[2]) return { url: '#' + b.id, name: b.name };
  const ch = b.chapters?.find(x => String(x[0]) === m[2]);
  if (b.chapters && !ch) return { none: `${b.name} ${m[2]}` };
  if (!b.chapters) return +m[2] <= b.count ? { url: `#${b.id}-${m[2]}`, name: `${b.name} ${m[2]}` } : { none: `${b.name} ${m[2]}` };
  if (!m[3]) return { url: `#${b.id}-${m[2]}`, name: `${b.name} ${m[2]}` };
  if (Array.isArray(ch[1]) && !ch[1].includes(+m[3])) return { none: `${b.name} ${m[2]}:${m[3]}`, url: `#${b.id}-${m[2]}`, name: `${b.name} ${m[2]}` };
  return { url: `#${b.id}-${m[2]}-${m[3]}`, name: `${b.name} ${m[2]}:${m[3]}` };
}
function highlight(text, terms, phrase) {
  const low = flat(text), same = low.length === text.length;
  let from = 0, at = !same ? 0 : low.includes(flat(phrase).trim()) ? low.indexOf(flat(phrase).trim()) : Math.min(...terms.map(t => low.indexOf(t)).filter(x => x >= 0));
  if (at > 130) from = text.lastIndexOf(' ', at - 70) + 1;
  const part = text.slice(from, from + 260), out = [from ? '… ' : ''];
  const safe = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), whole = flat(phrase).trim();
  const re = new RegExp(low.includes(whole) ? safe(whole) : terms.map(t => '\\b' + safe(t)).join('|'), 'g');
  let i = 0;
  if (same) for (const m of flat(part).matchAll(re)) { out.push(part.slice(i, m.index), h('mark', {}, part.slice(m.index, i = m.index + m[0].length))); }
  out.push(part.slice(i), from + 260 < text.length ? ' …' : '');
  return out;
}
async function search(q, whole) {
  nt ||= await load('nt/index');
  const base = whole ? 'nt/search/' : 'search/';
  const input = h('input', { type: 'search', name: 'q', value: q, placeholder: 'light of the world, or John 3:16', 'aria-label': 'Search the English text', enterkeyhint: 'search', autocomplete: 'off' });
  const form = h('form', { role: 'search', onsubmit: e => { e.preventDefault(); location.hash = base + encodeURIComponent(input.value.trim()); input.blur(); } }, input, h('button', { class: 'solid' }, 'Search'));
  const go = (k, name) => h('button', { type: 'button', 'aria-pressed': String(!!whole === k), onclick: () => { clicked = true; location.hash = (k ? 'nt/search/' : 'search/') + encodeURIComponent(input.value.trim()); } }, name);
  const page = ['Search', h('h1', {}, 'Search'), h('div', { class: 'tabs', role: 'group', 'aria-label': 'Where to search' }, go(false, 'Words of Jesus'), go(true, 'Whole New Testament')), form];
  if (!q) return [...page, h('p', { class: 'lead soft' }, whole ? 'Type words to look for in the World English Bible, or a place such as Romans 8.' : 'Type words to look for in the English, or a place such as Mark 4 or Thomas 77.')];
  const to = jump(q, whole), other = !whole && (!to || to.none) && jump(q, true), terms = [...new Set(flat(q).replace(/["“”.,;:!?]/g, ' ').split(/\s+/).filter(Boolean))], phrase = flat(q).trim();
  const hits = !to && terms.length ? (await load(whole ? 'nt/search' : 'search')).map(x => [x, flat(x[2])]).filter(([, t]) => terms.every(w => t.includes(w)))
    .map(([x, t]) => [x, t.includes(phrase) ? 0 : 1]).sort((a, b) => a[1] - b[1]).map(x => x[0]) : [];
  const out = h('ul', { class: 'hits' });
  let shown = 0;
  const more = h('button', { type: 'button', onclick: () => add() });
  const add = () => {
    out.append(...hits.slice(shown, shown += 40).map(([id, ref, text]) => h('li', {}, h('a', { href: '#' + id }, h('b', {}, ref), h('span', {}, highlight(text, terms, q))))));
    more.hidden = shown >= hits.length; more.textContent = `Show more (${number(Math.max(0, hits.length - shown))} left)`;
  };
  add();
  const say = other?.url && !other.none && !to ? null : to?.none ? whole ? `There is no ${to.none}.` : `Jesus does not speak in ${to.none}, so it is not in this collection.` : to ? null : hits.length ? `${number(hits.length)} ${hits.length === 1 ? 'passage' : 'passages'}` : `Nothing here has all of these words: ${q}. Try fewer words, or a different spelling.`;
  return [...page, say && h('p', { class: 'lead', role: 'status' }, say), to?.url && h('p', { class: 'lead' }, h('a', { href: to.url }, `Open ${to.name}`)), other?.url && !other.none && h('p', { class: 'lead' }, h('a', { href: other.url }, `Read ${other.name} in the whole New Testament`)), out, more];
}

function about() {
  const li = (...x) => h('li', { style: 'margin-top:.6rem' }, ...x);
  return ['About the texts and translations', h('div', { class: 'prose' }, h('h1', {}, 'About the texts and translations'),
    h('p', {}, 'The New Testament was written in Greek, so the Greek is the oldest form we have. Jesus probably spoke mostly Aramaic, and only a few of his Aramaic words were kept. The Hebrew, Syriac and Latin texts here are translations of the Greek.'),
    h('p', {}, 'Words marked as spoken by Jesus are in red. The Hebrew, Syriac and Latin do not mark who speaks, so there a verse is red only when all of it is his words. The same goes for the English versions that do not mark them.'),
    h('h2', {}, 'Where the English comes from'),
    h('p', {}, '“Convert to English” shows a translation of that same text, not one English Bible for everything.'),
    h('ul', {}, li(h('strong', {}, 'Greek: '), 'the World English Bible for the Byzantine text, the King James Version for the Textus Receptus, and the Berean Standard Bible (or the Open English Bible, where the Berean lacks the verse) for the SBL Greek New Testament.'),
      li(h('strong', {}, 'Latin: '), 'the Douay-Rheims Bible.'), li(h('strong', {}, 'Syriac: '), 'J. W. Etheridge’s translation of the Peshitta, 1846 to 1849. He writes some names as they sound in Syriac, such as Jeshu for Jesus. John 8:7, 8:10 and 8:11 are not in his copy, so Claude translated those three.'),
      li(h('strong', {}, 'Old Testament Hebrew and Aramaic: '), 'the Jewish Publication Society Bible of 1917.'),
      li(h('strong', {}, 'Hebrew New Testament: '), 'we found no English version of Franz Delitzsch’s Hebrew that is free to share, so Claude, an AI model, translated all of it. No scholar has checked it yet.'),
      li(h('strong', {}, 'The whole New Testament: '), 'there, “Convert to English” on the Greek shows a new, close translation of the Byzantine text that Claude made verse by verse. No scholar has checked it yet, so the World English Bible and the Berean Standard Bible stand beside it.'),
      li(h('strong', {}, 'Outside the Bible: '), 'each text names its translator. Many were translated by Claude and are marked.')),
    h('h2', {}, 'The compared sayings'),
    h('p', {}, '“Compare translations” sets out sayings that people disagree about. Claude, an AI model, chose them, wrote the summaries, and made close translations of the Greek, Hebrew, Syriac and Latin there. No scholar has checked them yet.'),
    h('h2', {}, 'The topics'),
    h('p', {}, 'Claude, an AI model, chose the topics and the passages under them, and wrote their headings. They are a way in, not a complete index.'),
    h('h2', {}, 'More'),
    h('ul', {}, li(h('a', { href: REPO + 'CREDITS.md' }, 'Credits and licences')), li(h('a', { href: REPO + 'COVERAGE.md' }, 'What is missing and why')), li(h('a', { href: REPO + 'FREELY-GIVE.md' }, 'Why the words of Jesus should be shared freely'))))];
}

/* routing */
function route(hash) {
  const [id, ...rest] = hash.split('/');
  if (!id) return home();
  if (id === 'search') return search(rest.join('/'));
  if (id === 'about') return about();
  if (id === 'topics') return topicsPage(rest[0]);
  if (id === 'compare') return comparePage(rest[0]);
  if (id === 'reported') return reported();
  if (id === 'nt') return rest[0] === 'search' ? search(rest.slice(1).join('/'), true) : newTestament(rest[0], +rest[1] || 0, +rest[2]);
  const x = [...index.books, ...index.works].filter(k => id === k.id || id.startsWith(k.id + '-')).sort((a, b) => b.id.length - a.id.length)[0]; // longest: acts-of-john, not acts
  if (!x) return null;
  const parts = id.slice(x.id.length + 1).split('-').filter(Boolean);
  if (!books[x.name]) return !x.chapters ? work(x, null, parts[0]) : !parts[0] || x.chapters.some(c => c[0] === parts[0]) ? work(x, parts[0], parts[1]) : null;
  const [c, v] = parts.map(Number), ch = x.chapters.find(k => k[0] === c);
  if (!c) return bookPage(x);
  if (!ch || (v && !ch[1].includes(v))) return null;
  return v ? verse(x, c, v) : chapter(x, c, +rest[0]);
}
const scrolls = {};
let current = null, clicked = false, turn = 0;
document.addEventListener('click', e => { if (e.target.closest?.('a[href^="#"]')) clicked = true; });
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
addEventListener('scroll', () => { if (current != null) scrolls[current] = scrollY; }, { passive: true });

async function render(stay) {
  const hash = decodeURIComponent(location.hash.slice(1)), mine = ++turn, y = scrollY, back = !clicked && scrolls[hash];
  if (hash === 'main') return main.focus();
  clicked = false;
  if (!stay) { convertAll = false; current = null; }
  const old = main.className; main.className = '';
  let page;
  try {
    index ||= await load('index'); books ||= Object.fromEntries(index.books.map(b => [b.name, b]));
    page = await route(hash);
    page ||= ['Not found', h('h1', {}, 'That page is not here'), h('p', { class: 'lead' }, h('a', { href: '#' }, 'Go to the list of books'))];
  } catch (e) {
    console.error(e);
    page = ['Could not load', h('h1', {}, 'This page did not load'), h('p', { class: 'lead' }, 'Check your connection, then try again.'), h('button', { class: 'solid', style: 'margin-top:1rem', onclick: () => render() }, 'Try again')];
  }
  if (mine !== turn) { main.className ||= old; return; }
  const [title, ...content] = page;
  document.title = title === 'The words of Jesus' ? title : `${title} | The words of Jesus`;
  main.replaceChildren(...content.flat(9).filter(x => x != null && x !== false));
  const here = main.querySelector('.here');
  if (stay) scrollTo(0, y); else if (back) scrollTo(0, back); else if (here) here.scrollIntoView(); else scrollTo(0, 0);
  if (!stay && current === null && turn > 1) { const t = hash === 'search' ? main.querySelector('input') : main.querySelector('h1'); if (t) { if (t.tagName === 'H1') t.tabIndex = -1; t.focus({ preventScroll: true }); } }
  if (stay) main.querySelector('.tabs [aria-pressed=true]')?.focus({ preventScroll: true });
  const now = main.querySelector('.aside [aria-current]'), aside = now?.closest('.aside');
  if (aside) aside.scrollTop = now.offsetTop - aside.clientHeight / 2;
  main.querySelector('.bar [aria-pressed=true]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  current = hash;
}
addEventListener('hashchange', () => render());
render();
