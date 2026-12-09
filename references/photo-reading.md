# Reading the photos

Everything below is done by the assistant that can see images. Scripts never
read photos; they only consume the transcription you write.

## 1. Order the photos

File names are meaningless (`IMG_4705.png` may be page 12). Read the printed
page number on each photo and sort by it. If a photo has no visible page
number, say so in the report instead of guessing its position.

## 2. Classify each page

- **Passage page** — has a unit header (`UNIT 3`), a passage label
  (`Passage A`) and a title.
- **Word-list page** — has `Part One` / `Part Two` and the section headings
  `Words`, `Phrases`, `Proper Names`.

## 3. Passage pages

- Copy the English text exactly as printed. Do not fix typos, do not merge or
  split sentences, do not drop the paragraph numbers.
- Keep the printed paragraph number in `"n"`.
- **Column order**: read the left column top to bottom, then the right column.
- **Cross-page paragraphs**: if a paragraph starts on one page and continues on
  the next, join the two halves into one paragraph and set `"join": "11–12"`.
  The printed paragraph number belongs to the first half.
- **Missing pages**: if the page numbers jump (12 → 14), do not invent the
  missing text. Add a note to the passage, e.g.
  `"notes": ["缺页：p.13 未拍摄，其后的段落待补拍"]`.
- **Unclear text**: if a word cannot be read, keep the readable part, mark the
  paragraph with `"unclear": "…"` and list it in the report. Never guess.
- Translate each paragraph into Chinese and store it in `"zh"`. The Chinese is
  folded by default in the page, so it must stand alone as a full translation.

## 4. Word-list pages

One TSV row per entry, in printed order (left column first):

| column | what to write |
| --- | --- |
| `page` | printed page number |
| `part` | `1` for Part One, `2` for Part Two |
| `cat` | `W` word, `P` phrase, `N` proper name |
| `level` | `★` or `*` exactly as printed, otherwise empty |
| `head` | headword as printed |
| `ipa` | IPA as printed; empty when the book prints none |
| `pos` | part of speech as printed (`n.`, `v.`, `adj.` …) |
| `en` | English definition as printed |
| `zh` | Chinese gloss as printed |
| `note` | see below |

Rules that matter:

- **IPA must be copied, not regenerated.** Keep `ˈ ˌ ː`, keep parenthesised
  optional vowels (`ˈdɔːmɪt(ə)ri`), and write `ɡ` (U+0261), never ASCII `g`.
  The import script rejects an IPA string with unexpected characters.
- **Phrases and proper names print no IPA and no part of speech** — leave both
  columns empty.
- A word that the book prints without IPA (hyphenated compounds, for example)
  gets an empty `ipa` and `note` = `none`.
- **Cut entries**: if the photo cuts an entry off, fill in what is visible and
  set `note` = `cut`. If the rest is visible on a later page, fill it in and
  add `pg2=<page>` (join several note tokens with `;`).
- **Unreadable IPA** — leave the cell empty and list the headword in the
  report. An empty IPA is a valid, expected outcome.
- Same headword in different units is fine: each unit keeps its own entry.

## 5. Ambiguity

When two readings are plausible, choose the one the printed page supports,
record the alternative in the report, and continue. Only stop and ask when the
choice changes the structure (which page a paragraph belongs to, which unit a
word list belongs to).

## 6. Report

At the end report: page range used, paragraph count per passage, entries
imported (W/P/N), entries with empty IPA, entries marked `cut`, pages that
need a re-shoot, and any page whose position was ambiguous.
