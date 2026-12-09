---
name: photo-to-bilingual-reader
description: Turn photos of a textbook unit (passage pages and word-list pages) into an offline bilingual reader HTML page with tap-to-look-up words, phrase matching, English/Chinese search and sentence highlighting, and append new units to a reader that already exists. Use when the user says "把这批照片做成电子课本", "把这些课本照片转成双语对照阅读页", "给已有电子课本追加一个单元", or supplies textbook/word-list photos and wants an offline HTML reader.
---

# photo-to-bilingual-reader

Photos of a textbook unit → one offline HTML page per unit. The page shows the
English text paragraph by paragraph, keeps the Chinese translation folded, and
lets the reader tap a word, search in English or Chinese, and jump to the
sentence.

Reading the photos, translating and judging ambiguity is your job. Generating
HTML, merging the lexicon and validating paragraph numbers is the scripts' job.

## Collect the inputs

Ask only for what is missing:

- photo directory (file names may be random)
- output directory for the HTML
- unit name, e.g. `U1`
- where the word list of earlier units lives, when appending to an existing reader

If the user gives photos and nothing else, default to `work/` for the
transcription and `out/` for the pages, and tell them what you chose.

## Steps

### 1. Read the photos

Follow `references/photo-reading.md`. In short: order the photos by the printed
page number, split passage pages from word-list pages, copy the English text
and the printed paragraph numbers, join paragraphs that continue across a page,
mark missing pages and unreadable text instead of inventing them, translate
each paragraph into Chinese, and transcribe the word list in printed column
order.

### 2. Write the transcription

Create `WORK_DIR/<UNIT>/`:

- `passages.json` — copy `templates/passages.json` and fill it in
  (field list: `references/data-formats.md`)
- `words.tsv` — only when word-list photos exist; ten tab-separated columns
- `lex_supplement.txt`, `phrases_supplement.txt` — only when the text needs
  meanings the word list does not provide

### 3. Import the word list

```bash
python3 scripts/import_lexicon.py --lexicon LEXICON.json --unit U1 \
  --words WORK_DIR/U1/words.tsv
```

The script validates the columns, the category, the level mark and the IPA
characters, replaces that unit's entries in the lexicon and rewrites the TSV
next to it. Run it again after fixing the TSV: re-importing a unit never
duplicates entries.

### 4. Build the pages

```bash
python3 scripts/build_reader.py --work WORK_DIR --out OUT_DIR --lexicon LEXICON.json
```

Every run rebuilds every unit, so cross-unit links and the "全部单元词表"
scope stay correct after a unit is appended. Output is byte-identical for
identical inputs.

### 5. Check the pages

```bash
python3 scripts/check_reader.py --out OUT_DIR
```

It fails on external references, machine paths, a missing or broken data blob,
paragraph ids without sentence data, translations expanded by default,
non-contiguous paragraph numbers, and cross-unit links that point at a missing
file. Fix and re-run until it prints `ALL PASS`.

### 6. Open the page and verify

Open `OUT_DIR/<unit>-reader.html` in a browser (double-click works, no server)
and confirm:

- paragraphs appear in printed order, first and last included, and a paragraph
  split across two pages reads as one
- the Chinese translation is folded; expanding one paragraph shows only that
  paragraph
- tapping an inflected word shows `词形 → 原形`, the textbook IPA and the
  Chinese gloss
- tapping a word inside a phrase shows the phrase, not the single word
- searching a Chinese gloss finds the English phrase in its inflected form and
  the hit jumps to the sentence and highlights it
- the result line says whether it searched the unit word list or all units

### 7. Report

Give the page path, paragraphs per passage, entries imported (W/P/N), entries
with empty IPA, entries marked `cut`, pages that need a re-shoot, and anything
ambiguous you decided yourself.

## Appending a unit

1. Transcribe the new unit into `WORK_DIR/<NEW>/`.
2. Run `import_lexicon.py` for that unit only.
3. Run `build_reader.py` — it regenerates the old pages too, so they can now
   find the new words under "全部单元词表" and link to the new page.
4. Re-run `check_reader.py`, then confirm on an old page that a new word is
   found and that its "打开 … 原文" link lands on the new page with the sentence
   highlighted.

## Rules

- Never invent text, IPA or definitions. An unreadable cell stays empty and is
  listed in the report.
- Keep the printed spelling, the printed paragraph numbers and the printed IPA.
- Do not put textbook content, translations or absolute machine paths into the
  skill repository; only generic code, blank templates and original samples
  belong there.
- Keep the scripts as the only place that writes HTML or merges the lexicon, so
  a re-run reproduces the same result.

## Resources

- `scripts/import_lexicon.py` — validate and merge one unit's word list
- `scripts/build_reader.py` — build the reader pages and `manifest.json`
- `scripts/check_reader.py` — offline acceptance check
- `scripts/lemma.py` — lemmatizer used for word-form lookup and phrase regexes
- `scripts/make_sample_photos.py` — renders the sample photos (needs Pillow)
- `assets/` — page template, page CSS, lookup engine CSS/JS
- `references/photo-reading.md` — how to read the photos
- `references/data-formats.md` — every file format
- `templates/` — blank `passages.json`, `words.tsv`, supplement files
- `examples/` — original sample photos, their transcription and
  `run_example.sh`
