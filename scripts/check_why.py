#!/usr/bin/env python3
"""Validate written explanations (why/*.json) against the questions they explain.

usage: python3 scripts/check_why.py --in questions.json --out why.json
           [--sections course.yaml|course-src/|course.js] [--ids-from course.js ...]

--in   import_bank.py's questions.json, any list of questions, or {"sections": [...], "questions": [...]}
--out  explanations keyed by question id: {"ch4-tb043": {"why": "...", "sec": "4-2", "dup": "...", "doubt": "..."}}
       (the filled-in why_template.json)

Works for every question type. An explanation must be 70-420 characters, never name an option by
letter, and say something about its own question: one that shares no word or number with the stem
and options could sit under any question and is rejected. "doubt" notes are listed, not failed.
Exit 0 = clean, 1 = problems found."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from build_course import content_tokens, load_yaml_or_json

STRIP_RE = re.compile(r'</?[a-zA-Z][^>]*>')
LET = re.compile(
    r'(?i:\b(?:option|options|choice|choices|answer)\s+)\(?[A-H]\)?(?![\w\'’-])'
    r'|\([A-Ha-h]\)'
    r'|(?i:\bthe\s+(?:first|second|third|fourth|fifth|last)\s+(?:option|choice)\b)'
)
TAG_RE = re.compile(r'<(?!/?(b|i|sub|sup)\b)')
# Sentences that carry no information about any question.
BOILER_RE = re.compile(
    r'\b(?:correct|right|best) (?:answer|option|choice)\b.{0,40}$'
    r'|\bother (?:options|choices|answers|alternatives)\b.{0,30}\b(?:incorrect|wrong|not correct|false)\b'
    r'|\bas (?:discussed|explained|covered|shown|stated|defined) in (?:the |this )?(?:chapter|course|lecture|textbook|text|class|slides?|notes)\b'
    r'|\baccording to (?:the |this )?(?:chapter|course|lecture|textbook|text|slides?|notes)\b'
    r'|\bthis question (?:tests|checks|asks about|is about)\b'
    r'|\b(?:review|see|refer to) (?:the |your )?(?:chapter|textbook|notes|slides)\b'
    r'|\b(?:fundamental|important|key|basic) (?:concept|principle|idea) (?:in|of) (?:the |this )?(?:subject|field|course|chapter|topic)\b',
    re.I)


def _load_js(path):
    s = Path(path).read_text(encoding='utf-8')
    m = re.search(r'window\.COURSE\s*=\s*', s)
    if not m:
        return json.loads(s)
    try:
        return json.loads(s[m.end():].strip().rstrip(';').strip())
    except json.JSONDecodeError:
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
            f.write('var window={};\n' + s + '\nprocess.stdout.write(JSON.stringify(window.COURSE));')
            tmp = f.name
        out = subprocess.run(['node', tmp], capture_output=True, text=True, encoding='utf-8')
        os.unlink(tmp)
        if out.returncode:
            raise RuntimeError(f'Could not parse {path}: {out.stderr[:500]}')
        return json.loads(out.stdout)


def _load_ids(path):
    data = _load_js(path)
    if isinstance(data, list):
        return {x['id'] if isinstance(x, dict) else x for x in data}
    if isinstance(data, dict) and 'questions' in data:
        return {q['id'] for q in data['questions'] if q.get('id')}
    return set(data) if isinstance(data, dict) else set()


def _load_sections(path):
    p = Path(path)
    if p.suffix == '.js':
        return _load_js(p).get('sections', [])
    return load_yaml_or_json(p if p.is_dir() else p.parent).get('sections', [])


def _as_input(data):
    if isinstance(data, list):
        return {'questions': data}
    if 'questions' not in data and 'q' in data:
        return {**data, 'questions': data['q']}
    return data


def _question_text(q):
    """Everything a student sees in the question, for the 'is this about it?' test."""
    parts = [q.get('stem'), q.get('model'), q.get('work')]
    parts += [str(x) for x in (q.get('o') or [])] + [str(x) for x in (q.get('items') or [])]
    parts += [str(x) for pair in (q.get('pairs') or []) for x in pair]
    for p in q.get('parts') or []:
        parts += [p.get('label'), p.get('a'), p.get('unit')]
    if q.get('type') == 'cloze':
        parts.append(json.dumps(q.get('a'), ensure_ascii=False))
    return ' '.join(str(p) for p in parts if p is not None)


def is_generic(why, q):
    """Reason the explanation says nothing about this question, or None."""
    text = _question_text(q)
    if not text.strip():
        return None                    # nothing to compare with (old id-only input files)
    about = content_tokens(text)
    sentences = [s for s in re.split(r'(?<=[.!?؟。])\s+', STRIP_RE.sub('', why).strip()) if s]
    # "The correct answer is 20 because 5 × 4 = 20" is worth keeping: it uses the question's own facts
    rest = ' '.join(s for s in sentences if not BOILER_RE.search(s) or len(content_tokens(s) & about) >= 2)
    if not rest:
        return 'only filler ("this is the correct answer", "as covered in the chapter"): explain this question'
    if not content_tokens(rest) & about:
        return 'generic: shares no word or number with its question, so it could sit under any question'
    return None


def check_why(inp, out, extra_ids=None):
    inp = _as_input(inp)
    secs = {
        s['id'] if isinstance(s, dict) else s[0] if isinstance(s, (list, tuple)) else s
        for s in inp.get('sections') or []
    }
    ids = {q['id'] for q in inp.get('questions', [])}
    all_ids = ids | set(extra_ids or ())
    bad, seen = [], {}
    for q in inp.get('questions', []):
        qid = q['id']
        o = out.get(qid)
        if not o:
            bad.append((qid, 'missing'))
            continue
        if not isinstance(o, dict):
            bad.append((qid, 'must be an object: {"why": "..."}'))
            continue
        if not q.get('sec') and (o.get('sec') not in secs if secs else not o.get('sec')):
            bad.append((qid, 'needs sec from the sections list'))
        if o.get('doubt') is not None and not isinstance(o['doubt'], str):
            bad.append((qid, 'doubt must be a short note in words'))
        if q.get('secOnly'):
            continue
        w = o.get('why') or ''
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
        if '[?]' in w:
            bad.append((qid, 'has a [?] mark: resolve it, or say what is unclear in "doubt"'))
        if t.strip():
            why_generic = is_generic(w, q)
            if why_generic:
                bad.append((qid, why_generic))
        if o.get('dup'):
            if o['dup'] == qid:
                bad.append((qid, 'dup cannot point to itself'))
            elif o['dup'] not in all_ids:
                bad.append((qid, f'dup "{o["dup"]}" is not a known question id'))
        elif len(t) >= 70:
            first = seen.setdefault(re.sub(r'\W+', ' ', t).strip().lower(), qid)
            if first != qid:
                bad.append((qid, f'same explanation as {first}: write one for this question, or tag it dup'))
    for k in out:
        if k not in ids:
            bad.append((k, 'unknown id'))
    return len(ids), bad


def doubts(out):
    return [(k, v['doubt'].strip()) for k, v in out.items()
            if isinstance(v, dict) and isinstance(v.get('doubt'), str) and v['doubt'].strip()]


def main():
    ap = argparse.ArgumentParser(description='Validate why/*.json explanations against their questions.')
    ap.add_argument('--in', dest='inp', required=True, help='questions JSON (list, or {sections, questions})')
    ap.add_argument('--out', required=True, help='explanations JSON keyed by question id')
    ap.add_argument('--sections', help='course.yaml, course-src folder or course.js that lists the valid section ids')
    ap.add_argument('--ids-from', action='append', default=[], help='course.js or JSON file with more valid dup targets')
    args = ap.parse_args()

    inp = _as_input(json.loads(Path(args.inp).read_text(encoding='utf-8')))
    out = json.loads(Path(args.out).read_text(encoding='utf-8'))
    if args.sections:
        inp = {**inp, 'sections': _load_sections(args.sections)}
    extra_ids = set()
    for p in args.ids_from:
        extra_ids |= _load_ids(p)

    n_ids, bad = check_why(inp, out, extra_ids)
    print(os.path.basename(args.out), 'entries', len(out), 'of', n_ids, 'problems', len(bad))
    for b in bad[:40]:
        print('  ', *b)
    if len(bad) > 40:
        print(f'   … and {len(bad) - 40} more')
    dd = doubts(out)
    if dd:
        print(f'doubted answer keys {len(dd)} (check each one, then list them in the final report):')
        for k, note in dd:
            print('  ?', k, note)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
