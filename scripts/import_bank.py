#!/usr/bin/env python3
"""Import a question bank in one step: Word or JSON in, files build_course.py reads out.

usage:
  import_bank.py bank.docx --ch ch4 --out course-src/bank/ch4 [--profile auto|examview|generic]
      [--ref-file "materials/bank/Chapter 4.pdf"] [--pdf bank.pdf [--bbox bank.html] [--figures app/course/figures]]
  import_bank.py --from-json questions.json --ch ch4 --out course-src/bank/ch4

Writes four files to --out (build_course.py picks up bank/<name>/questions.json and exhibits.json):
  questions.json     every question, in course.js form (id, ch, type, stem, o, a, sec, diff, skill, origin, ref, ex)
  exhibits.json      {exhibit id: {label, img, html, alt}}
  why_template.json  {question id: {"why": "", "sec": "..."}}: fill it in and save it as why/<ch>.json,
                     then check it: check_why.py --in questions.json --out why/<ch>.json
  review_queue.json  [{id, reasons, page, stem}]: every question that needs checking against its source

Pages: --pdf finds each question in the rendered bank (pdftotext or PyMuPDF) and --figures also crops
the exhibits (Pillow). Without --pdf, pass --pages with {id: {"page": 12, "num": 34}}, or fill them in.

Ids are given by position, so never import over a bank students already use: the files are not
overwritten without --force. For extra questions, use a new folder and --start above the last number.

JSON input: a list of questions, or {"questions": [...], "exhibits": {...}}, or parse_bank.py's output.
Accepted names: stem/question/text, o/options/choices (list, or {"A": ...}), a/answer/ans/key (index
from 0, letter, true/false, or the option's own words), plus page, num, sec, diff, skill, why, ex.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import parse_bank
from build_course import _plain_text, fingerprint, load_yaml_or_json

LETTERS = 'ABCDEFGH'
SKILLS = {'definitional': 'Definition', 'definition': 'Definition', 'recall': 'Definition', 'knowledge': 'Definition',
          'remember': 'Definition', 'interpretive': 'Interpretation', 'interpretation': 'Interpretation',
          'comprehension': 'Interpretation', 'understand': 'Interpretation', 'applicative': 'Application',
          'application': 'Application', 'apply': 'Application', 'analytical': 'Analysis', 'analysis': 'Analysis',
          'analyze': 'Analysis', 'evaluate': 'Analysis'}
DIFFS = {'1': 1, '2': 2, '3': 3, '4': 3, '5': 3, 'easy': 1, 'basic': 1, 'moderate': 2, 'medium': 2, 'average': 2,
         'hard': 3, 'difficult': 3, 'challenging': 3}
REASONS = {
    'equation': 'has an equation: compare it with the source',
    'symbol': 'has a special symbol: compare it with the source',
    'embedded-object': 'has an embedded object that was not read',
    'text-in-drawing': 'some of its text was inside a drawing and was left out of the stem',
    'answer-recovered': 'the answer key was recovered from a stray letter',
    'answer-unreadable': 'the printed answer could not be matched to an option',
    'metadata-stripped': 'test-bank metadata was cut off the text',
    'table-in-stem': 'has a table inside the stem',
    'exhibit-label-not-found': 'names a figure or table that is not in the file',
    'exhibit-guessed': 'was linked to the nearest exhibit above it, not by label',
    'exhibit-missing': 'refers to an exhibit, and none was found',
}


def _first(d, *names):
    return next((d[n] for n in names if d.get(n) is not None), None)


# --------------------------------------------------------------------------- plain JSON -> the parser's shape
def _read_answer(ans, opts, qtype):
    """-> (type, answer) from an index, letter, list, true/false or the option's own words."""
    if isinstance(ans, dict):
        ans = _first(ans, 'letter', 'index', 'text')
    if isinstance(ans, bool):
        return ('tf', ans) if qtype == 'tf' or len(opts) < 2 else ('mcq', next((i for i, o in enumerate(opts) if fingerprint(o) == str(ans).lower()), None))
    if isinstance(ans, list):
        idx = [_read_answer(x, opts, None)[1] for x in ans]
        return 'multi', sorted(idx) if all(isinstance(i, int) for i in idx) else None
    if isinstance(ans, int):
        return qtype or 'mcq', ans
    s = str(ans or '').strip()
    if len(opts) < 2 and s.lower() in ('t', 'f', 'true', 'false'):
        return 'tf', s.lower().startswith('t')
    same = [i for i, o in enumerate(opts) if s and fingerprint(o) == fingerprint(s)]
    if len(same) == 1:
        return qtype or 'mcq', same[0]
    m = re.fullmatch(r'\(?([A-Ha-h])[.)]?', s)
    if m:
        return qtype or 'mcq', LETTERS.index(m.group(1).upper())
    many = re.fullmatch(r'[A-Ha-h](?:\s*(?:,|&|and)\s*[A-Ha-h])+', s)
    if many:
        return 'multi', sorted(LETTERS.index(x.upper()) for x in re.findall(r'\b[A-Ha-h]\b', s))
    return qtype or 'mcq', None


def normalise_json(data, ch):
    """Any accepted JSON shape -> {'q': [...], 'x': {...}, 'page_map': {...}}"""
    if isinstance(data, list):
        data = {'questions': data}
    if not isinstance(data, dict):
        raise SystemExit('error: the JSON must be a list of questions or an object with "questions"')
    raw = _first(data, 'q', 'questions')
    if not isinstance(raw, list):
        raise SystemExit('error: no list of questions found in the JSON')
    out = []
    for n, r in enumerate(raw, 1):
        if not isinstance(r, dict):
            raise SystemExit(f'error: question {n} is not an object')
        opts = _first(r, 'o', 'options', 'choices') or []
        if isinstance(opts, dict):
            opts = [opts[k] for k in sorted(opts)]
        opts = [str(o) for o in opts]
        ans, given = _first(r, 'a', 'answer', 'ans', 'key'), r.get('type')
        q = {k: v for k, v in r.items() if k not in ('question', 'text', 'options', 'choices', 'answer', 'ans', 'key')}
        q.update(n=n, stem=str(_first(r, 'stem', 'question', 'text') or '').strip(), flags=list(r.get('flags') or []),
                 meta=dict(r.get('meta') or {}))
        if given in (None, 'mcq', 'tf', 'multi'):
            q['type'], q['a'] = _read_answer(ans, opts, given)
            if q['type'] != 'tf':
                q['o'] = opts
            if q['a'] is None and ans not in (None, ''):
                q['flags'].append('answer-unreadable')
        out.append(q)
    x = _first(data, 'x', 'exhibits') or {}
    if isinstance(x, dict):
        x = [{'id': k, **v} for k, v in x.items()]
    return {'q': out, 'x': x, 'page_map': data.get('page_map') or {}}


# --------------------------------------------------------------------------- the parser's shape -> course files
def _section(ref, sec_map, sections):
    """A test bank's REF ('4-2 Demand', '4.2') as a section id."""
    m = re.match(r'\s*(\d+)\s*[-–.]\s*(\d+)', str(ref or ''))
    if not m:
        return None
    sec = f'{m.group(1)}-{m.group(2)}'
    sec = sec_map.get(sec, sec_map.get(str(ref).strip(), sec))
    return sec if sections is None or sec in sections else None


def _exhibit(x):
    label = x.get('label') or ''
    e = {'label': label} if label else {}
    img = x.get('src') or (x.get('img') if isinstance(x.get('img'), str) else None)
    if img:
        e['img'] = img
        e['alt'] = x.get('alt') or label or 'Exhibit'
    body = x.get('html') or ''.join(v if kind == 'tbl' else f'<p>{v}</p>' for kind, v in x.get('parts') or [])
    if body:
        e['html'] = body
    if x.get('after'):
        e['after'] = x['after']
    return e


def _broken(q):
    if q['type'] in ('mcq', 'tf', 'multi'):
        return parse_bank._is_bad(q)
    return False


def assign_ids(qs, ch, prefix='tb', start=1, keep=True):
    """Number the questions ch4-tb001, ch4-tb002, ... An id already in a JSON file is kept (keep=True)."""
    for i, q in enumerate(qs):
        if not (keep and q.get('id')):
            q['id'] = f'{ch}-{prefix}{start + i:03d}'


def convert(data, ch, ref_file='', origin='bank', sec_map=None, sections=None, pages=None, unsure=()):
    """-> (questions, exhibits, why template, review queue)"""
    sec_map = sec_map or {}
    pages = {**(data.get('page_map') or {}), **(pages or {})}
    exhibits = {x['id']: _exhibit(x) for x in data['x']}
    x_flags = {x['id']: set(x.get('flags') or []) | ({'no-crop'} if x.get('img') is True and not x.get('src') else set()) for x in data['x']}
    questions, why, queue, used = [], {}, [], set()
    for r in data['q']:
        qid = str(r['id'])
        if qid in used:
            raise SystemExit(f'error: question id {qid} appears twice')
        used.add(qid)
        reasons = [REASONS.get(f, f) for f in r.get('flags') or [] if f != 'incomplete']
        meta = r.get('meta') or {}
        q = {'id': qid, 'ch': r.get('ch') or ch, 'type': r['type'], 'stem': r['stem']}
        if q['ch'] != ch:
            raise SystemExit(f'error: question {qid} says chapter {q["ch"]}, but --ch is {ch}')
        for k in ('o', 'a', 'ox', 'parts', 'pairs', 'items', 'steps', 'work', 'model', 'points', 'plan', 'minutes', 'fixed',
                  'why', 'whyBy', 'dup'):
            if r.get(k) is not None and not (k == 'o' and r['type'] == 'tf'):
                q[k] = r[k]

        sec = r.get('sec') or _section(meta.get('REF'), sec_map, sections)
        if sec and (sections is None or sec in sections):
            q['sec'] = sec
        elif sections is not None:
            reasons.append(f'no section matches {meta.get("REF") or r.get("sec") or "it"}')
        diff = DIFFS.get(str(r.get('diff') or meta.get('DIF') or '').strip().lower())
        if diff:
            q['diff'] = diff
        skill = r.get('skill') or (meta.get('MSC') or '').strip()
        if skill:
            q['skill'] = SKILLS.get(skill.lower(), skill)

        q['origin'] = r.get('origin') or origin
        where = pages.get(qid) or {}
        given_ref = r.get('ref') if isinstance(r.get('ref'), dict) else {}
        page = _first(given_ref, 'page') or _first(where, 'page') or r.get('page')
        num = _first(where, 'num') or r.get('num')
        q['ref'] = {'file': given_ref.get('file') or ref_file, 'page': str(page or ''),
                    'item': given_ref.get('item') or (f'Q{num}' if num else '')}
        if given_ref.get('note'):
            q['ref']['note'] = given_ref['note']
        if pages and not page:
            reasons.append('was not found in the PDF, so its page is missing')
        if qid in unsure:
            reasons.append('its page is a best guess')

        ex = r.get('ex')
        if isinstance(r.get('img'), str) and not ex:      # a picture named on the question itself
            ex = f'{qid}-fig'
            exhibits[ex], x_flags[ex] = {'label': 'Figure', 'img': r['img'], 'alt': 'Figure for this question'}, set()
        if ex:
            q['ex'] = ex
            for x in [ex] if isinstance(ex, str) else ex:
                if x not in exhibits:
                    reasons.append(f'uses exhibit {x}, which does not exist')
                    continue
                name = exhibits[x].get('label') or x
                reasons.append(f'uses {name}: check it is the right one and can be read')
                if 'no-crop' in x_flags[x]:
                    reasons.append(f'{name} is a drawing with no image yet: crop it and set "img" in exhibits.json')
                if x_flags[x] & {'equation', 'symbol'}:
                    reasons.append(f'{name} has an equation or symbol')
        if r.get('img') is True:
            reasons.append('has a picture in its stem or options that is not in the app yet')
        if _broken(q):
            reasons.insert(0, 'INCOMPLETE: options or answer key missing; fix it before building')
        if '[?]' in json.dumps(q, ensure_ascii=False):
            reasons.insert(0, 'has a [?] mark where something could not be read')
        if r.get('doubt'):
            reasons.append(f'doubt: {r["doubt"]}')
        if r.get('review'):
            reasons += r['review'] if isinstance(r['review'], list) else [str(r['review'])]
        questions.append(q)
        if not q.get('why'):
            why[qid] = {'why': '', 'sec': q.get('sec', '')}
            if r.get('doubt'):
                why[qid]['doubt'] = str(r['doubt'])
        if reasons:
            item = {'id': qid, 'reasons': list(dict.fromkeys(reasons)), 'page': q['ref']['page'], 'stem': _plain_text(q['stem'])[:120]}
            if r.get('drawingText'):
                item['drawingText'] = r['drawingText']
            queue.append(item)
    return questions, exhibits, why, queue


def write_files(out, questions, exhibits, why, queue):
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (('questions.json', questions), ('exhibits.json', exhibits),
                       ('why_template.json', why), ('review_queue.json', queue)):
        (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('bank', nargs='?', help='.docx test bank')
    ap.add_argument('--from-json', metavar='FILE', help='questions you already have as JSON, instead of a .docx')
    ap.add_argument('--ch', required=True, help='chapter id in course.yaml, e.g. ch4')
    ap.add_argument('--out', required=True, help='output folder, e.g. course-src/bank/ch4')
    ap.add_argument('--profile', choices=parse_bank.PROFILES, default='auto', help='layout of the .docx (default: auto)')
    ap.add_argument('--ref-file', help='path shown as the source, relative to the course folder (default: the PDF or bank file name)')
    ap.add_argument('--pdf', help='the bank as a PDF: finds each question\'s page')
    ap.add_argument('--bbox', help='pdftotext -bbox-layout output for --pdf (made for you when omitted)')
    ap.add_argument('--figures', help='with --pdf: crop the exhibits into this folder (course/figures)')
    ap.add_argument('--pages', help='JSON with {question id: {"page", "num"}}, instead of --pdf')
    ap.add_argument('--sections', help='course.yaml or its folder: only use section ids that exist there')
    ap.add_argument('--sec-map', help='JSON that maps the bank\'s REF to your section ids: {"4-2": "4-3"}')
    ap.add_argument('--origin', default='bank', help='source id (default: bank)')
    ap.add_argument('--prefix', default='tb', help='letters in new ids: ch4-tb001 (default: tb)')
    ap.add_argument('--start', type=int, default=1, help='number of the first new id (default: 1)')
    ap.add_argument('--force', action='store_true', help='overwrite an earlier import (loses hand repairs)')
    a = ap.parse_args(argv)
    if bool(a.bank) == bool(a.from_json):
        ap.error('give either a .docx bank or --from-json FILE')
    if a.figures and not a.pdf:
        ap.error('--figures needs --pdf')

    out = Path(a.out)
    if (out / 'questions.json').exists() and not a.force:
        raise SystemExit(f'error: {out / "questions.json"} already exists. Import new questions into another folder with --start; '
                         'use --force only if nobody uses these ids yet.')
    read = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
    if a.from_json:
        data = normalise_json(read(a.from_json), a.ch)
        source = Path(a.from_json)
    else:
        source = Path(a.bank)
        if source.suffix.lower() == '.doc':
            raise SystemExit('error: convert the old .doc first: soffice --headless --convert-to docx "' + source.name + '"')
        data = parse_bank.parse_docx(str(source), a.ch, a.profile)
        print(f'profile {data["profile"]}')
        for line in data['log']:
            print(' ', line)

    # a .docx has no ids of its own, so --prefix and --start apply to all of it
    assign_ids(data['q'], a.ch, a.prefix, a.start, keep=bool(a.from_json))

    unsure = ()
    pages = read(a.pages) if a.pages else {}
    if a.pdf:
        import crops
        try:
            layout = crops.read_layout(a.pdf, a.bbox)
            found, unsure, missing = crops.locate(data['q'], layout)
            pages = {**crops.page_map(found), **pages}
            print(f'pages found {len(found)} of {len(data["q"])}')
            if a.figures:
                print('exhibits cropped', crops.crop_exhibits(a.pdf, layout, data, found, a.figures, a.ch))
        except (RuntimeError, ImportError) as e:
            raise SystemExit(f'error: {e}')

    sections = None
    if a.sections:
        p = Path(a.sections)
        sections = {str(s['id']) for s in load_yaml_or_json(p if p.is_dir() else p.parent).get('sections', [])}
    ref_file = a.ref_file or Path(a.pdf or source).name
    questions, exhibits, why, queue = convert(data, a.ch, ref_file, a.origin,
                                              read(a.sec_map) if a.sec_map else None, sections, pages, unsure)
    write_files(out, questions, exhibits, why, queue)
    broken = [q['id'] for q in questions if _broken(q)]
    print(f'wrote {out}: {len(questions)} questions, {len(exhibits)} exhibits, {len(why)} to explain, {len(queue)} to review')
    if broken:
        print(f'  ! {len(broken)} incomplete, fix them before building: ' + ', '.join(broken))
    if not a.ref_file:
        print(f'  note: ref.file is "{ref_file}"; pass --ref-file with its path inside the course folder')
    no_page = sum(1 for q in questions if not q['ref']['page'])
    if no_page:
        print(f'  note: {no_page} questions have no page yet, and check_course.py --strict needs one: use --pdf or --pages')
    return 0


if __name__ == '__main__':
    sys.exit(main())
