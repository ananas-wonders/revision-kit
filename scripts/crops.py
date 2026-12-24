#!/usr/bin/env python3
"""Find each question's page in the rendered test bank, and crop its exhibits.

usage: crops.py <bank.pdf> <bank.bbox.html | -> <bank.json> <outdir> <prefix> [--pages-out pages.json] [--pages-only]

bank.bbox.html comes from `pdftotext -bbox-layout bank.pdf bank.bbox.html`. Pass - to read the
layout straight from the PDF (pdftotext if installed, otherwise PyMuPDF).
bank.json is parse_bank.py's output. It is updated in place: exhibits get `src` (the crop's file
name) and the file gets `page_map`: {question id: {"page": 12, "num": 34}}.
--pages-out writes that map on its own, in the shape build_course.py reads as bank_refs.json.
--pages-only finds the pages and draws nothing (no Pillow needed).
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from html.parser import HTMLParser

DPI = 200
PREFIX = 40      # letters that must agree for a match
COMPARE = 160    # letters compared, so stems that differ only near the end stay apart
META_LINE_RE = re.compile(r'^(ANS|NAT|LOC|MSC|TOP|PTS|DIF|REF)\b:?')
# Margins as a share of the page, so A4, Letter and slide-sized pages all work.
# NUM_X is generous: the first question after a table is often indented further than the rest.
LEFT, RIGHT, TOP, BOTTOM, NUM_X = 0.095, 0.908, 0.078, 0.932, 0.2


def norm(t):
    """Letters and digits of any script, no markup, no spaces."""
    t = html.unescape(re.sub(r'</?[a-zA-Z][^>]*>', '', t or ''))
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', t).lower())


# --------------------------------------------------------------------------- page layout
class _BBox(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pages, self._word = [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'page':
            self.pages.append({'w': float(a['width']), 'h': float(a['height']), 'words': []})
        elif tag == 'word' and self.pages:
            self._word = [float(a[k]) for k in ('xmin', 'ymin', 'xmax', 'ymax')] + ['']

    def handle_data(self, data):
        if self._word is not None:
            self._word[4] += data

    def handle_endtag(self, tag):
        if tag == 'word' and self._word is not None:
            self.pages[-1]['words'].append(tuple(self._word))
            self._word = None


def _rows(words):
    """Words -> [(text, x0, y0, y1)] top to bottom. A number and its stem share a row even when tabbed apart."""
    rows = []
    for x0, y0, x1, y1, t in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        mid = (y0 + y1) / 2
        if rows and abs(rows[-1]['mid'] - mid) < 0.5 * max(y1 - y0, 1):
            rows[-1]['w'].append((x0, t))
            rows[-1]['y0'], rows[-1]['y1'] = min(rows[-1]['y0'], y0), max(rows[-1]['y1'], y1)
        else:
            rows.append({'mid': mid, 'y0': y0, 'y1': y1, 'w': [(x0, t)]})
    out = []
    for r in rows:
        r['w'].sort(key=lambda w: w[0])
        out.append((' '.join(t for _, t in r['w']).strip(), r['w'][0][0], r['y0'], r['y1']))
    return out


def _pymupdf():
    try:
        import pymupdf
        return pymupdf
    except ImportError:
        try:
            import fitz
            return fitz
        except ImportError:
            return None


def read_layout(pdf, bbox=None):
    """-> [{'w', 'h', 'rows': [(text, x0, y0, y1)]}] with the PDF's own page sizes, in points."""
    if bbox and bbox != '-':
        with open(bbox, encoding='utf-8', errors='replace') as f:
            raw = f.read()
    elif shutil.which('pdftotext'):
        raw = subprocess.run(['pdftotext', '-bbox-layout', pdf, '-'], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    else:
        mu = _pymupdf()
        if mu is None:
            raise RuntimeError('Reading page positions needs pdftotext (Poppler) or PyMuPDF. Run scripts/preflight.py.')
        with mu.open(pdf) as doc:
            return [{'w': pg.rect.width, 'h': pg.rect.height, 'rows': _rows([w[:5] for w in pg.get_text('words')])}
                    for pg in doc]
    p = _BBox()
    p.feed(raw)
    return [{'w': g['w'], 'h': g['h'], 'rows': _rows(g['words'])} for g in p.pages]


# --------------------------------------------------------------------------- matching questions to pages
def _number_lines(pages):
    """Every line that starts with a printed question number, with the text that follows it."""
    out = []
    flat = [(pi, r) for pi, pg in enumerate(pages) for r in pg['rows']
            if r[3] >= pg['h'] * TOP]                  # skip running headers
    for i, (pi, (t, x, y0, _)) in enumerate(flat):
        m = re.match(r'^(\d{1,4})[.)]\s*', t)
        if not m or x >= pages[pi]['w'] * NUM_X or re.match(r'^\d+\.\d', t):
            continue
        text, j = norm(t[m.end():]), i + 1
        while len(text) < COMPARE and j < len(flat) and not re.match(r'^\d{1,4}[.)]\s', flat[j][1][0]):
            text += norm(flat[j][1][0])
            j += 1
        out.append({'page': pi, 'y': y0, 'num': int(m.group(1)), 'text': text})
    return out


def locate(qs, pages):
    """Match parsed questions to printed ones. -> ({id: {page, num, y}}, unsure ids, missing ids)

    Whole stems settle first, unique ones before repeated ones ('Which of the following is
    correct?' is placed between its neighbours by the number it should have). What is left needs
    the same first 40 letters, or the expected number and 12 letters, and is reported as unsure.
    """
    lines = _number_lines(pages)
    keys = [norm(q.get('stem'))[:COMPARE] for q in qs]

    def level(key, text):
        """3 whole stem, 2 first 40 letters, 1 first 12, 0 no match"""
        n = next((i for i, (a, b) in enumerate(zip(key, text)) if a != b), min(len(key), len(text)))
        if n and (n == len(key) or (n == len(text) and n >= PREFIX)):
            return 3
        return 2 if n >= PREFIX else 1 if n >= 12 else 0

    fit = [{j: v for j, ln in enumerate(lines) if (v := level(k, ln['text']))} for k in keys]
    uses = {}
    for f in fit:
        for j, v in f.items():
            if v == 3:
                uses[j] = uses.get(j, 0) + 1
    got = {}
    for i, f in enumerate(fit):
        whole = [j for j, v in f.items() if v == 3]
        if len(whole) == 1 and uses[whole[0]] == 1 and len(keys[i]) >= 20:
            got[i] = whole[0]
    unsure = set()
    for need in (3, 2, 1):
        for i, q in enumerate(qs):
            if i in got:
                continue
            before = max((k for k in got if k < i), default=None)
            after = min((k for k in got if k > i), default=None)
            lo = got[before] if before is not None else -1
            hi = got[after] if after is not None else len(lines)
            taken = set(got.values())
            fits = [j for j, v in sorted(fit[i].items()) if v == need and lo < j < hi and j not in taken]
            printed = int(q['num']) if str(q.get('num') or '').isdigit() else None
            want = printed or (lines[lo]['num'] + i - before if before is not None else i + 1)
            by_num = [j for j in fits if lines[j]['num'] == want]
            if not fits or (need < 3 and not by_num):
                continue
            got[i] = (by_num or fits)[0]
            if need < 3 or (not by_num and len(fits) > 1):
                unsure.add(q['id'])
    found = {qs[i]['id']: {'page': lines[j]['page'] + 1, 'num': lines[j]['num'], 'y': lines[j]['y']} for i, j in got.items()}
    return found, sorted(unsure), [q['id'] for q in qs if q['id'] not in found]


def page_map(found):
    return {k: {'page': v['page'], 'num': v['num']} for k, v in found.items()}


# --------------------------------------------------------------------------- cropping
def _render_page(pdf, pi, tmp_dir):
    from PIL import Image
    f = os.path.join(tmp_dir, f'pg_{pi + 1}.png')
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm', '-f', str(pi + 1), '-l', str(pi + 1), '-r', str(DPI), '-png', '-singlefile', pdf, f[:-4]],
                       stderr=subprocess.DEVNULL, check=True)
    else:
        mu = _pymupdf()
        if mu is None:
            raise RuntimeError('Neither pdftoppm nor PyMuPDF is installed to render PDF pages. Run scripts/preflight.py.')
        with mu.open(pdf) as doc:
            doc[pi].get_pixmap(dpi=DPI).save(f)
    return Image.open(f).convert('RGB')


def _content_box(w, h):
    """Left, top, right, bottom of the printed area for a page of this size."""
    return w * LEFT, h * TOP, w * RIGHT, h * BOTTOM


def crop_exhibits(pdf, pages, data, found, out, pre):
    from PIL import Image, ImageChops
    os.makedirs(out, exist_ok=True)
    meta = [(pi, r[3]) for pi, pg in enumerate(pages) for r in pg['rows']
            if META_LINE_RE.match(r[0]) or r[3] < pg['h'] * TOP]
    cache = {}
    made = 0
    with tempfile.TemporaryDirectory(prefix='crops_') as tmp:
        def page(pi):
            if pi not in cache:
                cache[pi] = _render_page(pdf, pi, tmp)
            return cache[pi]

        def region(pi, ya, yb):
            im, (l, _, r, _) = page(pi), _content_box(pages[pi]['w'], pages[pi]['h'])
            s = im.width / pages[pi]['w']
            if yb <= ya:
                return None
            im = im.crop((int(l * s), int(ya * s), int(r * s), int(yb * s)))
            d = ImageChops.difference(im, Image.new('RGB', im.size, (255, 255, 255))).convert('L').point(lambda v: 255 if v > 40 else 0)
            b = d.getbbox()
            return im.crop((max(0, b[0] - 12), max(0, b[1] - 12), min(im.width, b[2] + 12), min(im.height, b[3] + 12))) if b else None

        def above(qid):
            pi, y = found[qid]['page'] - 1, found[qid]['y']
            top = max([m[1] for m in meta if m[0] == pi and m[1] < y - 2], default=pages[pi]['h'] * TOP)
            im = region(pi, top + 2, y - 3)
            if (im is None or im.height < 40) and pi > 0:   # exhibit sits at the bottom of the previous page
                top = max([m[1] for m in meta if m[0] == pi - 1], default=pages[pi - 1]['h'] * TOP)
                im = region(pi - 1, top + 2, pages[pi - 1]['h'] * BOTTOM) or im
            return im

        for x in data['x']:
            if not x.get('img'):
                continue
            users = [q['id'] for q in data['q'] if x['id'] in ([q['ex']] if isinstance(q.get('ex'), str) else q.get('ex') or [])]
            user = next((u for u in users if u in found), None)
            if user is None:
                print('no crop:', x['id'], x.get('label') or '', '(no question uses it)' if not users else '(its question was not found in the PDF)')
                continue
            im = above(user)
            if im is None:
                print('no crop:', x['id'], '(nothing drawn above', user + ')')
                continue
            x['src'] = f'{pre}-{x["id"].rsplit("-", 1)[-1]}.png'
            im.save(os.path.join(out, x['src']), optimize=True)
            made += 1
        for want in data.get('qcrop', []):   # whole-question crops (options that are graphs); id or position
            q = next((q for q in data['q'] if want in (q['id'], q.get('n'))), None)
            if q is None or q['id'] not in found:
                continue
            pi, y = found[q['id']]['page'] - 1, found[q['id']]['y']
            nxt = [m[1] for m in meta if m[0] == pi and m[1] > y]
            im = region(pi, y - 2, min(nxt) - 12 if nxt else pages[pi]['h'] * BOTTOM)
            if im is not None:
                im.save(os.path.join(out, f'{pre}-{q["id"].rsplit("-", 1)[-1]}.png'), optimize=True)
        for im in cache.values():
            im.close()
    return made


def run_crops(pdf, bbox, bank_json, out, pre, pages_out=None, pages_only=False):
    with open(bank_json, encoding='utf-8') as f:
        data = json.load(f)
    pages = read_layout(pdf, bbox)
    found, unsure, missing = locate(data['q'], pages)
    data['page_map'] = page_map(found)
    print('questions found', len(found), 'of', len(data['q']))
    if unsure:
        print('  check the page of:', ', '.join(unsure))
    if missing:
        print('  not found in the PDF:', ', '.join(missing))
    if not pages_only:
        print('crops', crop_exhibits(pdf, pages, data, found, out, pre))
    with open(bank_json, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
    if pages_out:
        with open(pages_out, 'w', encoding='utf-8') as f:
            json.dump(data['page_map'], f, ensure_ascii=False, indent=1)
    return found, unsure, missing


def main():
    ap = argparse.ArgumentParser(description='Find question pages in a rendered test bank and crop its exhibits.')
    ap.add_argument('pdf')
    ap.add_argument('bbox', help='pdftotext -bbox-layout output, or - to read the PDF directly')
    ap.add_argument('bank', help="parse_bank.py's JSON (updated in place)")
    ap.add_argument('outdir')
    ap.add_argument('prefix', help='file name prefix for the crops, e.g. ch4')
    ap.add_argument('--pages-out', help='also write {question id: {page, num}} to this file')
    ap.add_argument('--pages-only', action='store_true', help='find pages, draw no crops')
    a = ap.parse_args()
    try:
        run_crops(a.pdf, a.bbox, a.bank, a.outdir, a.prefix, a.pages_out, a.pages_only)
    except (RuntimeError, OSError, subprocess.CalledProcessError) as e:
        sys.exit(f'crops.py: {e}')


if __name__ == '__main__':
    main()
