#!/usr/bin/env python3
"""Parse a Word test bank (.docx) into questions + exhibits.

usage: parse_bank.py <bank.docx> <chapter-id> <out.json> [--profile auto|examview|generic]

Profiles:
  examview  Cengage/ExamView layout: auto-numbered stems, a. b. c. d. cells, "ANS: C  PTS: 1  DIF: 2".
  generic   typed "1." stems, "a. Cost" or "A. Cost" options (one per line or all on one line),
            auto-numbered options, "Answer: B" keys.
  auto      try both; generic is used only when it reads clearly more complete questions (default).

Output: {"q": [...], "x": [...], "profile": "..."}. Exhibits are the "Figure 4-3" / "Table 10-2"
blocks; a question that says "Refer to Table 10-2" is linked to the exhibit with that label.
Every question carries "flags" naming what needs a second look (equation, answer-recovered, ...).
Use import_bank.py to turn this into files build_course.py reads. lxml is used when installed,
otherwise Python's own XML parser.
"""
import argparse
import html
import json
import re
import sys
import zipfile

try:
    from lxml import etree
except ImportError:
    import xml.etree.ElementTree as etree

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'
O = '{urn:schemas-microsoft-com:office:office}'

PROFILES = ('auto', 'examview', 'generic')
META_KEYS = 'NAT|LOC|TOP|MSC|DIF|REF|PTS|OBJ|STA|KEY|BLM'
META_PAIR_RE = re.compile(rf'\b({META_KEYS}):\s*(.*?)(?=\s+(?:{META_KEYS}):|$)')
META_TAIL_RE = re.compile(rf'\s*\b(?:ANS|{META_KEYS}):.*$', re.S)
KINDS = 'Figure|Table|Scenario|Exhibit'
LABEL_RE = re.compile(rf'\b({KINDS})\s+(\d+(?:[-–.]\d+)*[A-Za-z]?)\b', re.I)
REFER_RE = re.compile(rf'\bRefer(?:ring)? to\b|\b(?:See|Use|Using)\s+(?:the\s+)?(?:{KINDS})\b', re.I)

# Characters Word stores as <w:sym w:font="Symbol" w:char="F0xx">.
SYMBOLS = {
    0xAC: '←', 0xAD: '↑', 0xAE: '→', 0xAF: '↓', 0xA3: '≤', 0xB3: '≥', 0xB9: '≠', 0xB1: '±', 0xB4: '×',
    0xB8: '÷', 0xA5: '∞', 0xE5: '∑', 0xF2: '∫', 0xD6: '√', 0xBB: '≈', 0x2D: '−', 0x2B: '+', 0x3D: '=',
    0x61: 'α', 0x62: 'β', 0x67: 'γ', 0x64: 'δ', 0x65: 'ε', 0x71: 'θ', 0x6C: 'λ', 0x6D: 'μ', 0x70: 'π',
    0x72: 'ρ', 0x73: 'σ', 0x74: 'τ', 0x66: 'φ', 0x63: 'χ', 0x77: 'ω', 0x44: 'Δ', 0x53: 'Σ', 0x57: 'Ω',
}


# --------------------------------------------------------------------------- reading Word XML
def _local(el):
    return el.tag.rsplit('}', 1)[-1] if isinstance(el.tag, str) else ''


def _omml(el):
    """A Word equation as readable text: fractions, powers, roots, sums."""
    name = _local(el)
    if name == 't':
        return html.escape(el.text or '', quote=False)
    if name.endswith('Pr'):
        return ''

    def part(which):
        return ''.join(_omml(c) for c in el if _local(c) == which)

    def prop(which, default):
        for c in el.iter():
            if _local(c) == which:
                return c.get(M + 'val') or default
        return default

    if name == 'f':
        num, den = part('num'), part('den')
        wrap = lambda s: s if re.fullmatch(r'[\w.]+', s) else f'({s})'
        return f'{wrap(num)}/{wrap(den)}'
    if name in ('sSup', 'sSub', 'sSubSup'):
        sub, sup = part('sub'), part('sup')
        return part('e') + (f'<sub>{sub}</sub>' if sub else '') + (f'<sup>{sup}</sup>' if sup else '')
    if name == 'rad':
        deg = part('deg')
        return (f'<sup>{deg}</sup>' if deg else '') + f'√({part("e")})'
    if name == 'nary':
        sub, sup = part('sub'), part('sup')
        return (prop('chr', '∫') + (f'<sub>{sub}</sub>' if sub else '') + (f'<sup>{sup}</sup>' if sup else '')
                + ' ' + part('e'))
    if name == 'd':
        return prop('begChr', '(') + part('e') + prop('endChr', ')')
    return ''.join(_omml(c) for c in el)


class Para:
    """One paragraph: text, flags, text found inside drawings, picture yes/no."""

    def __init__(self, p):
        self.flags, self.boxes, parts = set(), [], []
        self.img = False
        self._walk(p, parts, None)
        s = ''.join(parts).replace('</sup><sup>', '').replace('</sub><sub>', '')
        self.text = re.sub(r'\s+', ' ', s).strip()
        num = p.find(f'{W}pPr/{W}numPr')
        self.num = None
        if num is not None:
            nid, lvl = num.find(W + 'numId'), num.find(W + 'ilvl')
            self.num = (nid.get(W + 'val') if nid is not None else None,
                        int(lvl.get(W + 'val') or 0) if lvl is not None else 0)

    def _walk(self, el, out, va):
        for c in el:
            tag = c.tag
            if not isinstance(tag, str) or tag == MC + 'Fallback':   # Fallback repeats the Choice
                continue
            if tag == W + 't':
                t = html.escape(c.text or '', quote=False)
                if va == 'superscript' and t.strip():
                    t = '<sup>' + t + '</sup>'
                elif va == 'subscript' and t.strip():
                    t = '<sub>' + t + '</sub>'
                out.append(t)
            elif tag in (W + 'tab', W + 'br', W + 'cr'):
                out.append(' ')
            elif tag == W + 'noBreakHyphen':
                out.append('-')
            elif tag == W + 'sym':
                self._symbol(c, out)
            elif tag in (M + 'oMath', M + 'oMathPara'):
                self.flags.add('equation')
                out.append(' ' + _omml(c) + ' ')
            elif tag == W + 'object':
                ids = ' '.join(o.get('ProgID') or '' for o in c.iter(O + 'OLEObject'))
                if not ids or re.search(r'equation|mathtype', ids, re.I):
                    # The formula is a picture we can't read: leave a mark that can't be shipped.
                    self.flags.add('equation')
                    out.append(' [?] ')
                else:
                    self.flags.add('embedded-object')
                self.img = True
            elif tag == W + 'txbxContent':
                txt = ' '.join(x.text for x in (Para(p) for p in _paras(c)) if x.text)
                if txt:
                    self.boxes.append(txt)
            else:
                if tag in (W + 'drawing', W + 'pict'):
                    self.img = True
                if tag == W + 'r':
                    v = c.find(f'{W}rPr/{W}vertAlign')
                    self._walk(c, out, v.get(W + 'val') if v is not None else None)
                else:
                    self._walk(c, out, va)

    def _symbol(self, c, out):
        self.flags.add('symbol')
        try:
            code = int(c.get(W + 'char') or '', 16) & 0xFF
        except ValueError:
            code = -1
        known = (c.get(W + 'font') or '').lower() == 'symbol' and SYMBOLS.get(code)
        out.append(known or '[?]')


def _paras(el):
    """Paragraphs under el, skipping those inside drawings and duplicate Fallback content."""
    for c in el:
        if not isinstance(c.tag, str) or c.tag in (MC + 'Fallback', W + 'txbxContent'):
            continue
        if c.tag == W + 'p':
            yield c
        else:
            yield from _paras(c)


def ptext(p):
    return Para(p).text


def has_img(el):
    return any(el.find('.//' + W + t) is not None for t in ('drawing', 'pict', 'object'))


def tbl_rows(t):
    rows = []
    for tr in t.findall(W + 'tr'):
        row = []
        for tc in tr.findall(W + 'tc'):
            span = tc.find(f'{W}tcPr/{W}gridSpan')
            span = int(span.get(W + 'val')) if span is not None else 1
            row.append((' '.join(x for x in (ptext(p) for p in _paras(tc)) if x), span))
        rows.append(row)
    return rows


def tbl_html(t):
    rows = [r for r in tbl_rows(t) if any(c for c, _ in r)]
    h = '<table class="xt">'
    for i, r in enumerate(rows):
        tag = 'th' if i == 0 else 'td'
        h += '<tr>' + ''.join(f'<{tag}' + (f' colspan="{s}"' if s > 1 else '') + f'>{c}</{tag}>' for c, s in r) + '</tr>'
    return h + '</table>'


def is_option_tbl(t):
    cells = [c for r in tbl_rows(t) for c, _ in r]
    return any(re.fullmatch(r'[a-e]\.', c) for c in cells)


def _parse_xml(raw):
    if hasattr(etree, 'XMLParser') and 'lxml' in etree.__name__:
        return etree.fromstring(raw, etree.XMLParser(resolve_entities=False, no_network=True))
    return etree.fromstring(raw)


def _read_docx(path):
    with zipfile.ZipFile(path) as z:
        body = _parse_xml(z.read('word/document.xml')).find(W + 'body')
        numbering = _parse_xml(z.read('word/numbering.xml')) if 'word/numbering.xml' in z.namelist() else None
    blocks = []
    for ch in body:
        kids = [ch]
        if ch.tag == W + 'sdt':
            c = ch.find(W + 'sdtContent')
            kids = list(c) if c is not None else []
        blocks.extend(k for k in kids if k.tag in (W + 'p', W + 'tbl'))
    fmts = {}
    if numbering is not None:
        levels = {}
        for a in numbering.findall(W + 'abstractNum'):
            for lv in a.findall(W + 'lvl'):
                f = lv.find(W + 'numFmt')
                if f is not None:
                    levels[a.get(W + 'abstractNumId'), int(lv.get(W + 'ilvl') or 0)] = f.get(W + 'val')
        for n in numbering.findall(W + 'num'):
            ref = n.find(W + 'abstractNumId')
            for (aid, lvl), f in levels.items():
                if ref is not None and aid == ref.get(W + 'val'):
                    fmts[n.get(W + 'numId'), lvl] = f
    return blocks, fmts


# --------------------------------------------------------------------------- shared by both profiles
CAP = re.compile(rf'^({KINDS})\s+\d+-\d+\b', re.I)
ANS_RE = re.compile(r'ANS:\s*(True|False|[A-ETFa-etf])\b')
HEADING_RE = re.compile(r'^(Chapter|MULTIPLE CHOICE|TRUE/FALSE|SHORT ANSWER|Measuring)', re.I)


def _parse_ans(t):
    m = ANS_RE.match(t)
    return m.group(1).upper()[0] if m else None   # 'T', 'F', or 'A'..'E'


def _new_q(par=None, stem=None):
    q = {'stem': [stem if stem is not None else par.text], 'opts': [], 'meta': {}, 'ans': None,
         'flags': set(), 'boxes': [], 'img': False, 'num': None}
    if par is not None:
        _absorb(q, par)
    return q


def _absorb(q, par):
    """Carry a paragraph's warnings onto the question it belongs to."""
    q['flags'] |= par.flags
    q['boxes'] += par.boxes
    if par.boxes:
        q['flags'].add('text-in-drawing')
    if par.img:
        q['img'] = True


def _new_x(X, chap, label, par):
    x = {'id': f'{chap}-x{len(X) + 1:02d}', 'label': label, 'parts': [], 'img': par.img, 'flags': set(par.flags)}
    X.append(x)
    return x


def label_key(s):
    m = LABEL_RE.search(s or '')
    return (m.group(1).lower() + ' ' + re.sub(r'[–.]', '-', m.group(2)).lower()) if m else ''


def _link_exhibits(q, stem, X_before, X):
    """Exhibit ids for 'Refer to Table 4-1': by label first, the latest exhibit only as a fallback."""
    if not REFER_RE.search(stem):
        return None
    keys = []
    for m in LABEL_RE.finditer(re.sub(r'<[^>]+>', '', stem)):
        k = label_key(m.group(0))
        if k not in keys:
            keys.append(k)
    found, missing = [], []
    for k in keys:
        # a bank can reuse a label, so prefer the nearest one above the question
        same = [x for x in reversed(X[:X_before]) if label_key(x['label']) == k] \
            or [x for x in X[X_before:] if label_key(x['label']) == k]
        (found if same else missing).append(same[0]['id'] if same else k)
    if missing:
        q['flags'].add('exhibit-label-not-found')
    if found:
        return found[0] if len(found) == 1 else found
    if X_before:
        q['flags'].add('exhibit-guessed')
        return X[X_before - 1]['id']
    q['flags'].add('exhibit-missing')
    return None


def split_meta(text, ans=None):
    """Cut 'ANS:/DIF:/...' off the end of a stem or option.

    Returns (clean text, answer letter found in it, metadata dict, changed). A lone letter sitting
    right before the metadata ('... spending by C DIF: 2') is the key that lost its 'ANS:'; it is
    taken off the text when there is no other key, or when it repeats the key.
    """
    m = META_TAIL_RE.search(text)
    if not m:
        return text, None, {}, False
    head, tail = text[:m.start()].rstrip(), text[m.start():].strip()
    meta = {k: v.strip() for k, v in META_PAIR_RE.findall(tail) if v.strip()}
    found = _parse_ans(tail)
    lone = re.search(r'(?:^|\s)([A-E]|T|F)$', head)
    if lone and (ans or found or lone.group(1)) == lone.group(1):
        found, head = lone.group(1), head[:lone.start()].rstrip()
    return head, found, meta, True


def _finish(Q, X, chap):
    out = []
    for n, q in enumerate(Q, 1):
        stem = ' '.join(s for s in q['stem'] if s).strip()
        opts = [o.strip() for o in q['opts']]
        for i in range(-1, len(opts)):          # -1 is the stem
            text, letter, meta, changed = split_meta(stem if i < 0 else opts[i], q['ans'])
            if not changed:
                continue
            if i < 0:
                stem = text
            else:
                opts[i] = text
            q['flags'].add('metadata-stripped')
            for k, v in meta.items():
                q['meta'].setdefault(k, v)
            if letter and q['ans'] is None:
                q['ans'] = letter
                q['flags'].add('answer-recovered')
        a = q['ans']
        item = {'id': f'{chap}-tb{n:03d}', 'n': n, 'type': 'mcq', 'stem': stem, 'ex': None, 'meta': q['meta'],
                'img': q['img'], 'flags': q['flags']}
        item['ex'] = _link_exhibits(q, stem, q['xbefore'], X)
        if a in ('T', 'F') and not (a == 'F' and len(opts) > 5):
            item.update(type='tf', a=(a == 'T'))
            if opts:
                item['o'] = opts
        elif isinstance(a, list):
            item.update(type='multi', o=opts, a=sorted('ABCDEFGH'.index(x) for x in a))
        else:
            item.update(o=opts, a='ABCDEFGH'.index(a) if a else None)
        if q['num']:
            item['num'] = q['num']
        if q['boxes']:
            item['drawingText'] = ' | '.join(q['boxes'])
        if _is_bad(item):
            q['flags'].add('incomplete')
        item['flags'] = sorted(q['flags'])
        out.append(item)
    for x in X:
        x['flags'] = sorted(x['flags'])
    return out, X


# --------------------------------------------------------------------------- profile: examview
def _parse_examview(blocks, chap, log):
    Q, X = [], []
    ex = q = None
    state = 'idle'   # idle | exhibit | stem | opts | meta
    for b in blocks:
        if b.tag == W + 'p':
            par = Para(b)
            t, num = par.text, par.num is not None
            if not t and not par.img and not par.boxes:
                continue
            if state in ('opts', 'stem') and re.match(r'^([A-E]|T|F)\s+(PTS|DIF):', t):
                t = 'ANS: ' + t
            if re.match(r'^ANS:', t) and q is not None:
                q['ans'] = _parse_ans(t)
                q['meta'].update({k: v.strip() for k, v in META_PAIR_RE.findall(t) if v.strip()})
                state = 'meta'
                continue
            if state == 'meta' and q is not None and re.match(rf'^({META_KEYS})\s*:', t):
                q['meta'].update({k: v.strip() for k, v in META_PAIR_RE.findall(t) if v.strip()})
                continue
            loose = par.img or state in ('idle', 'meta')
            capm = CAP.match(t) or (re.search(r'(Figure|Table)\s+\d+-\d+\s*$', t) if loose else None)
            if not capm and not t and par.boxes and state in ('idle', 'meta', 'exhibit'):   # caption drawn inside the figure
                capm = next((m for m in map(CAP.match, par.boxes) if m), None)
            if capm and not num:
                lab = re.search(rf'({KINDS})\s+\d+-\d+', capm.group(0), re.I).group(0)
                if state == 'exhibit' and ex and not ex['label']:
                    ex['label'] = lab
                    ex['img'] = ex['img'] or par.img
                else:
                    ex = _new_x(X, chap, lab, par)
                rest = t.replace(lab, '').strip() if CAP.match(t) else ''
                if rest:
                    ex['parts'].append(('p', rest))
                state = 'exhibit'
                continue
            if par.img and state in ('idle', 'meta') and not num:
                ex = _new_x(X, chap, '', par)
                if t:
                    ex['parts'].append(('p', t))
                state = 'exhibit'
                continue
            if num:
                q = _new_q(par)
                q['xbefore'] = len(X)
                Q.append(q)
                state = 'stem'
                continue
            if state == 'exhibit':
                ex['img'] = ex['img'] or par.img
                ex['flags'] |= par.flags
                if t:
                    ex['parts'].append(('p', t))
                continue
            if state in ('stem', 'opts'):
                _absorb(q, par)
                if re.fullmatch(r'[a-e]\.', t):
                    state = 'opts'
                    q['opts'].append('')
                elif state == 'stem':
                    q['stem'].append(t)
                elif t:
                    q['opts'][-1] = (q['opts'][-1] + ' ' + t).strip()
                continue
            if t and not HEADING_RE.match(t):
                log.append(f'[unplaced] {t[:80]!r}')
        else:  # table
            if state == 'exhibit' and not is_option_tbl(b):
                ex['img'] = ex['img'] or has_img(b)
                ex['parts'].append(('tbl', tbl_html(b)))
                continue
            pars = [Para(p) for p in _paras(b)]
            if q is not None and state in ('stem', 'opts', 'meta') and (
                    state != 'meta' or 'ANS' in ''.join(p.text for p in pars)):
                for par in pars:   # options table: walk the cells
                    t = par.text
                    if not t and not par.img:
                        continue
                    _absorb(q, par)
                    if re.match(r'^ANS:', t) or (state == 'meta' and re.match(r'^(NAT|LOC|TOP|MSC)\s*:', t)):
                        q['ans'] = _parse_ans(t) or q['ans']
                        q['meta'].update({k: v.strip() for k, v in META_PAIR_RE.findall(t) if v.strip()})
                        state = 'meta'
                    elif re.fullmatch(r'[a-e]\.', t):
                        q['opts'].append('')
                        state = 'opts'
                    elif state == 'opts':
                        q['opts'][-1] = (q['opts'][-1] + ' ' + t).strip()
                    elif t:
                        q['stem'].append(t)
                continue
            if state == 'exhibit':
                ex['parts'].append(('tbl', tbl_html(b)))
                continue
            log.append('[stray table]')
    return _finish(Q, X, chap)


# --------------------------------------------------------------------------- profile: generic
STEM_RE = re.compile(r'^(?:(?:Question|Q)\s*)?\(?(\d{1,4})\s*[.):]\s+(.+)$', re.I | re.S)
KEY_RE = re.compile(r'(?:^|(?<=\s))(?:ANS|ANSWER|Answer|Ans|Correct [Aa]nswer)\s*[:=]\s*(.*)$', re.S)
GEN_CAP = re.compile(rf'^({KINDS})\s+\d+(?:[-–.]\d+)*[A-Za-z]?\b', re.I)
LETTER_FMTS = ('lowerLetter', 'upperLetter')


def split_options(text, start=0):
    """'What is price? a. Cost b. Value' -> ('What is price?', ['Cost', 'Value']).

    Letters must follow each other from `start` and keep one case, so 'e.g.' is never an option.
    """
    cuts, at, upper = [], 0, None
    for i in range(start, 8):
        low = chr(97 + i)
        cls = f'[{low}{low.upper()}]' if upper is None else (low.upper() if upper else low)
        m = re.compile(rf'(?:^|(?<=\s))[(\[]?({cls})[.)\]](?:\s+|$|(?=[^\s.]{{2}}))').search(text, at)
        if not m:
            break
        upper = m.group(1).isupper()
        cuts.append((m.start(), m.end()))
        at = m.end()
    if not cuts:
        return text, []
    ends = [c[0] for c in cuts[1:]] + [len(text)]
    return text[:cuts[0][0]].strip(), [text[c[1]:e].strip() for c, e in zip(cuts, ends)]


def _set_key(q, val):
    """Read 'B', 'B. Value', 'A, C', 'True' or the option's own words as the key."""
    val = val.strip()
    m = re.match(rf'^\(?([A-Ha-h](?:\s*(?:,|&amp;|&|and)\s*[A-Ha-h])*)\)?(?=$|[.):]|\s*$|\s+(?:{META_KEYS}):)', val)
    tf = re.match(r'^(true|false|t|f)\b[.]?', val, re.I)
    if tf and (len(tf.group(1)) > 1 or len(q['opts']) < 2):
        q['ans'] = tf.group(1)[0].upper()
    elif m:
        letters = re.findall(r'\b[A-H]\b', m.group(1).upper())
        q['ans'] = letters[0] if len(letters) == 1 else letters
    else:
        plain = lambda s: re.sub(r'\W+', ' ', re.sub(r'<[^>]+>', '', s)).strip().lower()
        hits = [i for i, o in enumerate(q['opts']) if plain(o) and plain(o) == plain(META_TAIL_RE.sub('', val))]
        if len(hits) == 1:
            q['ans'] = 'ABCDEFGH'[hits[0]]
        else:
            q['flags'].add('answer-unreadable')
    q['meta'].update({k: v.strip() for k, v in META_PAIR_RE.findall(val) if v.strip()})
    q['done'] = True


def _generic_lines(blocks):
    for b in blocks:
        if b.tag == W + 'p':
            yield Para(b), None
            continue
        pars = [Para(p) for p in _paras(b)]
        if any(split_options(p.text)[1] and not split_options(p.text)[0] or KEY_RE.match(p.text) or STEM_RE.match(p.text)
               for p in pars):
            for p in pars:
                yield p, None
        else:
            yield None, b


def _parse_generic(blocks, fmts, chap, log):
    Q, X = [], []
    q = ex = None
    where = 'idle'   # idle | exhibit | question

    def start(par, stem, num=None):
        nonlocal q, where
        q = _new_q(par, stem)
        q.update(num=num, xbefore=len(X), done=False)
        Q.append(q)
        where = 'question'

    for par, tbl in _generic_lines(blocks):
        is_open = where == 'question' and not q['done']
        if tbl is not None:
            if where == 'exhibit':
                ex['parts'].append(('tbl', tbl_html(tbl)))
                ex['img'] = ex['img'] or has_img(tbl)
            elif is_open and not q['opts']:
                q['stem'].append(tbl_html(tbl))
                q['flags'].add('table-in-stem')
            else:
                log.append('[stray table]')
            continue
        t = par.text
        if not t:
            if par.img and is_open:
                _absorb(q, par)
            elif par.img and where == 'exhibit':
                ex['img'] = True
            elif par.img:
                ex, where = _new_x(X, chap, '', par), 'exhibit'
            continue
        key = KEY_RE.search(t)
        if key and (where == 'question' or par.num or STEM_RE.match(t)):
            t, key = t[:key.start()].strip(), key.group(1)
        else:
            key = None
        if where == 'question' and q['done'] and re.match(rf'^({META_KEYS})\s*:', t):
            q['meta'].update({k: v.strip() for k, v in META_PAIR_RE.findall(t) if v.strip()})
            continue
        if t:
            fmt = fmts.get(par.num) if par.num else None
            typed = STEM_RE.match(t)
            head, opts = split_options(t, len(q['opts'])) if is_open else (t, [])
            if GEN_CAP.match(t) and par.num is None and (not is_open or (len(q['opts']) > 1 and len(t) < 60)):
                lab = GEN_CAP.match(t).group(0)
                if where == 'exhibit' and not ex['label']:
                    ex['label'], ex['img'] = lab, ex['img'] or par.img
                else:
                    ex, where = _new_x(X, chap, lab, par), 'exhibit'
                rest = t[len(lab):].strip(' .:–-')
                if rest:
                    ex['parts'].append(('p', rest))
            elif is_open and opts and not head:                       # "a. Cost", maybe "a. Cost b. Value"
                _absorb(q, par)
                q['opts'] += opts
            elif is_open and par.num and (fmt in LETTER_FMTS or par.num[1] > 0 or fmt is None):
                _absorb(q, par)
                q['opts'].append(t)
            elif typed or par.num:
                num, stem = (typed.group(1), typed.group(2)) if typed else (None, t)
                head, opts = split_options(stem)
                start(par, head if len(opts) > 1 else stem, num)
                q['opts'] = opts if len(opts) > 1 else []
            elif is_open:
                _absorb(q, par)
                if q['opts']:
                    q['opts'][-1] = (q['opts'][-1] + ' ' + t).strip()
                elif len(opts) > 1:                                   # end of the stem and options on one line
                    q['stem'].append(head)
                    q['opts'] = opts
                else:
                    q['stem'].append(t)
            elif where == 'exhibit':
                ex['parts'].append(('p', t))
                ex['img'] = ex['img'] or par.img
                ex['flags'] |= par.flags
            elif not HEADING_RE.match(t):
                log.append(f'[unplaced] {t[:80]!r}')
        if key is not None:
            _set_key(q, key)
    return _finish(Q, X, chap)


# --------------------------------------------------------------------------- entry points
def _is_bad(q):
    if q.get('type') == 'tf':
        return not isinstance(q.get('a'), bool)
    o, a = q.get('o') or [], q.get('a')
    idx = a if isinstance(a, list) else [a]
    return len(o) < 2 or not idx or any(isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(o) for i in idx)


def parse_docx(path, chap, profile='auto'):
    """-> {'q': [...], 'x': [...], 'profile': name, 'log': [...]}"""
    if profile not in PROFILES:
        raise ValueError(f'unknown profile {profile!r} (use {", ".join(PROFILES)})')
    blocks, fmts = _read_docx(path)
    runs = {}
    for name in (('examview', 'generic') if profile == 'auto' else (profile,)):
        log = []
        q, x = _parse_examview(blocks, chap, log) if name == 'examview' else _parse_generic(blocks, fmts, chap, log)
        runs[name] = {'q': q, 'x': x, 'profile': name, 'log': log}
    if len(runs) == 1:
        return runs[profile]
    # examview knows its own layout and flags what it can't read, so generic must win clearly:
    # switching profile over one or two questions would also shift every id after them.
    good = {n: sum(not _is_bad(q) for q in r['q']) for n, r in runs.items()}
    return runs['generic' if good['generic'] > 1.1 * good['examview'] else 'examview']


def parse(path, chap, profile='auto'):
    r = parse_docx(path, chap, profile)
    for line in r['log']:
        print(' ', line, chap, file=sys.stderr)
    return r['q'], r['x']


def main():
    ap = argparse.ArgumentParser(description='Parse a Word test bank into questions and exhibits.')
    ap.add_argument('bank', help='.docx test bank')
    ap.add_argument('chapter', help='chapter id, e.g. ch4')
    ap.add_argument('out', help='output JSON')
    ap.add_argument('--profile', choices=PROFILES, default='auto')
    args = ap.parse_args()
    r = parse_docx(args.bank, args.chapter, args.profile)
    for line in r['log']:
        print(' ', line, file=sys.stderr)
    Q, X = r['q'], r['x']
    bad = [q for q in Q if _is_bad(q)]
    print(args.chapter, 'profile', r['profile'], '· questions', len(Q), '· exhibits', len(X),
          '· with image', sum(x['img'] for x in X), '· incomplete', len(bad), '· linked', sum(1 for q in Q if q['ex']))
    counts = {}
    for q in Q:
        for f in q['flags']:
            counts[f] = counts.get(f, 0) + 1
    if counts:
        print('  flags:', ', '.join(f'{k} {v}' for k, v in sorted(counts.items())))
    for b in bad:
        print('  INCOMPLETE', b['id'], b['stem'][:80], b.get('o'), b['a'])
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump({'q': Q, 'x': X, 'profile': r['profile']}, f, ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
