#!/usr/bin/env python3
"""Static acceptance check for generated reader pages.

    python3 scripts/check_reader.py --out OUT_DIR

Verifies, per page: no external references, no machine paths, the data blob is
present and consistent with the markup, translations are folded by default,
paragraph numbers are contiguous, and every cross-unit link points at a file
that exists. Exits 1 when anything fails.
"""
import argparse
import json
import os
import re
import sys

ATTR = re.compile(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']')
MACHINE_PATH = re.compile(r'(/Users/|/home/|/tmp/|[A-Za-z]:\\\\|file://)')
BLOB = re.compile(r'window\.LXDATA=(\{.*?\});</script>', re.S)


def check_page(path, out, manifest_units):
    issues = []
    text = open(path, encoding='utf-8').read()

    for ref in ATTR.findall(text):
        if ref.startswith(('http://', 'https://', '//', 'file:')):
            issues.append('external reference: %s' % ref)
    if '@import' in text or '<link' in text:
        issues.append('stylesheet link/@import found; the page must be self-contained')
    m = MACHINE_PATH.search(text)
    if m:
        issues.append('machine path leaked into the page: %s' % m.group(1))

    mb = BLOB.search(text)
    if not mb:
        issues.append('window.LXDATA blob not found')
        return issues, None
    try:
        data = json.loads(mb.group(1))
    except Exception as e:  # noqa: BLE001
        issues.append('LXDATA is not valid JSON: %s' % e)
        return issues, None

    for key in ('forms', 'sent', 'supp', 'tb', 'unit', 'units'):
        if key not in data:
            issues.append('LXDATA missing key: %s' % key)
    if issues:
        return issues, data

    if str(data['unit']) not in data['units']:
        issues.append('unit %s is not listed in LXDATA.units' % data['unit'])
    for uid, meta in data['units'].items():
        if not os.path.isfile(os.path.join(out, meta.get('file', ''))):
            issues.append('cross-unit link target missing: %s' % meta.get('file'))

    ids = re.findall(r'<article class="para[^"]*" id="([^"]+)"', text)
    if len(ids) != len(set(ids)):
        issues.append('duplicate paragraph ids')
    for pid in ids:
        if pid not in data['sent']:
            issues.append('paragraph %s has no sentence data' % pid)
    for pid in data['sent']:
        if pid not in ids:
            issues.append('sentence data for unknown paragraph %s' % pid)

    if re.search(r'<details class="zh-toggle"[^>]*\sopen', text):
        issues.append('a translation is expanded by default')

    for sec in re.findall(r'<section class="passage[^"]*".*?</section>', text, re.S):
        nums = [int(n) for n in re.findall(r'<div class="num" aria-hidden="true">(\d+)</div>', sec)]
        if nums and nums != list(range(nums[0], nums[0] + len(nums))):
            issues.append('paragraph numbers not contiguous: %s' % nums)

    tb = data['tb']
    if not isinstance(tb, list):
        issues.append('LXDATA.tb must be a list')
    else:
        for e in tb:
            for k in ('u', 'c', 'h'):
                if k not in e:
                    issues.append('lexicon entry missing %s: %r' % (k, e))
                    break
    if not data['forms']:
        issues.append('LXDATA.forms is empty; word lookup will not work')

    if manifest_units is not None and str(data['unit']) not in manifest_units:
        issues.append('unit %s missing from manifest.json' % data['unit'])
    return issues, data


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    if not os.path.isdir(out):
        raise SystemExit('not a directory: %s' % out)

    mpath = os.path.join(out, 'manifest.json')
    manifest_units = None
    if os.path.isfile(mpath):
        with open(mpath, encoding='utf-8') as f:
            manifest_units = {str(u['id']) for u in json.load(f).get('units', [])}
    else:
        print('WARN manifest.json not found in %s' % out)

    pages = sorted(p for p in os.listdir(out) if p.endswith('.html'))
    if not pages:
        raise SystemExit('no .html pages in %s' % out)

    failed = 0
    for p in pages:
        issues, data = check_page(os.path.join(out, p), out, manifest_units)
        if issues:
            failed += 1
            print('FAIL %s' % p)
            for i in issues:
                print('  - %s' % i)
        else:
            print('PASS %s · unit %s · %d paragraphs · %d lexicon entries · %d bytes'
                  % (p, data['unit'], len(data['sent']), len(data['tb']),
                     os.path.getsize(os.path.join(out, p))))
    if failed:
        print('FAILED: %d of %d page(s) have problems' % (failed, len(pages)))
        sys.exit(1)
    print('ALL PASS: %d page(s)' % len(pages))


if __name__ == '__main__':
    main()
