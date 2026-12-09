#!/usr/bin/env python3
"""Build offline bilingual reader pages from transcribed textbook photos.

    python3 scripts/build_reader.py --work WORK_DIR --out OUT_DIR [--lexicon LEXICON.json]

WORK_DIR holds one sub-directory per unit:

    WORK_DIR/
      lex_common.txt            (optional, shared word-meaning supplements)
      U1/
        passages.json           (required)
        lex_supplement.txt      (optional)
        phrases_supplement.txt  (optional)

Every run rebuilds every unit found in WORK_DIR, so appending a unit is just
adding its directory and running again. Output is deterministic: the same inputs
produce byte-identical files, which is what makes re-importing a unit safe.
"""
import argparse
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lemma import TOKEN, lemma, tokenize  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), 'assets')

ABBREV = ['U.S.', 'U.S.A.', 'Mr.', 'Mrs.', 'Ms.', 'Dr.', 'Prof.', 'St.', 'No.', 'vs.',
          'etc.', 'e.g.', 'i.e.', 'Jr.', 'Sr.', 'Inc.', 'Ltd.', 'Co.', 'a.m.', 'p.m.']
SENT_SPLIT = re.compile(r'(?<=[.!?])[”"’\')\]]*\s+')

LEAD = ('每天 15 分钟：先读英文原文，遇到卡住的地方，再单独展开这一段的中文译文。'
        '中文默认收起。')
FOOTNOTE = ('英文正文按印刷页码、标题、栏序和段号还原；跨页段落已拼接，'
            '缺页或模糊处已标记。中文默认收起，点击每段下方的「展开中文译文」即可单独查看。')
PANEL_HINT = ('点击正文里的英文单词，先看教材词表释义，再看本句义；英文释义可展开。'
              '搜索支持英文原形、文中词形、短语和中文释义，中文命中同样会定位原文。'
              '默认查本单元词表，可切换全部单元词表，跨单元条目附「打开对应单元原文」链接。'
              '查词不会展开中文译文。')


def sentences(text):
    prot = text
    subs = []
    for i, a in enumerate(ABBREV):
        if a in prot:
            key = '\x01%d\x02' % i
            subs.append((key, a))
            prot = prot.replace(a, key)
    prot = re.sub(r'(\d)\.(\d)', lambda m: m.group(1) + '\x03' + m.group(2), prot)
    parts = [p for p in SENT_SPLIT.split(prot) if p.strip()]
    out = []
    for p in parts:
        for key, a in subs:
            p = p.replace(key, a)
        out.append(p.replace('\x03', '.').strip())
    if not out:
        out = [text.strip()]
    merged = []
    for p in out:
        if merged and merged[-1].count('(') > merged[-1].count(')'):
            merged[-1] = merged[-1] + ' ' + p
        else:
            merged.append(p)
    return merged


def parse_lex(path):
    """lemma|pos|meaning[|pid=本句义][|pid=…]"""
    d = {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            f = line.split('|')
            lm, pos, mean = f[0], f[1], f[2]
            s = {}
            for extra in f[3:]:
                if '=' not in extra:
                    raise SystemExit('bad override in %s: %r' % (path, extra))
                k, v = extra.split('=', 1)
                s[k.strip()] = v.strip()
            if lm in d:
                d[lm]['s'].update(s)
            else:
                d[lm] = {'p': pos, 'm': mean, 's': s}
    return d


def parse_phr(path):
    """display<TAB>pos<TAB>meaning<TAB>pid=本句义|pid=…<TAB>regex"""
    out = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            f = line.split('\t')
            if len(f) != 5:
                raise SystemExit('phrase line needs 5 tab fields: %r' % line)
            disp, pos, mean, ov, rx = f
            s = {}
            if ov.strip():
                for extra in ov.split('|'):
                    k, v = extra.split('=', 1)
                    s[k.strip()] = v.strip()
            re.compile(rx)
            out.append({'d': disp, 'p': pos, 'm': mean, 's': s, 're': rx})
    return out


def variants(t):
    v = {t, t + 's', t + 'es', t + 'ed', t + 'd', t + 'ing'}
    if t.endswith('e'):
        v.add(t[:-1] + 'ing')
        v.add(t[:-1] + 'ed')
    if t.endswith('y') and len(t) > 2 and t[-2] not in 'aeiou':
        v.add(t[:-1] + 'ies')
        v.add(t[:-1] + 'ied')
    if len(t) > 2 and t[-1] in 'ptbdgmnr' and t[-2] not in 'aeiou':
        v.add(t + t[-1] + 'ed')
        v.add(t + t[-1] + 'ing')
    return v


def phrase_re(head, inv, known):
    parts = []
    for t in head.lower().split():
        if t in ("one's", "one\u2019s"):
            parts.append(r"[\w'\u2019]+")
            continue
        lm = lemma(t, known)
        alts = variants(t) | inv.get(lm, set())
        parts.append('(?:' + '|'.join(sorted((re.escape(a) for a in alts),
                                            key=lambda a: (-len(a), a))) + ')')
    return r'\s+'.join(parts)


def unit_sort_key(name):
    m = re.search(r'(\d+)', name)
    return (0, int(m.group(1)), name) if m else (1, 0, name)


def unit_id(name, fallback):
    m = re.search(r'(\d+)', name)
    return int(m.group(1)) if m else fallback


def pid_prefix(passage, index):
    pid = str(passage.get('id') or '').strip()
    if pid.isalpha() and len(pid) <= 2:
        return pid.lower()
    return 'p%d' % (index + 1)


def esc(s):
    return html.escape(str(s), quote=True)


def load_passages(path):
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, dict) or 'passages' not in data:
        raise SystemExit('%s: expected an object with a "passages" list' % path)
    return data


def render_passage(passage, index, warnings, unit_name):
    prefix = pid_prefix(passage, index)
    label = passage.get('label') or ('Passage ' + str(passage.get('id') or index + 1))
    title = passage.get('title') or ''
    title_zh = passage.get('titleZh') or ''
    paras = passage.get('paras') or []
    if not paras:
        raise SystemExit('%s: passage %r has no paragraphs' % (unit_name, label))

    out = []
    out.append('<section class="passage passage-%s" id="passage-%s" aria-labelledby="%s-title">'
               % (prefix, prefix, prefix))
    out.append('  <header class="passage-head">')
    out.append('    <p class="passage-label">%s</p>' % esc(label))
    out.append('    <h2 id="%s-title">%s</h2>' % (prefix, esc(title)))
    if title_zh:
        out.append('    <p class="passage-zh">%s</p>' % esc(title_zh))
    words = sum(len(tokenize(p.get('en') or '')) for p in paras)
    first = paras[0].get('n', 1)
    last = paras[-1].get('n', len(paras))
    meta = '第 %s–%s 段 · %d 词' % (first, last, words)
    pages = passage.get('pages')
    if pages:
        meta += ' · p.%s' % ('–'.join(str(p) for p in [pages[0], pages[-1]]) if len(pages) > 1
                             else pages[0])
    out.append('    <p class="passage-meta">%s</p>' % esc(meta))
    notes = passage.get('notes') or []
    if notes:
        out.append('    <ul class="passage-notes">')
        for n in notes:
            out.append('      <li>%s</li>' % esc(n))
        out.append('    </ul>')
    out.append('  </header>')
    out.append('')

    seen_n = []
    for p in paras:
        n = p.get('n')
        if n is None:
            raise SystemExit('%s: a paragraph in %s has no "n"' % (unit_name, label))
        seen_n.append(n)
        pid = p.get('id') or ('%s%s' % (prefix, n))
        en = (p.get('en') or '').strip()
        zh = (p.get('zh') or '').strip()
        missing = bool(p.get('missing')) or not en
        cls = 'para para-missing' if missing else 'para'
        out.append('  <article class="%s" id="%s">' % (cls, esc(pid)))
        out.append('    <div class="num" aria-hidden="true">%s</div>' % esc(n))
        out.append('    <div class="content">')
        if missing:
            out.append('      <p class="en">（第 %s 段未拍摄，待补拍）</p>' % esc(n))
        else:
            out.append('      <p class="en">%s</p>' % esc(en))
        if zh:
            out.append('      <details class="zh-toggle">')
            out.append('        <summary><span class="when-closed">展开中文译文</span>'
                       '<span class="when-open">收起中文译文</span></summary>')
            out.append('        <div class="zh"><p>%s</p></div>' % esc(zh))
            out.append('      </details>')
        elif not missing:
            out.append('      <p class="flag">本段暂无译文</p>')
        if p.get('join'):
            out.append('      <p class="flag flag-join">跨页接段：p.%s</p>' % esc(p['join']))
        if p.get('unclear'):
            out.append('      <p class="flag">照片模糊：%s</p>' % esc(p['unclear']))
        out.append('    </div>')
        out.append('  </article>')
        out.append('')

    expected = list(range(seen_n[0], seen_n[0] + len(seen_n)))
    if seen_n != expected:
        warnings.append('%s %s: 段号不连续 %s' % (unit_name, label, seen_n))
    out.append('</section>')
    return '\n'.join(out), seen_n, paras


def build_unit(name, uid, work, lexicon, units_meta, file_pattern, warnings):
    udir = os.path.join(work, name)
    data = load_passages(os.path.join(udir, 'passages.json'))
    label = data.get('label') or name
    fname = data.get('file') or file_pattern.format(unit=name)
    units_meta[uid] = {'label': label, 'file': fname}

    sections, sent, para_text = [], {}, {}
    total = 0
    counts = []
    for i, passage in enumerate(data['passages']):
        sec, nums, paras = render_passage(passage, i, warnings, name)
        sections.append(sec)
        prefix = pid_prefix(passage, i)
        for p in paras:
            n = p.get('n')
            pid = p.get('id') or ('%s%s' % (prefix, n))
            en = (p.get('en') or '').strip()
            para_text[pid] = en
            toks = tokenize(en)
            rows, cur = [], 0
            for s in sentences(en):
                k = len(TOKEN.findall(s))
                if k == 0:
                    continue
                rows.append([cur, cur + k - 1, s])
                cur += k
            if cur != len(toks):
                rows = [[0, len(toks) - 1, en]] if toks else []
            sent[pid] = rows
        total += len(paras)
        counts.append('%s %d 段' % (passage.get('label') or ('Passage ' + str(passage.get('id') or i + 1)),
                                    len(paras)))

    known = set()
    for e in lexicon:
        if e.get('h'):
            known.add(str(e['h']).lower())
    for path in (os.path.join(work, 'lex_common.txt'), os.path.join(udir, 'lex_supplement.txt')):
        if os.path.isfile(path):
            known.update(parse_lex(path).keys())

    forms = {}
    for pid, txt in para_text.items():
        for t in tokenize(txt):
            low = t.lower().strip("-'’")
            forms[low] = lemma(t, known)

    lex = {}
    for path in (os.path.join(work, 'lex_common.txt'), os.path.join(udir, 'lex_supplement.txt')):
        if os.path.isfile(path):
            for k, v in parse_lex(path).items():
                if k in lex:
                    lex[k]['p'] = v['p']
                    lex[k]['m'] = v['m']
                    lex[k]['s'].update(v['s'])
                else:
                    lex[k] = v

    phr = []
    ppath = os.path.join(udir, 'phrases_supplement.txt')
    if os.path.isfile(ppath):
        phr = parse_phr(ppath)

    nav = []
    for i, passage in enumerate(data['passages']):
        prefix = pid_prefix(passage, i)
        plabel = passage.get('label') or ('Passage ' + str(passage.get('id') or i + 1))
        cls = ' class="jump-%s"' % prefix if i else ''
        nav.append('      <a%s href="#passage-%s">%s%s</a>'
                   % (cls, prefix, esc(plabel),
                      (' · ' + esc(passage['title'])) if passage.get('title') else ''))

    panel = '''    <div class="lx-search" id="lxSearch">
      <div class="lx-row">
        <label class="lx-lab" for="lxInput">查词</label>
        <input class="lx-input" id="lxInput" type="search" autocomplete="off" spellcheck="false"
               placeholder="英文原形 / 文中词形 / 短语 / 中文释义">
        <span class="lx-scope" id="lxScope" role="group" aria-label="搜索范围">
          <button type="button" data-scope="unit" aria-pressed="true">本单元词表</button>
          <button type="button" data-scope="all" aria-pressed="false">全部单元词表</button>
        </span>
        <button class="lx-btn" id="lxClear" type="button">清空</button>
      </div>
      <p class="lx-hint">%s</p>
      <div class="lx-res" id="lxRes" hidden></div>
    </div>
''' % PANEL_HINT

    title = data.get('unitTitle') or ('%s 课文逐段对照' % label)
    page = {
        'TITLE': '%s · 课文逐段对照' % label,
        'KICKER': '%s · 课文精读' % label,
        'H1': title,
        'LEAD': LEAD,
        'NAV': '\n'.join(nav),
        'COUNT': '共 %d 段 · %s' % (total, ' / '.join(counts)),
        'SEARCH_PANEL': panel,
        'PASSAGES': '\n'.join(sections),
        'FOOTER': '  <p>%s</p>\n  <p>共 %d 段：%s。</p>' % (FOOTNOTE, total, '，'.join(counts)),
    }
    return {'unit': name, 'uid': uid, 'file': fname, 'label': label, 'page': page,
            'forms': forms, 'sent': sent, 'lex': lex, 'phr': phr, 'paras': total}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work', required=True, help='directory with one sub-directory per unit')
    ap.add_argument('--out', required=True, help='directory for the generated HTML pages')
    ap.add_argument('--lexicon', help='lexicon JSON produced by import_lexicon.py (optional)')
    ap.add_argument('--file-pattern', default='{unit}-reader.html',
                    help='output file name pattern, default "{unit}-reader.html"')
    args = ap.parse_args()

    work = os.path.abspath(args.work)
    out = os.path.abspath(args.out)
    if not os.path.isdir(work):
        raise SystemExit('work dir not found: %s' % work)
    os.makedirs(out, exist_ok=True)

    names = sorted([d for d in os.listdir(work)
                    if os.path.isfile(os.path.join(work, d, 'passages.json'))], key=unit_sort_key)
    if not names:
        raise SystemExit('no unit directories with passages.json under %s' % work)

    lexicon = []
    if args.lexicon and os.path.isfile(args.lexicon):
        with open(args.lexicon, encoding='utf-8') as f:
            lexicon = json.load(f)
    elif args.lexicon:
        raise SystemExit('lexicon not found: %s' % args.lexicon)

    warnings = []
    units_meta = {}
    built = []
    for i, name in enumerate(names):
        built.append(build_unit(name, unit_id(name, i + 1), work, lexicon, units_meta,
                                args.file_pattern, warnings))

    # phrase regexes: use the forms actually seen in the entry's own unit
    inv_by_unit = {}
    for b in built:
        inv = {}
        for s, lm in b['forms'].items():
            inv.setdefault(lm, set()).add(s)
        inv_by_unit[b['uid']] = inv
    known = {str(e.get('h', '')).lower() for e in lexicon if e.get('h')}
    for e in lexicon:
        if e.get('c') == 'P' and e.get('h'):
            inv = inv_by_unit.get(e.get('u'), {})
            e['re'] = phrase_re(e['h'], inv, known)
            re.compile(e['re'])

    tpl = open(os.path.join(ASSETS, 'page_template.html'), encoding='utf-8').read()
    page_css = open(os.path.join(ASSETS, 'reader_page.css'), encoding='utf-8').read()
    engine_css = open(os.path.join(ASSETS, 'reader_engine.css'), encoding='utf-8').read()
    engine_js = open(os.path.join(ASSETS, 'reader_engine.js'), encoding='utf-8').read()

    manifest = {'units': [], 'lexiconEntries': len(lexicon)}
    for b in built:
        data = {'units': {str(k): v for k, v in units_meta.items()},
                'forms': b['forms'], 'sent': b['sent'],
                'supp': {'lex': b['lex'], 'phr': b['phr']},
                'tb': lexicon, 'unit': b['uid']}
        blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
        slots = dict(b['page'])
        slots.update({'PAGE_CSS': page_css, 'ENGINE_CSS': engine_css,
                      'DATA': blob, 'ENGINE_JS': engine_js})
        src = tpl
        for k, v in slots.items():
            src = src.replace('{{%s}}' % k, v)
        left = re.findall(r'\{\{[A-Z_]+\}\}', src)
        if left:
            raise SystemExit('unfilled template slots: %s' % sorted(set(left)))
        path = os.path.join(out, b['file'])
        with open(path, 'w', encoding='utf-8') as f:
            f.write(src)
        mine = [e for e in lexicon if e.get('u') == b['uid']]
        manifest['units'].append({
            'unit': b['unit'], 'id': b['uid'], 'label': b['label'], 'file': b['file'],
            'paragraphs': b['paras'],
            'entries': {'W': sum(1 for e in mine if e.get('c') == 'W'),
                        'P': sum(1 for e in mine if e.get('c') == 'P'),
                        'N': sum(1 for e in mine if e.get('c') == 'N')},
            'supplementLex': len(b['lex']), 'supplementPhrases': len(b['phr']),
            'bytes': len(src.encode('utf-8')),
        })
        print('%s -> %s · 段%d · 教材 W%d P%d N%d · 补充 lex%d phr%d · %d bytes'
              % (b['unit'], b['file'], b['paras'],
                 manifest['units'][-1]['entries']['W'], manifest['units'][-1]['entries']['P'],
                 manifest['units'][-1]['entries']['N'], len(b['lex']), len(b['phr']),
                 manifest['units'][-1]['bytes']))

    with open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write('\n')
    for w in warnings:
        print('WARN %s' % w)
    print('built %d unit(s), %d lexicon entr(ies) -> %s' % (len(built), len(lexicon), out))


if __name__ == '__main__':
    main()
