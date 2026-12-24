#!/usr/bin/env python3
"""Validate written explanations (why/*.json) against input questions.

usage: python3 scripts/check_why.py --in in.json --out out.json [--ids-from course.js ...]
Exit 0 = clean, 1 = problems found."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

STRIP_RE = re.compile(r'<[^>]+>')
LET = re.compile(
    r'(?i:\b(?:option|options|choice|choices|answer)\s+)\(?[A-E]\)?\b'
    r'|\([A-Ea-e]\)'
    r'|(?i:\bthe\s+(?:first|second|third|fourth|fifth|last)\s+(?:option|choice)\b)'
)
TAG_RE = re.compile(r'<(?!/?(b|i|sub|sup)\b)')


def _load_ids(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'window\.COURSE\s*=\s*', s)
    if m:
        body = s[m.end():].strip().rstrip(';').strip()
        try:
            C = json.loads(body)
        except json.JSONDecodeError:
            js = s + '\nprocess.stdout.write(JSON.stringify(window.COURSE));'
            with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
                f.write('var window={};\n' + js)
                tmp = f.name
            out = subprocess.run(['node', tmp], capture_output=True, text=True, encoding='utf-8')
            os.unlink(tmp)
            if out.returncode:
                raise RuntimeError(f'Could not parse {path}: {out.stderr[:500]}')
            C = json.loads(out.stdout)
        return {q['id'] for q in C.get('questions', []) if q.get('id')}
    data = json.loads(s)
    if isinstance(data, list):
        return {x['id'] if isinstance(x, dict) else x for x in data}
    if isinstance(data, dict) and 'questions' in data:
        return {q['id'] for q in data['questions'] if q.get('id')}
    return set(data.keys()) if isinstance(data, dict) else set()


def check_why(inp, out, extra_ids=None):
    secs = {
        s['id'] if isinstance(s, dict) else s[0] if isinstance(s, (list, tuple)) else s
        for s in inp.get('sections', [])
    }
    ids = {q['id'] for q in inp.get('questions', [])}
    all_ids = ids | set(extra_ids or ())
    bad = []
    for q in inp.get('questions', []):
        qid = q['id']
        o = out.get(qid)
        if not o:
            bad.append((qid, 'missing'))
            continue
        if not q.get('sec'):
            if o.get('sec') not in secs:
                bad.append((qid, 'needs sec from the sections list'))
        if q.get('secOnly'):
            continue
        w = o.get('why', '')
        t = STRIP_RE.sub('', w)
        if len(t) < 70:
            bad.append((qid, 'why too short (<70 chars)'))
        if len(t) > 420:
            bad.append((qid, 'why too long (>420 chars)'))
        if LET.search(t):
            bad.append((qid, 'refers to an option by letter or position: options get shuffled'))
        if TAG_RE.search(w):
            bad.append((qid, 'only <b> <i> <sub> <sup> tags allowed'))
        if '—' in w:
            bad.append((qid, 'no em dashes'))
        if o.get('dup'):
            if o['dup'] == qid:
                bad.append((qid, 'dup cannot point to itself'))
            elif o['dup'] not in all_ids:
                bad.append((qid, f'dup "{o["dup"]}" is not a known question id'))
    for k in out:
        if k not in ids:
            bad.append((k, 'unknown id'))
    return len(ids), bad


def main():
    ap = argparse.ArgumentParser(description='Validate why/*.json explanations against input questions.')
    ap.add_argument('--in', dest='inp', required=True, help='Input questions JSON (with sections, questions)')
    ap.add_argument('--out', required=True, help='Explanations JSON keyed by question id')
    ap.add_argument('--ids-from', action='append', default=[], help='course.js or JSON file with valid dup target ids')
    args = ap.parse_args()

    inp = json.load(open(args.inp, encoding='utf-8'))
    out = json.load(open(args.out, encoding='utf-8'))
    extra_ids = set()
    for p in args.ids_from:
        extra_ids |= _load_ids(p)

    n_ids, bad = check_why(inp, out, extra_ids)
    label = os.path.basename(args.out)
    print(label, 'entries', len(out), 'of', n_ids, 'problems', len(bad))
    for b in bad[:40]:
        print('  ', *b)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
