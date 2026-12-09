#!/usr/bin/env python3
"""Import one unit's transcribed word list into the shared lexicon.

    python3 scripts/import_lexicon.py --lexicon LEXICON.json --unit U1 --words U1/words.tsv

The word list is a 10-column TSV, one entry per line:

    page  part  cat  level  head  ipa  pos  en  zh  note

    page   printed page the entry was read from
    part   1 / 2 (Part One / Part Two)
    cat    W = word, P = phrase, N = proper name
    level  "" or "★" (CET-6) or "*" (beyond CET-6)
    head   headword exactly as printed
    ipa    IPA as printed; empty when the book prints none
    pos    part of speech as printed (e.g. "n.", "adj.")
    en     English definition as printed
    zh     Chinese gloss
    note   "none" = the book prints no IPA, "cut" = the photo cut this entry,
           "pg2=195" = the entry continues on page 195; join with ";"

Re-importing a unit replaces that unit's entries, so running it twice never
creates duplicates. Other units are left untouched.
"""
import argparse
import json
import os
import re
import sys

CATS = ('W', 'P', 'N')
CAT_ORDER = {'W': 0, 'P': 1, 'N': 2}
LEVELS = {'': 0, '★': 6, '*': 7, '6': 6, '7': 7}


def ipa_problem(s):
    """Return None if `s` looks like printable IPA, else a description."""
    for ch in s:
        o = ord(ch)
        if ch.isascii() and (ch.isalnum() or ch in "()[]/-.'’ "):
            continue
        if 0x00C0 <= o <= 0x02FF:
            continue
        if ch in 'ˈˌː':
            continue
        return 'unexpected character %r' % ch
    return None


def parse_note(note):
    flags = {'noipa': False, 'cut': False, 'pg2': None}
    for tok in (note or '').split(';'):
        tok = tok.strip()
        if not tok:
            continue
        if tok == 'none':
            flags['noipa'] = True
        elif tok == 'cut':
            flags['cut'] = True
        elif tok.startswith('pg2='):
            flags['pg2'] = int(tok[4:])
        else:
            raise SystemExit('unknown note token: %r' % tok)
    return flags


def read_words(path, unit):
    rows, problems, dups = [], [], []
    seen = {}
    with open(path, encoding='utf-8') as f:
        for ln, line in enumerate(f, 1):
            line = line.rstrip('\n')
            if not line.strip():
                continue
            if line.startswith('page\t'):
                continue
            f = line.split('\t')
            if len(f) != 10:
                problems.append('line %d: expected 10 tab fields, got %d' % (ln, len(f)))
                continue
            page, part, cat, level, head, ipa, pos, en, zh, note = [x.strip() for x in f]
            if not head:
                problems.append('line %d: empty head' % ln)
                continue
            if cat not in CATS:
                problems.append('line %d: cat must be W/P/N, got %r' % (ln, cat))
                continue
            if level not in LEVELS:
                problems.append('line %d: level must be "" / ★ / *, got %r' % (ln, level))
                continue
            try:
                page_i = int(page)
                part_i = int(part)
            except ValueError:
                problems.append('line %d: page/part must be integers' % ln)
                continue
            if ipa:
                bad = ipa_problem(ipa)
                if bad:
                    problems.append('line %d: ipa %r: %s' % (ln, ipa, bad))
                elif 'g' in ipa:
                    problems.append('line %d: ipa %r uses ASCII "g"; the book prints "ɡ" (U+0261)'
                                    % (ln, ipa))
            try:
                flags = parse_note(note)
            except SystemExit as e:
                problems.append('line %d: %s' % (ln, e))
                continue
            if flags['noipa'] and ipa:
                problems.append('line %d: note says "none" but ipa is filled' % ln)
            if flags['pg2'] is not None and flags['pg2'] < page_i:
                problems.append('line %d: pg2=%s is before page %s' % (ln, flags['pg2'], page_i))
            entry = {'u': unit, 'pt': part_i, 'c': cat, 'pg': page_i, 'lv': LEVELS[level],
                     'h': head, 'p': pos, 'e': en, 'z': zh}
            if ipa:
                entry['ipa'] = ipa
            if flags['pg2'] is not None:
                entry['pg2'] = flags['pg2']
            if flags['cut']:
                entry['cut'] = True
            key = (part_i, cat, head.lower())
            if key in seen:
                dups.append('line %d: duplicate of line %d (%s)' % (ln, seen[key], head))
            seen[key] = ln
            rows.append(entry)
    return rows, problems, dups


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lexicon', required=True)
    ap.add_argument('--unit', required=True, help='unit name, e.g. U1')
    ap.add_argument('--words', required=True)
    ap.add_argument('--tsv-out', help='default: lexicon path with .tsv extension')
    args = ap.parse_args()

    m = re.search(r'(\d+)', args.unit)
    if not m:
        raise SystemExit('--unit must contain a number, e.g. U1')
    uid = int(m.group(1))

    rows, problems, dups = read_words(args.words, uid)
    if problems:
        print('FAILED: %d problem(s) in %s' % (len(problems), args.words))
        for p in problems:
            print('  ' + p)
        sys.exit(1)
    if not rows:
        raise SystemExit('no entries read from %s' % args.words)

    # keep the last occurrence of a duplicated key, in file order
    dedup, index = [], {}
    for e in rows:
        key = (e['pt'], e['c'], e['h'].lower())
        if key in index:
            dedup[index[key]] = e
        else:
            index[key] = len(dedup)
            dedup.append(e)

    old = []
    if os.path.isfile(args.lexicon):
        with open(args.lexicon, encoding='utf-8') as f:
            old = json.load(f)
    kept = [e for e in old if e.get('u') != uid]
    previous = len(old) - len(kept)
    merged = kept + dedup
    merged.sort(key=lambda e: (e.get('u', 0), e.get('pt', 0), CAT_ORDER.get(e.get('c'), 9),
                               str(e.get('h', '')).lower()))

    # alphabetical check inside each (unit, part, cat) group
    groups = {}
    for e in dedup:
        groups.setdefault((e['pt'], e['c']), []).append(e['h'].lower())
    for (pt, cat), heads in sorted(groups.items()):
        if heads != sorted(heads):
            print('WARN %s part %d %s: heads are not in printed (alphabetical) order'
                  % (args.unit, pt, cat))

    os.makedirs(os.path.dirname(os.path.abspath(args.lexicon)), exist_ok=True)
    with open(args.lexicon, 'w', encoding='utf-8') as f:
        json.dump(merged, f, ensure_ascii=False, indent=1)
        f.write('\n')

    tsv = args.tsv_out or os.path.splitext(args.lexicon)[0] + '.tsv'
    with open(tsv, 'w', encoding='utf-8') as f:
        f.write('unit\tpart\tcat\tpage\tlevel\thead\tipa\tpos\ten\tzh\tnote\n')
        for e in merged:
            note = []
            if e.get('cut'):
                note.append('cut')
            if e.get('pg2') is not None:
                note.append('pg2=%s' % e['pg2'])
            if e['c'] == 'W' and not e.get('ipa'):
                note.append('none')
            f.write('\t'.join([
                'U%s' % e['u'], str(e['pt']), e['c'], str(e['pg']),
                {0: '', 6: '★', 7: '*'}.get(e.get('lv', 0), ''),
                e['h'], e.get('ipa', ''), e.get('p', ''), e.get('e', ''), e.get('z', ''),
                ';'.join(note)]) + '\n')

    nw = sum(1 for e in dedup if e['c'] == 'W')
    np_ = sum(1 for e in dedup if e['c'] == 'P')
    nn = sum(1 for e in dedup if e['c'] == 'N')
    print('%s: %d entr(ies) imported (W%d P%d N%d); replaced %d previous entr(ies) of this unit'
          % (args.unit, len(dedup), nw, np_, nn, previous))
    for d in dups:
        print('  duplicate kept last: %s' % d)
    noipa = [e['h'] for e in dedup if e['c'] == 'W' and not e.get('ipa')]
    if noipa:
        print('  words without IPA (%d): %s' % (len(noipa), ', '.join(noipa)))
    cut = [e['h'] for e in dedup if e.get('cut')]
    if cut:
        print('  cut by the photo, needs a re-shoot (%d): %s' % (len(cut), ', '.join(cut)))
    pg2 = ['%s(p.%s–%s)' % (e['h'], e['pg'], e['pg2']) for e in dedup if e.get('pg2') is not None]
    if pg2:
        print('  joined across pages (%d): %s' % (len(pg2), ', '.join(pg2)))
    print('lexicon: %s (%d entries) · tsv: %s' % (args.lexicon, len(merged), tsv))


if __name__ == '__main__':
    main()
