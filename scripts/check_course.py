#!/usr/bin/env python3
"""Validate a revision-app course.js (engine >= 3.1.0).

usage: check_course.py path/to/course/course.js [--strict] [--baseline old-course.js]

Prints every problem found and exits 1 if there are any. --strict also
requires every question to have origin + ref.file, every chapter to have
notes and at least one figure (figure.fig or img) in every <h3> section, and
no [?] mark (text somebody could not read) left where students can see it.

--baseline compares with the course.js students have now. Progress is stored
under question and card ids, so these are errors: an id that disappeared, a
question whose type or answer changed, a card id that now holds another card.
Allow a deliberate change with --allow-remove ID (question or card),
--allow-answer-fix ID (question) or --allow-card-change ID (card).
"""
import argparse
import html as _html
import json
import os
import re
import subprocess
import sys
import tempfile

from build_course import _correct_text, fingerprint

TYPES = {'mcq', 'tf', 'multi', 'num', 'cloze', 'match', 'order', 'short', 'essay'}
KNOWN_COURSE_KEYS = {
    'id', 'code', 'title', 'shortTitle', 'subtitle', 'term', 'updated', 'build',
    'theme', 'sources', 'defaultOrigin', 'tour', 'layout', 'labs', 'exam', 'mock',
    'sync', 'chapterWord', 'cardsLabel', 'cardsShort', 'cardKinds', 'howto',
    'essayMinutes', 'figures', 'showIssues', 'chapters', 'sections', 'notes',
    'cards', 'exhibits', 'questions', 'papers', 'formulas', 'frameworks', 'essay',
    'searchAliases', 'searchTests', 'secAlias', 'credits', 'attribution',
}
DEMO_TITLE_MARKERS = ('demo101', 'applied decision science', 'sample course')


def load(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'window\.COURSE\s*=\s*', s)
    if not m:
        sys.exit('course.js must assign window.COURSE = {...}')
    body = s[m.end():].strip().rstrip(';').strip()
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        # Hand-written JS (unquoted keys, template strings): evaluate with node if available.
        js = s + '\nprocess.stdout.write(JSON.stringify(window.COURSE));'
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
            f.write('var window={};\n' + js)
            tmp = f.name
        out = subprocess.run(['node', tmp], capture_output=True, text=True, encoding='utf-8')
        os.unlink(tmp)
        if out.returncode:
            sys.exit('Could not parse course.js:\n' + out.stderr[:2000])
        return json.loads(out.stdout)


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _plain_text(h):
    t = _html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))
    return re.sub(r'\s+', ' ', t).strip()


def _credit_name_problem(name):
    """Return an error string if name is not plain-text person text, else None."""
    if not isinstance(name, str) or not name.strip():
        return 'name must be a non-empty string'
    if re.search(r'<[^>]*>', name) or '<' in name or '>' in name:
        return 'name must be plain text (no HTML)'
    if '@' in name:
        return 'name must not contain an email address'
    digits = re.sub(r'\D', '', name)
    if len(digits) >= 7 or re.search(r'\+?\d[\d\s().-]{5,}\d', name):
        return 'name must not contain a phone number'
    return None


_PROSE_STRIP_RES = (
    re.compile(r'<figure\b.*?</figure>', re.S | re.I),
    re.compile(r'<table\b.*?</table>', re.S | re.I),
    re.compile(r'<details\b.*?</details>', re.S | re.I),
    re.compile(r'<footer\b.*?</footer>', re.S | re.I),
)
_H4_SPLIT_RE = re.compile(r'(<h4\b[^>]*>.*?</h4>)', re.S | re.I)
_COMMENT_RE = re.compile(r'<!--.*?-->', re.S)
_TAG_RE = re.compile(r'<(/?)([a-zA-Z][\w:-]*)([^>]*)>', re.S)
_VOID_TAGS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
              'link', 'meta', 'param', 'source', 'track', 'wbr'}
_FIG_RE = re.compile(r'<figure\b.*?</figure>', re.S | re.I)
_LEDE_RE = re.compile(r'<p\b[^>]*\bclass\s*=\s*["\'][^"\']*\blede\b[^"\']*["\'][^>]*>(.*?)</p>', re.S | re.I)
_CHATTER_RES = (
    ('Coverage', re.compile(r'\bCoverage\b')),
    ('minutes', re.compile(r'\bminutes\b', re.I)),
    ('slide coverage', re.compile(r'slide coverage', re.I)),
    ("From … 's", re.compile(r"\bFrom\s[^.<>\n]{1,40}?['’]s\b")),
    ('slides N–M', re.compile(r'\bslides?\s*\d+\s*[–—-]\s*\d+', re.I)),
)


def _section_span(html_text, sid):
    """(start, end) of the <h3 id="s-<sid>"> section, up to the next <h3>."""
    m = re.search(r'<h3\b[^>]*\bid\s*=\s*["\']s-' + re.escape(str(sid)) + r'["\'][^>]*>', html_text or '', re.I)
    if not m:
        return None
    nxt = re.search(r'<h3\b', (html_text)[m.end():], re.I)
    return m.start(), (m.end() + nxt.start()) if nxt else len(html_text)


def _prose_words(fragment):
    txt = _COMMENT_RE.sub(' ', fragment or '')
    for rx in _PROSE_STRIP_RES:
        txt = rx.sub(' ', txt)
    return len(_plain_text(txt).split())


def _beat_chunks(body):
    """'intro', then one chunk per <h4>, labelled by its id."""
    parts = _H4_SPLIT_RE.split(body or '')
    out = [('intro', parts[0])]
    for i in range(1, len(parts), 2):
        m = re.search(r'\bid\s*=\s*(?:"([^"]+)"|\'([^\']+)\')', parts[i])
        out.append(((m.group(1) or m.group(2)) if m else '<h4 without id>',
                    parts[i + 1] if i + 1 < len(parts) else ''))
    return out


def _class_attr(attrs):
    m = re.search(r'\bclass\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs)
    if not m:
        return ''
    return m.group(1) if m.group(1) is not None else (m.group(2) or '')


def _qcheck_placements(body):
    """[(qid, ok)]; ok when the qcheck div is a top-level sibling right after an allowed element."""
    body = _COMMENT_RE.sub(' ', body or '')
    out, stack, prev, pos = [], [], None, 0
    for m in _TAG_RE.finditer(body):
        txt = body[pos:m.start()]
        if txt.strip():
            prev = ('text',)
        pos = m.end()
        closing, tag, attrs = bool(m.group(1)), m.group(2).lower(), m.group(3)
        if closing:
            cls = stack.pop()[1] if stack and stack[-1][0] == tag else ''
            prev = ('close', tag, cls)
            continue
        cls = _class_attr(attrs)
        if tag == 'div' and 'qcheck' in cls.split():
            qm = re.search(r'\bdata-q\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs)
            qid = (qm.group(1) if qm and qm.group(1) is not None else (qm.group(2) if qm else '')) or '?'
            ok = (not stack and prev is not None and prev[0] == 'close' and (
                prev[1] in ('p', 'ul', 'ol', 'table', 'figure')
                or (prev[1] == 'details' and 'try' in prev[2].split())))
            out.append((qid, ok))
        if attrs.rstrip().endswith('/') or tag in _VOID_TAGS:
            prev = ('other',)
            continue
        stack.append((tag, cls))
    return out


_NUM_RE = re.compile(r'([-−])?(?<![\w.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?![\d]|,\d{3})\s*(%|per\s?cent\b)?', re.I)


def _numbers(text):
    """[(value, is a percentage)] for every number printed in the text: 2,040 · −3.5 · 25% · .25"""
    return [(float(m.group(2).replace(',', '')) * (-1 if m.group(1) else 1), bool(m.group(3))) for m in _NUM_RE.finditer(text)]


def _prints_answer(numbers, part):
    """True when a number in the text is this part's answer, also as 25% for 0.25 or 0.25 for 25%."""
    a = part.get('a')
    if not _is_num(a):
        return False
    is_pct = bool(re.search(r'%|per\s?cent', str(part.get('unit') or ''), re.I))

    def same(x, y):
        # a printed 3 before a dash ("5-3") reads as negative, so a positive answer ignores the sign
        return any(abs(v - y) <= 1e-9 * max(1, abs(y)) for v in ((x, abs(x)) if y > 0 else (x,)))

    for v, pct in numbers:
        if same(v, a):
            return True
        if pct and not is_pct and same(v / 100, a):
            return True
        if not pct and is_pct and same(v * 100, a):
            return True
    return False


def _spoiled_check(body, qid, q):
    """True when every part's answer is printed in the section text above this check (plan 11)."""
    m = re.search(r'data-q\s*=\s*["\']' + re.escape(qid) + r'["\']'
                  r'|<!--\s*check:' + re.escape(qid) + r'\s*-->', body or '', re.I)
    if not m:
        return False
    numbers = _numbers(_plain_text(body[:m.start()]))
    parts = [p for p in (q.get('parts') or [{'a': q.get('a'), 'unit': q.get('unit')}]) if isinstance(p, dict)]
    return bool(parts) and all(_prints_answer(numbers, p) for p in parts)


# --------------------------------------------------------------------------- [?] marks
_UNSURE_RE = re.compile(r'\[\s*\?\s*\]')


def _unsure_places(C):
    """Where a [?] mark is left in text students can see."""
    def walk(val, where):
        if isinstance(val, str):
            if _UNSURE_RE.search(val):
                yield where
        elif isinstance(val, dict):
            for k, v in val.items():
                yield from walk(v, f'{where}.{k}')
        elif isinstance(val, list):
            for i, v in enumerate(val):
                name = v.get('id') if isinstance(v, dict) else None
                yield from walk(v, f'{where} {name}' if name else f'{where}[{i}]')

    for key in ('notes', 'questions', 'cards', 'exhibits', 'formulas', 'frameworks', 'essay', 'papers', 'sections', 'howto'):
        yield from walk(C.get(key), key)


# --------------------------------------------------------------------------- --baseline
_SMALL_WORDS = frozenset('a an the of to in on for and or is are was were be by with from at as it its that this what how'.split())


def _word_set(text):
    words = set(re.findall(r'\w+', _plain_text(text).casefold()))
    return (words - _SMALL_WORDS) or words


def _similar(a, b):
    a, b = _word_set(a), _word_set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def _answer_change(old, new):
    """What changed in the answer key, or None. Rewording and reordering options is not a new answer."""
    t = old.get('type', 'mcq')
    if t != new.get('type', 'mcq'):
        return f'type changed {t} -> {new.get("type", "mcq")}'
    fp = lambda v: fingerprint(json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
    if t in ('mcq', 'multi'):
        was, now = _correct_text(old), _correct_text(new)
        if fingerprint(was) == fingerprint(now):
            return None
        opts = {fingerprint(o) for o in old.get('o') or []}
        listed = [new['a']] if _is_int(new.get('a')) else new.get('a') or []
        texts = {fingerprint(new['o'][i]) for i in listed if _is_int(i) and 0 <= i < len(new.get('o') or [])}
        old_right = [old['a']] if _is_int(old.get('a')) else old.get('a') or []
        right = {fingerprint(old['o'][i]) for i in old_right if _is_int(i) and 0 <= i < len(old.get('o') or [])}
        if old.get('a') == new.get('a') and not (texts - right) & opts:
            return None                      # same position, wording corrected
        return f'answer changed "{_plain_text(was)[:50]}" -> "{_plain_text(now)[:50]}"'
    if t == 'tf':
        return None if old.get('a') == new.get('a') else f'answer changed {old.get("a")} -> {new.get("a")}'
    if t == 'num':
        nums = lambda q: [p.get('a') for p in q.get('parts') or [{'a': q.get('a')}] if isinstance(p, dict)]
        was, now = nums(old), nums(new)
        ok = len(was) == len(now) and all(x == y or (_is_num(x) and _is_num(y) and abs(x - y) <= 1e-9 * max(1, abs(x)))
                                          for x, y in zip(was, now))
        return None if ok else f'answers changed {was} -> {now}'
    if t == 'cloze':
        blanks = lambda q: [{fingerprint(x) for x in (b if isinstance(b, list) else [b])} for b in q.get('a') or []]
        was, now = blanks(old), blanks(new)
        ok = len(was) == len(now) and all(x <= y for x, y in zip(was, now))      # accepting more spellings is fine
        return None if ok else 'accepted answers changed'
    if t == 'match':
        was = {fp(p[0]): fp(p[1]) for p in old.get('pairs') or [] if len(p) == 2}
        now = {fp(p[0]): fp(p[1]) for p in new.get('pairs') or [] if len(p) == 2}
        moved = [k for k in was if k in now and now[k] != was[k] and now[k] in was.values()]
        return 'pairs changed' if moved else None
    if t == 'order':
        was, now = [fp(x) for x in old.get('items') or []], [fp(x) for x in new.get('items') or []]
        return 'order changed' if was != now and sorted(was) == sorted(now) else None
    return None


def compare_baseline(old, new, allow_remove=(), allow_answer=(), allow_card=()):
    """-> (problems, warnings, summary line)"""
    P, W = [], []
    if old.get('id') != new.get('id'):
        P.append(f'baseline: course id changed {old.get("id")!r} -> {new.get("id")!r}; all progress is stored under it')
    oq = {q['id']: q for q in old.get('questions') or [] if q.get('id')}
    nq = {q['id']: q for q in new.get('questions') or [] if q.get('id')}
    built = ('beat', 'dup')                                     # written by the build, not by an author
    strip = lambda q: {k: v for k, v in q.items() if k not in built}
    changed = 0
    for qid, q in oq.items():
        if qid not in nq:
            if qid not in allow_remove:
                P.append(f'baseline: question {qid} was removed (its progress is lost)')
            continue
        changed += strip(q) != strip(nq[qid])
        what = _answer_change(q, nq[qid])
        if what and qid not in allow_answer:
            P.append(f'baseline: question {qid}: {what} (use --allow-answer-fix {qid} if the old key was wrong)')
        elif not what and _similar(q.get('stem'), nq[qid].get('stem')) < 0.2:
            W.append(f'baseline: question {qid}: the stem is almost entirely different; is it still the same question?')

    oc = {str(c['id']): c for c in old.get('cards') or [] if c.get('id')}
    nc = {str(c['id']): c for c in new.get('cards') or [] if c.get('id')}
    moved_to = {str(a): cid for cid, c in nc.items() for a in c.get('aliases') or []}
    owner = {}
    for cid, c in oc.items():
        owner.setdefault((c.get('ch'), fingerprint(c.get('front'))), cid)
    for cid, c in oc.items():
        if cid not in nc:
            if cid not in moved_to and cid not in allow_remove:
                P.append(f'baseline: card {cid} was removed ("{_plain_text(c.get("front"))[:50]}")')
            continue
        front = nc[cid].get('front')
        if cid in allow_card or fingerprint(front) == fingerprint(c.get('front')):
            continue
        other = owner.get((nc[cid].get('ch'), fingerprint(front)))
        was_now = f'"{_plain_text(c.get("front"))[:40]}" -> "{_plain_text(front)[:40]}"'
        if other and other != cid:
            P.append(f'baseline: card {cid} now holds the card that was {other}: {was_now}. Ids have shifted')
        elif _similar(c.get('front'), front) < 0.4:
            P.append(f'baseline: card {cid} is now a different card: {was_now} (give the new card a new id)')

    alias = new.get('secAlias') or {}
    now_secs = {str(s.get('id')) for s in new.get('sections') or []}
    for s in old.get('sections') or []:
        sid = str(s.get('id'))
        if sid not in now_secs and sid not in alias:
            W.append(f'baseline: section {sid} is gone and nothing lists it under `merged`, so its Seen mark and old links are lost')
    summary = (f'baseline: +{len(nq.keys() - oq.keys())} added, ~{changed} changed, -{len(oq.keys() - nq.keys())} removed (questions); '
               f'+{len(nc.keys() - oc.keys())}/-{len(oc.keys() - nc.keys())} (cards)')
    return P, W, summary


def _meta_attr(html_str, attr_name, attr_val):
    for m in re.finditer(r'<meta\b([^>]*)>', html_str, re.I):
        attrs = m.group(1)
        kv = {}
        for am in re.finditer(r'([a-zA-Z0-9:_-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs):
            kv[am.group(1).lower()] = am.group(2) if am.group(2) is not None else (am.group(3) or '')
        if kv.get(attr_name, '').lower() == attr_val.lower():
            return kv.get('content', '').strip()
    return None


def _course_js(path):
    return os.path.join(path, 'course', 'course.js') if os.path.isdir(path) else path


def _id_list(values):
    return {i for v in values for i in re.split(r'[,\s]+', v) if i}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('path', help='course.js, or the app folder')
    ap.add_argument('--strict', action='store_true')
    ap.add_argument('--baseline', metavar='OLD', help='the course.js (or app folder) students have now')
    ap.add_argument('--allow-remove', action='append', default=[], metavar='ID', help='question or card id removed on purpose')
    ap.add_argument('--allow-answer-fix', action='append', default=[], metavar='ID', help='question whose answer key was corrected')
    ap.add_argument('--allow-card-change', action='append', default=[], metavar='ID', help='card rewritten on purpose')
    args = ap.parse_args()
    path, strict = _course_js(args.path), args.strict
    C = load(path)
    P, W = [], []

    for k in ('id', 'code', 'title', 'chapters', 'questions'):
        if not C.get(k):
            P.append(f'course: missing "{k}"')
    if C.get('id') and not re.fullmatch(r'[a-z0-9_-]{1,40}', C['id']):
        P.append('course: id must be lowercase letters/digits/-/_ (max 40)')
    chs = {c.get('id') for c in C.get('chapters', [])}
    for c in C.get('chapters', []):
        if 'defaultOff' in c and not isinstance(c.get('defaultOff'), bool):
            P.append(f'chapter {c.get("id")}: defaultOff must be a boolean')
    if C.get('chapters') and all(c.get('defaultOff') is True for c in C.get('chapters', [])):
        P.append('chapters: at least one chapter must stay enabled (not all defaultOff: true)')
    ex_cfg = C.get('exam')
    if isinstance(ex_cfg, dict):
        if 'id' in ex_cfg and (not isinstance(ex_cfg['id'], str) or not ex_cfg['id'].strip()):
            P.append('exam.id: must be a non-empty string')
        if 'time' in ex_cfg and not isinstance(ex_cfg['time'], str):
            P.append('exam.time: must be a string')
        if 'chapters' in ex_cfg and ex_cfg['chapters'] is not None:
            if not isinstance(ex_cfg['chapters'], list) or not all(isinstance(x, str) and x in chs for x in ex_cfg['chapters']):
                P.append('exam.chapters: must be a list of valid chapter ids')
    secs = {s.get('id'): s for s in C.get('sections', [])}
    exh = C.get('exhibits', {}) or {}
    srcs = {s['id'] for s in (C.get('sources') or [])} or {'bank', 'slides', 'notes', 'past', 'ai'}
    notes = C.get('notes', {}) or {}
    figdir = os.path.join(os.path.dirname(os.path.abspath(path)), 'figures')

    # sections must exist as anchors in notes
    for sid, s in secs.items():
        if s.get('ch') not in chs:
            P.append(f'section {sid}: unknown chapter {s.get("ch")}')
        elif notes.get(s['ch']) and f'id="s-{sid}"' not in notes[s['ch']]:
            P.append(f'section {sid}: no <h3 id="s-{sid}"> in notes.{s["ch"]}')

    # exhibits: existence, missing image files, and junk PDF-extracted text
    for xid, x in exh.items():
        if not (x.get('img') or x.get('html')):
            P.append(f'exhibit {xid}: needs img or html')
        if x.get('img') and not isinstance(x['img'], str):
            P.append(f'exhibit {xid}: img must be a file name (got {x["img"]!r})')
            x = {**x, 'img': None}
        if x.get('img') and not re.match(r'^(https?:|data:|/)', x['img']) and os.path.isdir(figdir) \
           and not os.path.exists(os.path.join(figdir, x['img'])):
            P.append(f'exhibit {xid}: figure file missing: {x["img"]}')
        for field in ('html', 'after'):
            raw = x.get(field) or ''
            if not raw:
                continue
            txt = _plain_text(raw)
            if not txt:
                continue
            no_urls = re.sub(r'https?://\S+', '', txt)
            if re.search(r'[a-z][A-Z][a-z]', no_urls):
                P.append(f'exhibit {xid} ({field}): glued words in text: {txt[:80]!r}')
            elif re.search(r'\S{25,}', no_urls):
                P.append(f'exhibit {xid} ({field}): unbroken 25+ char run in text: {txt[:80]!r}')
            elif x.get('img') and field == 'html' and '<table' not in raw.lower():
                # Text sitting above/beside an image must be a real introducing sentence
                if not re.match(r'^[A-Z]', txt) or len(txt.split()) < 6 or re.search(r'[0-9][A-Z]{2,}|[A-Z]{2}[a-z]', no_urls):
                    P.append(f'exhibit {xid} ({field}): junk non-sentence text alongside image: {txt[:80]!r}')

    # cards: ids present and unique
    card_ids = set()
    for i, c in enumerate(C.get('cards') or []):
        cid = c.get('id')
        if not isinstance(cid, str) or not cid.strip():
            P.append(f'card #{i+1}: missing id')
        elif cid in card_ids:
            P.append(f'card {cid}: duplicate id')
        else:
            card_ids.add(cid)
        if c.get('ch') and c['ch'] not in chs:
            P.append(f'card {cid or "#" + str(i+1)}: unknown chapter {c["ch"]}')

    seen = set()
    counts = {}
    all_q = {q.get('id'): q for q in C.get('questions', []) if q.get('id')}
    for i, q in enumerate(C.get('questions', [])):
        qid = q.get('id') or f'#{i+1}'
        t = q.get('type', 'mcq')

        def bad(msg):
            P.append(f'{qid}: {msg}')

        if not q.get('id'):
            bad('missing id')
        elif q['id'] in seen:
            bad('duplicate id')

        if q.get('dup') is not None:
            if not isinstance(q['dup'], str) or not q['dup'].strip():
                bad('dup must be a question id')
            elif q['dup'] == q.get('id'):
                bad('dup points to itself')
            elif q['dup'] not in all_q:
                bad(f'dup "{q["dup"]}" is not a question in this course')
            elif all_q[q['dup']].get('dup') == q.get('id'):
                bad(f'dup and "{q["dup"]}" point at each other')
        if 'doubt' in q:
            bad('has a "doubt" note: it is for the author, not the app (keep it in why/*.json)')

        if q.get('id'):
            seen.add(q['id'])

        if q.get('ch') not in chs:
            bad(f'unknown chapter {q.get("ch")}')
        if t not in TYPES:
            bad(f'unknown type {t}')
            continue
        counts[t] = counts.get(t, 0) + 1
        if not q.get('stem'):
            bad('missing stem')
        stem = q.get('stem', '')
        if re.search(r'\b(PTS|DIF|REF|NAT|LOC|TOP|MSC):', stem + ' '.join(q.get('o', []) or [])):
            bad('test-bank metadata left in stem/options')
        if t == 'mcq':
            o = q.get('o') or []
            if len(o) < 2:
                bad('mcq needs 2+ options')
            if not _is_int(q.get('a')) or not 0 <= q['a'] < len(o):
                bad('mcq answer index out of range')
            if any(not str(x).strip() for x in o):
                bad('empty option')
        if t == 'tf' and not isinstance(q.get('a'), bool):
            bad('tf needs a: true/false')
        if t == 'multi':
            o = q.get('o') or []
            a = q.get('a') or []
            if not a or any((not _is_int(x)) or x < 0 or x >= len(o) for x in a):
                bad('multi answers out of range')
        if t == 'num':
            ps = q.get('parts') or []
            if not ps or any(not _is_num(p.get('a')) for p in ps):
                bad('num parts need numeric a')
            if not q.get('work'):
                bad('num should have worked solution (work)')
        if t == 'cloze':
            n = len(re.findall(r'\{\{\d+\}\}', stem))
            if not n or len(q.get('a') or []) != n:
                bad('cloze blanks/answers mismatch')
        if t == 'match' and len(q.get('pairs') or []) < 2:
            bad('match needs 2+ pairs')
        if t == 'order' and len(q.get('items') or []) < 2:
            bad('order needs 2+ items')
        if t in ('short', 'essay') and not q.get('model'):
            bad('written question needs model answer')
        for x in ([q['ex']] if isinstance(q.get('ex'), str) else (q.get('ex') or [])):
            if x not in exh:
                bad(f'unknown exhibit {x}')
        if q.get('sec') and q['sec'] not in secs:
            bad(f'unknown section {q["sec"]}')
        if q.get('origin') and q['origin'] not in srcs:
            bad(f'origin "{q["origin"]}" not in sources')
        if q.get('whyBy') is not None and q.get('whyBy') not in ('ai', 'teacher'):
            bad(f'whyBy must be "ai" or "teacher" (got {q.get("whyBy")!r})')
        if q.get('steps') is not None:
            st = q['steps']
            if not isinstance(st, list) or not st or any(not isinstance(x, str) or not x.strip() for x in st):
                bad('steps must be a non-empty list of non-empty strings')
        if strict:
            if not q.get('origin'):
                bad('no origin')
            if not (q.get('ref') or {}).get('file'):
                bad('no ref.file')
            if q.get('origin') == 'bank' and not (q.get('ref') or {}).get('page'):
                bad('bank question without page')

    # optional sections
    def items(x):
        return x if isinstance(x, list) else (x or {}).get('items', []) if isinstance(x, dict) else []

    for p in items(C.get('papers')):
        for qid in p.get('qs', []):
            if qid not in seen:
                P.append(f'paper {p.get("id")}: unknown question {qid}')
    for name, lst in (
        ('formula', items(C.get('formulas'))),
        ('framework', items(C.get('frameworks'))),
        ('essay prompt', (C.get('essay') or {}).get('prompts', [])),
    ):
        ids = [x.get('id') for x in lst]
        for x in lst:
            if not x.get('id'):
                P.append(f'{name} without id')
            if x.get('ch') and x['ch'] not in chs:
                P.append(f'{name} {x.get("id")}: unknown chapter {x["ch"]}')
        for d in {i for i in ids if ids.count(i) > 1}:
            P.append(f'{name} {d}: duplicate id')
    for x in items(C.get('formulas')):
        if not x.get('f') or not x.get('name'):
            P.append(f'formula {x.get("id")}: needs name and f')
    for x in (C.get('essay') or {}).get('prompts', []):
        for k in ([x['ex']] if isinstance(x.get('ex'), str) else x.get('ex') or []):
            if k not in (C.get('exhibits') or {}):
                P.append(f'essay prompt {x.get("id")}: exhibit {k!r} does not exist')
        if not x.get('prompt'):
            P.append(f'essay prompt {x.get("id")}: needs prompt')

    # section content model: sec tags, checks, beats, qcheck placement, prose limits
    # (only for courses that use sections; older courses without the markup are not failed)
    if secs:
        for c in C.get('cards') or []:
            label = f'card {c.get("id") or "?"}'
            if not c.get('sec'):
                P.append(f'{label}: missing sec')
            elif c['sec'] not in secs:
                P.append(f'{label}: unknown section {c["sec"]}')
        for x in items(C.get('formulas')):
            label = f'formula {x.get("id")}'
            if not x.get('sec'):
                P.append(f'{label}: missing sec')
            elif x['sec'] not in secs:
                P.append(f'{label}: unknown section {x["sec"]}')

        q_by_id = {q.get('id'): q for q in C.get('questions', []) if q.get('id')}
        qs_per_sec = {}
        for q in C.get('questions', []):
            if q.get('sec'):
                qs_per_sec.setdefault(q['sec'], []).append(q)
        used_checks = set()
        nopic, off_ch = [], {c.get('id') for c in (C.get('chapters') or []) if c.get('defaultOff')}
        for sid, s in secs.items():
            checks = s.get('checks') or []
            if not isinstance(checks, list):
                P.append(f'section {sid}: checks must be a list')
                checks = []
            for cid in checks:
                if cid not in q_by_id:
                    P.append(f'section {sid}: check {cid!r} is not a question in this course')
                elif q_by_id[cid].get('sec') != sid:
                    P.append(f'section {sid}: check {cid} belongs to section {q_by_id[cid].get("sec")!r}')
                if cid in used_checks:
                    P.append(f'section {sid}: check {cid} is used twice')
                used_checks.add(cid)
            n_q = len(qs_per_sec.get(sid) or [])
            if n_q and not checks:
                P.append(f'section {sid}: has {n_q} question(s) but no checks')
            if len(checks) > 5:
                P.append(f'section {sid}: {len(checks)} checks (max 5)')

            beats = s.get('beats') or []
            beat_ids = [b.get('id') for b in beats if isinstance(b, dict)]
            for b in beats:
                bid = b.get('id') if isinstance(b, dict) else None
                if not bid:
                    P.append(f'section {sid}: beat without id')
                elif not re.fullmatch(r'b-' + re.escape(str(sid)) + r'-\d+', str(bid)):
                    P.append(f'section {sid}: beat id {bid!r} is not b-{sid}-<n>')
            for bid in sorted({i for i in beat_ids if i and beat_ids.count(i) > 1}):
                P.append(f'section {sid}: duplicate beat id {bid}')

            body = None
            html_text = notes.get(s.get('ch'), '')
            span = _section_span(html_text, sid) if html_text else None
            if span:
                body = html_text[span[0]:span[1]]
            if body is None:
                continue
            for hm in re.finditer(r'<h4\b([^>]*)>', body, re.I):
                if not re.search(r'\bid\s*=', hm.group(1)):
                    P.append(f'section {sid}: <h4> without beat id')
            for qid, ok in _qcheck_placements(body):
                if not ok:
                    P.append(f'section {sid}: qcheck {qid} is not directly after a paragraph, list, table, figure or details.try')
            for qid in checks:
                q = q_by_id.get(qid)
                if q and q.get('type') == 'num' and _spoiled_check(body, qid, q):
                    W.append(f'section {sid}: check {qid} answer appears above it')

            words = _prose_words(body)
            if words > 450:
                W.append(f'section {sid}: {words} words of prose (soft limit 450)')
            for label, chunk in _beat_chunks(body):
                bw = _prose_words(chunk)
                if label == 'intro' and bw > 80:
                    W.append(f'section {sid} intro: {bw} words of prose (soft limit 80)')
                if bw > 200:
                    W.append(f'section {sid} beat {label}: {bw} words of prose (soft limit 200)')
                # a pictokit picture takes a second to read, so it may open a beat that also has a table
                if re.search(r'<table\b', chunk, re.I) and any('pic-t' not in f for f in _FIG_RE.findall(chunk)):
                    W.append(f'section {sid} beat {label}: has both a table and a figure')
            if s.get('ch') not in off_ch and not re.search(r'class="pic-t|<img\b', body):
                nopic.append(sid)
            if re.search(r'</figure>\s*<figure\b', body, re.I):
                W.append(f'section {sid}: two figures next to each other')
            text = _plain_text(re.sub(r'<footer\b.*?</footer>', ' ', body, flags=re.S | re.I))
            for phrase, rx in _CHATTER_RES:
                if rx.search(text):
                    W.append(f'section {sid}: source chatter in the body ({phrase!r}); move it to footer.src')
            lm = _LEDE_RE.search(body)
            if lm:
                lw = len(_plain_text(lm.group(1)).split())
                if lw > 30:
                    W.append(f'section {sid}: lede is {lw} words (max 30)')

        if nopic:
            W.append(f'{len(nopic)} section(s) with no illustration (scripts/pictokit.py, references/visuals.md): {", ".join(map(str, nopic))}')

    # figures in notes + frameworks: verify fig has-n structure and warn on missing phone layout
    fig_places = [(f'notes.{c["id"]}', notes.get(c['id'], '')) for c in C.get('chapters', []) if notes.get(c['id'])]
    for fw in items(C.get('frameworks')):
        if fw.get('body'):
            fig_places.append((f'framework {fw.get("id")}', fw['body']))
    for place, html_str in fig_places:
        for fm in re.finditer(r'<figure\b([^>]*)>(.*?)</figure>', html_str, re.S):
            attrs, body = fm.group(1), fm.group(2)
            cm = re.search(r'\bclass\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs)
            cls_tokens = set(((cm.group(1) or cm.group(2) or '') if cm else '').split())
            if 'fig' not in cls_tokens:
                continue
            fn_m = re.search(r'<span\s+class=["\']fn["\'][^>]*>(.*?)</span>', body, re.S)
            fig_name = re.sub(r'<[^>]+>', '', fn_m.group(1)).strip() if fn_m else 'figure'
            if 'has-n' in cls_tokens:
                if not re.search(r'\bfig-w\b', body) or not re.search(r'\bfig-n\b', body):
                    P.append(f'{place} ({fig_name}): figure.fig.has-n must contain both fig-w and fig-n')
            else:
                W.append(f'{place} ({fig_name}): lacks phone layout (fig-n)')

    if strict:
        sec_meta = {s.get('id'): s for s in (C.get('sections') or [])}
        for c in C.get('chapters', []):
            h = notes.get(c['id'], '')
            if not h:
                P.append(f'chapter {c["id"]}: no notes')
                continue
            if '<!--fig:' in h:
                P.append(f'chapter {c["id"]}: unreplaced <!--fig:--> placeholder (build step skipped?)')
            if '<!--check:' in h:
                P.append(f'chapter {c["id"]}: unreplaced <!--check:--> placeholder (build step skipped?)')
            if 'class="diagram"' in h:
                P.append(f'chapter {c["id"]}: old-style figure.diagram (use figkit / figure.fig)')
            # legacy sections need a figure; beat-structured sections may be table-led (plan 08)
            parts = re.split(r'(<h3[^>]*id="(s-[^"]+)"[^>]*>)', h)
            for i in range(1, len(parts), 3):
                sid, body = parts[i + 1], parts[i + 2]
                has_fig = '<figure class="fig' in body or '<img' in body
                meta = sec_meta.get(sid[2:]) or {}
                if meta.get('beats'):
                    if not has_fig and '<table' not in body:
                        P.append(f'chapter {c["id"]}: section {sid} has no figure or table')
                elif not has_fig:
                    P.append(f'chapter {c["id"]}: section {sid} has no figure')

    # optional credits / attribution
    credits = C.get('credits')
    if credits is not None:
        if not isinstance(credits, dict):
            P.append('credits: must be an object with lecturer/contributors/note')
        else:
            for ck in credits:
                if ck not in ('lecturer', 'contributors', 'note'):
                    P.append(f'credits: unknown key {ck!r}')
            lecturer = credits.get('lecturer')
            if lecturer is not None:
                if not isinstance(lecturer, dict):
                    P.append('credits.lecturer: must be an object with name and optional role')
                else:
                    for lk in lecturer:
                        if lk not in ('name', 'role'):
                            P.append(f'credits.lecturer: unknown key {lk!r}')
                    prob = _credit_name_problem(lecturer.get('name'))
                    if prob:
                        P.append(f'credits.lecturer.name: {prob}')
                    if 'role' in lecturer and not isinstance(lecturer['role'], str):
                        P.append('credits.lecturer.role: must be a string')
            contributors = credits.get('contributors')
            if contributors is not None:
                if not isinstance(contributors, list):
                    P.append('credits.contributors: must be a list of {name, role?}')
                else:
                    seen_names = set()
                    for i, p in enumerate(contributors):
                        label = f'credits.contributors[{i}]'
                        if not isinstance(p, dict):
                            P.append(f'{label}: must be an object with name and optional role')
                            continue
                        for pk in p:
                            if pk not in ('name', 'role'):
                                P.append(f'{label}: unknown key {pk!r}')
                        prob = _credit_name_problem(p.get('name'))
                        if prob:
                            P.append(f'{label}.name: {prob}')
                        else:
                            key = re.sub(r'\s+', ' ', p['name']).strip().casefold()
                            if key in seen_names:
                                P.append(f'{label}.name: duplicate contributor {p["name"]!r}')
                            seen_names.add(key)
                        if 'role' in p and not isinstance(p['role'], str):
                            P.append(f'{label}.role: must be a string')
            if 'note' in credits and not isinstance(credits['note'], str):
                P.append('credits.note: must be a string')

    if 'attribution' in C and not isinstance(C.get('attribution'), bool):
        P.append(f'attribution: must be a boolean true/false (got {C.get("attribution")!r})')

    for place in _unsure_places(C):
        (P if strict else W).append(f'{place}: [?] left in the text: check the source and resolve it')

    for k in C:
        if k not in KNOWN_COURSE_KEYS:
            W.append(f'course: unknown top-level key {k!r}')

    has_notes = any(q.get('origin') == 'notes' for q in C.get('questions', [])) or any(
        (isinstance(s, dict) and s.get('id') == 'notes') or s == 'notes' for s in (C.get('sources') or []))
    if has_notes and not (isinstance(credits, dict) and credits.get('contributors')):
        W.append('credits: class-notes source present but credits.contributors is empty or missing')

    # index.html link-preview check (warnings until hosting is known)
    app_dir = os.path.dirname(os.path.dirname(os.path.abspath(path)))
    ix_path = os.path.join(app_dir, 'index.html')
    is_demo = C.get('id') == 'demo101'
    if os.path.exists(ix_path):
        ix_html = open(ix_path, encoding='utf-8').read()
        tm = re.search(r'<title\b[^>]*>(.*?)</title>', ix_html, re.I | re.S)
        title_txt = _plain_text(tm.group(1)) if tm else ''
        if not title_txt or title_txt.lower() == 'revision':
            W.append('index.html: <title> is still generic "Revision" (set course title for link previews)')
        desc = _meta_attr(ix_html, 'name', 'description')
        if not desc:
            W.append('index.html: missing <meta name="description"> for link previews')
        og_img = _meta_attr(ix_html, 'property', 'og:image')
        if not og_img:
            W.append('index.html: missing <meta property="og:image"> for link previews')
        elif 'SITE' in og_img or not re.match(r'^https?://', og_img):
            W.append(f'index.html: og:image should be an absolute https URL once hosted (got {og_img!r})')
        if not is_demo:
            tl = title_txt.lower()
            if not title_txt or tl == 'revision' or any(m in tl for m in DEMO_TITLE_MARKERS):
                P.append(f'index.html: leftover demo/generic <title> for non-demo course: {title_txt!r}')
            for prop in ('og:image', 'og:url'):
                val = _meta_attr(ix_html, 'property', prop) or ''
                if 'example.com' in val.lower():
                    P.append(f'index.html: {prop} still points at example.com for non-demo course: {val!r}')
    if not is_demo:
        man_path = os.path.join(app_dir, 'manifest.webmanifest')
        if os.path.exists(man_path):
            man_text = open(man_path, encoding='utf-8').read()
            if re.search(r'demo101', man_text, re.I):
                P.append('manifest.webmanifest: still names DEMO101 for a non-demo course')

    summary = None
    if args.baseline:
        bp, bw, summary = compare_baseline(load(_course_js(args.baseline)), C, _id_list(args.allow_remove),
                                           _id_list(args.allow_answer_fix), _id_list(args.allow_card_change))
        P += bp
        W += bw

    n = len(C.get('questions', []))
    print(f'{C.get("code")}: {n} questions {counts} · {len(C.get("cards", []))} cards · {len(exh)} exhibits')
    if summary:
        print(summary)
    if W:
        print(f'{len(W)} warning(s):')
        for w in W[:50]:
            print('  !', w)
        if len(W) > 50:
            print(f'  … and {len(W)-50} more warnings')
    if P:
        print(f'{len(P)} problem(s):')
        for p in P[:200]:
            print('  -', p)
        if len(P) > 200:
            print(f'  … and {len(P)-200} more')
        sys.exit(1)
    print('0 problems')


if __name__ == '__main__':
    main()
