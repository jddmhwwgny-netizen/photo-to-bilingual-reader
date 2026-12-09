#!/usr/bin/env python3
"""Render the original sample "textbook photos" used to exercise this skill.

    python3 scripts/make_sample_photos.py --src examples/sample-src/sample_pages.json \
        --unit U1 --out examples/photos-unit1 --map examples/sample-src/photo_map_U1.json

The source JSON describes printed pages (passage pages and word-list pages).
Pages marked "photograph": false are skipped on purpose so the sample contains a
real missing page. File names are shuffled with a fixed seed, so the photos must
be ordered by the page number printed on them, not by file name.

Requires Pillow. Fonts are looked up in a candidate list; pass --font-dir to
override. The rendered photos are original sample content, not textbook pages.
"""
import argparse
import json
import os
import random
import re

from PIL import Image, ImageDraw, ImageFont

W, H = 1240, 1754
PAPER = (250, 248, 240)
INK = (28, 26, 22)
SOFT = (96, 90, 78)

LATIN_FONTS = ['Georgia.ttf', 'Times New Roman.ttf', 'Arial Unicode.ttf']
IPA_FONTS = ['Arial Unicode.ttf', 'Lucida Grande.ttf', 'Georgia.ttf']
CJK_FONTS = ['Arial Unicode.ttf', 'PingFang.ttc', 'Hiragino Sans GB.ttc']
FONT_DIRS = ['/System/Library/Fonts/Supplemental', '/Library/Fonts',
             '/usr/share/fonts/truetype/dejavu', '/usr/share/fonts']


def pick(name_list, font_dir):
    for d in ([font_dir] if font_dir else []) + FONT_DIRS:
        for n in name_list:
            p = os.path.join(d, n)
            if os.path.isfile(p):
                return p
    raise SystemExit('no usable font found for %s (try --font-dir)' % name_list[0])


class Fonts:
    def __init__(self, font_dir):
        self.latin = pick(LATIN_FONTS, font_dir)
        self.ipa = pick(IPA_FONTS, font_dir)
        self.cjk = pick(CJK_FONTS, font_dir)
        self.cache = {}

    def get(self, kind, size, bold=False):
        key = (kind, size, bold)
        if key not in self.cache:
            path = {'latin': self.latin, 'ipa': self.ipa, 'cjk': self.cjk}[kind]
            if bold and kind == 'latin':
                alt = os.path.join(os.path.dirname(path), 'Georgia Bold.ttf')
                if os.path.isfile(alt):
                    path = alt
            self.cache[key] = ImageFont.truetype(path, size)
        return self.cache[key]


SYMBOLS = '★☆→←'


def classify(ch):
    o = ord(ch)
    if ch in SYMBOLS:
        return 'ipa'
    if 0x0250 <= o <= 0x02FF or ch in 'ˈˌː':
        return 'ipa'
    if o >= 0x2E80:
        return 'cjk'
    return 'latin'


def runs(text):
    out = []
    for ch in text:
        k = classify(ch)
        if out and out[-1][0] == k:
            out[-1][1] += ch
        else:
            out.append([k, ch])
    return out


def measure(fonts, text, size, bold=False):
    return sum(fonts.get(k, size, bold).getlength(s) for k, s in runs(text))


def draw_text(fonts, draw, x, y, text, size, bold=False, fill=INK):
    for k, s in runs(text):
        f = fonts.get(k, size, bold)
        draw.text((x, y), s, font=f, fill=fill)
        x += f.getlength(s)
    return x


def wrap(fonts, text, size, width, bold=False):
    """Greedy wrap; breaks on spaces and between CJK characters."""
    units, buf = [], ''
    for ch in text:
        if ch == ' ':
            if buf:
                units.append(buf)
                buf = ''
            units.append(' ')
        elif classify(ch) == 'cjk':
            if buf:
                units.append(buf)
                buf = ''
            units.append(ch)
        else:
            buf += ch
    if buf:
        units.append(buf)

    lines, cur = [], ''
    for u in units:
        trial = cur + u
        if measure(fonts, trial.rstrip(), size, bold) <= width or not cur:
            cur = trial
        else:
            lines.append(cur.rstrip())
            cur = '' if u == ' ' else u
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def render_passage(fonts, page):
    img = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = 120
    d.text((110, y), 'UNIT %s' % page['unit'].lstrip('Uu'), font=fonts.get('latin', 26, True),
           fill=SOFT)
    y += 52
    d.text((110, y), page.get('passageLabel', 'Passage A'), font=fonts.get('latin', 24),
           fill=SOFT)
    y += 44
    y = draw_text(fonts, d, 110, y, page['title'], 40, bold=True) and y + 62
    d.line([(110, y), (W - 110, y)], fill=(200, 194, 180), width=2)
    y += 34

    body, lh = 31, 47
    for block in page['blocks']:
        num = block.get('para')
        if num is not None and not block.get('continue'):
            d.text((62, y), str(num), font=fonts.get('latin', 26, True), fill=SOFT)
        elif block.get('continue'):
            draw_text(fonts, d, 46, y, '%s→' % block['para'], 22, fill=SOFT)
        for line in wrap(fonts, block['text'], body, W - 110 - 150):
            draw_text(fonts, d, 150, y, line, body)
            y += lh
        y += 26
    draw_page_number(fonts, d, page['page'])
    return img


def render_words(fonts, page):
    img = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = 120
    d.text((110, y), 'UNIT %s' % page['unit'].lstrip('Uu'), font=fonts.get('latin', 26, True),
           fill=SOFT)
    y += 50
    y = draw_text(fonts, d, 110, y, 'Part %s' % page.get('partLabel', 'One'),
                  34, bold=True) and y + 54
    d.line([(110, y), (W - 110, y)], fill=(200, 194, 180), width=2)
    y += 30

    col_w = (W - 110 - 110 - 50) // 2
    col_x = [110, 110 + col_w + 50]
    cx, cy = 0, y
    size, lh = 25, 36

    def entry_lines(e):
        head = e['head'] + (' ' + e['level'] if e.get('level') else '')
        first = head + ('  /%s/' % e['ipa'] if e.get('ipa') else '') + \
            ('  ' + e['pos'] if e.get('pos') else '')
        lines = wrap(fonts, first, size, col_w, bold=True)
        rest = (e.get('en', '') + ('  ' + e['zh'] if e.get('zh') else '')).strip()
        lines += wrap(fonts, rest, size, col_w)
        return lines

    for sec in page['sections']:
        if cy + 60 > H - 150:
            cx, cy = 1, y
        cy = draw_text(fonts, d, col_x[cx], cy, sec['name'], 28, bold=True) and cy + 46
        for e in sec['entries']:
            lines = entry_lines(e)
            if cy + len(lines) * lh > H - 150 and cx == 0:
                cx, cy = 1, y
            for i, line in enumerate(lines):
                draw_text(fonts, d, col_x[cx], cy, line, size, bold=(i == 0))
                cy += lh
            cy += 16
        cy += 22
    draw_page_number(fonts, d, page['page'])
    return img


def draw_page_number(fonts, d, page_no):
    s = str(page_no)
    f = fonts.get('latin', 26)
    d.text(((W - f.getlength(s)) / 2, H - 110), s, font=f, fill=SOFT)


def photo_look(img, seed):
    rnd = random.Random(seed)
    noise = Image.effect_noise((W, H), 6).convert('L')
    img = Image.composite(img, Image.new('RGB', (W, H), (235, 232, 224)),
                          noise.point(lambda v: 255 if v > 118 else 240))
    return img.rotate(rnd.uniform(-0.5, 0.5), resample=Image.BICUBIC, expand=False,
                      fillcolor=(232, 229, 220))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--src', required=True)
    ap.add_argument('--unit', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--map', required=True, help='where to write the file-name → page key')
    ap.add_argument('--font-dir')
    args = ap.parse_args()

    with open(args.src, encoding='utf-8') as f:
        spec = json.load(f)['units'][args.unit]
    os.makedirs(args.out, exist_ok=True)
    fonts = Fonts(args.font_dir)

    rnd = random.Random(spec.get('seed', 1))
    numbers = rnd.sample(range(1000, 9000), 40)
    pages = [p for p in spec['pages'] if p.get('photograph', True)]
    names = ['IMG_%04d.png' % n for n in numbers[:len(pages)]]
    rnd.shuffle(names)

    mapping = {}
    for page, name in zip(pages, names):
        img = photo_look(render_passage(fonts, page) if page['kind'] == 'passage'
                         else render_words(fonts, page), page['page'])
        img.save(os.path.join(args.out, name))
        mapping[name] = {'unit': args.unit, 'page': page['page'], 'kind': page['kind']}

    with open(args.map, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
        f.write('\n')
    skipped = [p['page'] for p in spec['pages'] if not p.get('photograph', True)]
    print('%s: rendered %d photo(s) into %s' % (args.unit, len(pages), args.out))
    for name, meta in sorted(mapping.items(), key=lambda kv: kv[1]['page']):
        print('  p.%-4s %-8s %s' % (meta['page'], meta['kind'], name))
    if skipped:
        print('  intentionally not photographed: p.%s' % ', '.join(str(p) for p in skipped))
    print('map: %s' % args.map)


if __name__ == '__main__':
    main()
