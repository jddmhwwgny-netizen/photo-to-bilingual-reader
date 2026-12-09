# Data formats

## WORK_DIR layout

```
WORK_DIR/
  lex_common.txt              optional, word meanings shared by all units
  U1/
    passages.json             required
    words.tsv                 optional (omit when there are no word-list photos)
    lex_supplement.txt        optional
    phrases_supplement.txt    optional
  U2/
    ...
```

`build_reader.py` rebuilds every unit it finds, so a unit directory is the only
thing you add when appending.

## passages.json

```json
{
  "unit": "U1",
  "label": "U1",
  "unitTitle": "U1 课文逐段对照",
  "file": "U1-reader.html",
  "passages": [
    {
      "id": "A",
      "label": "Passage A",
      "title": "The Night Repair Shop",
      "titleZh": "夜间修理铺",
      "pages": [11, 12],
      "notes": ["缺页：p.13 未拍摄，其后的段落待补拍"],
      "paras": [
        {"n": 1, "page": 11, "en": "…", "zh": "…"},
        {"n": 2, "page": 11, "join": "11–12", "en": "…", "zh": "…"},
        {"n": 3, "page": 12, "en": "…", "zh": "…", "unclear": "第 2 行末词模糊"}
      ]
    }
  ]
}
```

| field | required | meaning |
| --- | --- | --- |
| `unit`, `label` | yes | unit name and the label shown in the page header and in badges |
| `unitTitle`, `file` | no | page heading and output file name (default `{unit}-reader.html`) |
| `passages[].id` | yes | short id; a single letter also becomes the paragraph id prefix (`a1`, `b2`) |
| `passages[].label`, `title`, `titleZh` | no | printed passage label, English title, Chinese title |
| `passages[].pages` | no | printed pages the passage was read from |
| `passages[].notes` | no | missing pages and other shooting notes, shown under the passage header |
| `paras[].n` | yes | printed paragraph number |
| `paras[].en` | yes | English text as printed (empty + `missing` renders a placeholder) |
| `paras[].zh` | no | Chinese translation, folded by default |
| `paras[].page`, `join`, `unclear`, `missing`, `id` | no | source page, cross-page span, blurry note, missing paragraph, explicit id |

## words.tsv

Ten tab-separated columns, one entry per line, printed order:

```
page  part  cat  level  head  ipa  pos  en  zh  note
```

`note` tokens, joined with `;`: `none` (the book prints no IPA), `cut` (the
photo cut the entry), `pg2=<page>` (the entry continues on that page).

## lexicon.json

Written by `import_lexicon.py`, read by `build_reader.py`. A JSON list of
entries:

```json
{"u": 1, "pt": 1, "c": "W", "pg": 14, "lv": 6, "h": "rewire",
 "p": "v.", "e": "to replace the wires …", "z": "重新布线",
 "ipa": "ˌriːˈwaɪə", "pg2": 15, "cut": true}
```

`u` unit number, `pt` part, `c` category, `pg` page, `lv` level
(`0` none, `6` ★, `7` *), `h` headword, `p` part of speech, `e` English
definition, `z` Chinese gloss, `ipa` optional, `pg2` / `cut` optional.
`build_reader.py` adds `re` (a regex that matches the phrase's inflected forms)
to every `P` entry.

## Supplements

`lex_supplement.txt` — meanings for words the textbook list does not cover:

```
lemma|pos|meaning[|pid=本句义][|pid=…]
```

`phrases_supplement.txt` — phrases not in the textbook list, five tab fields:

```
display<TAB>pos<TAB>meaning<TAB>pid=本句义|pid=…<TAB>regex
```

The regex is matched against a paragraph's lower-cased words joined by single
spaces. Lines starting with `#` are ignored in both files.

## Output

`OUT_DIR/<file>` per unit plus `OUT_DIR/manifest.json`:

```json
{"units": [{"unit": "U1", "id": 1, "label": "U1", "file": "U1-reader.html",
            "paragraphs": 3, "entries": {"W": 12, "P": 2, "N": 1},
            "supplementLex": 0, "supplementPhrases": 0, "bytes": 48631}],
 "lexiconEntries": 25}
```

Each page is a single self-contained file: no external scripts, styles, fonts
or images, and no machine paths.
