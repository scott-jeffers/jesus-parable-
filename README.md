# The words of Jesus

Every verse of the New Testament where Jesus speaks, in English, Greek, Hebrew, Latin and Syriac, with sources for each one. A separate section holds sayings credited to him outside the Bible.

## Start here

| Part | What is in it |
|---|---|
| **[The app](https://scott-jeffers.github.io/jesus-parable-/)** | Read and search everything on a phone or computer, or find a teaching by topic. “Compare translations” sets 12 sayings that people disagree about side by side, with what each side says. Any Greek, Hebrew, Syriac, Latin or Coptic text has a “Convert to English” button. It also holds the whole New Testament in Greek, Hebrew and English, side by side |
| **[The words of Jesus in the Bible](bible/README.md)** | 2,060 verses, book by book and chapter by chapter |
| **[Sayings outside the Bible](outside-the-bible/README.md)** | The Gospel of Thomas, early Christian writers, and later books. Most historians think only a few of these sayings, if any, go back to Jesus himself |
| **[One table of all 2,060 verses](data/words-of-jesus.csv)** | Download it and open it in Excel or Google Sheets |
| **[What is missing and why](COVERAGE.md)** | Known gaps, choices we made, and how far to trust each part |
| **[Credits](CREDITS.md)** | Who made each text and what you may do with it |
| **[Copyright and the words of Jesus](COPYRIGHT.md)** | Why some Bibles are copied here in full and others are only linked |
| **[Freely give](FREELY-GIVE.md)** | Our argument that publishers should let the words of Jesus be shared freely |

## What each Bible verse shows

- **English.** The World English Bible comes first, with the words of Jesus in bold. Seven more versions are under “Other translations and sources”: King James, American Standard, Berean Standard, Douay-Rheims, Darby, Bible in Basic English and Open English Bible. Some of them leave out a few verses that the oldest Greek copies lack.
- **Greek.** This is the language the New Testament was written in. Two editions are given, the Byzantine text and the SBL Greek New Testament, with the words of Jesus in bold.
- **Aramaic.** Jesus probably taught mostly in Aramaic. The few Aramaic words that the Greek text keeps, such as *Talitha koumi*, are marked and explained.
- **Hebrew.** No early Hebrew New Testament survives, so the Hebrew here is a **translation** by Franz Delitzsch, first published in 1877. Where Jesus quotes the Old Testament, the original Hebrew (or Aramaic, for Daniel) is given too.
- **Syriac and Latin.** These are old translations: the Peshitta and the Vulgate.
- **Sources.** Each verse can list its parallels in other Gospels, the Old Testament passage quoted, the early manuscripts that contain it, and early Christian writers who quote it.
- **NIV, ESV and NASB.** These are under copyright, so each verse links to them and does not copy them. [This page](COPYRIGHT.md) explains why, and what their publishers allow.

## What the original words are

The Greek is the oldest form we have. It is itself almost always a translation, because Jesus probably spoke mostly Aramaic. No recording or first copy of anything he said exists. The oldest pieces of manuscript used here are from about the 2nd and 3rd centuries.

## Our own translations

For the Gospel of Thomas, the early writers, some later books, and the whole Hebrew New Testament (shown in the app), we found no good English version that was free to share. Claude, an AI model, translated those from the Greek, Coptic, Latin or Hebrew, and three verses from the Syriac (John 8:7, 8:10 and 8:11). Claude also made a new, close translation of the whole Greek New Testament (the Byzantine text), which the app shows beside the World English Bible and the Berean Standard Bible. You can download both as plain tables: [from the Greek](curated/greek_nt.en.tsv), where « and » stand around words of Jesus, and [from the Hebrew](curated/hebrew_nt.en.tsv). They are marked **“Our own translation”** on these pages, and as made by Claude in the app. No scholar of those languages has checked them yet, so compare the original text printed beside them before you rely on the wording.

## For people who work with data

The same content is in [`data/`](data) as JSON, one file per book or text. To rebuild everything from the sources, with Python 3.9 or later and git:

```
python3 tools/fetch_sources.py    # downloads the source texts (large)
python3 tools/build_bible.py
python3 tools/build_reported.py
python3 tools/build_table.py
python3 tools/build_outside.py
python3 tools/build_app.py        # the app's data, in app/data
python3 tools/build_nt.py         # the whole New Testament, in app/data/nt
python3 tools/build_topics.py     # only the topics, after changing curated/topics.txt
python3 tools/build_compare.py    # the compared sayings, from curated/compare.json
python3 tools/check_app.py        # checks that every text in the app has its English
python3 tools/check.py            # compares the result with second copies and the sources
```

The app is `index.html` and the [`app/`](app) folder. It is a plain web page with no build step, so nothing has to be compiled. GitHub Actions puts it on GitHub Pages each time `main` changes ([`pages.yml`](.github/workflows/pages.yml)). To try it on a computer, run `python3 -m http.server` here and open <http://localhost:8000>.

The [`curated/`](curated) folder holds the parts made by hand: notes, our translations, the app's topics (`topics.txt`), the compared sayings (`compare.json`), and the first and last words of each passage taken from a source.
