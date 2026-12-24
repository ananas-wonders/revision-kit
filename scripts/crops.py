"""Crop exhibits (and whole questions) from a LibreOffice render of the test bank.
usage: crops.py bank.pdf bank.bbox.html bank.json outdir prefix"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from lxml import etree
from PIL import Image, ImageChops


def _render_page(pdf, pi, dpi, tmp_dir):
    f = os.path.join(tmp_dir, f'pg_{pi + 1}.png')
    if not os.path.exists(f):
        if shutil.which('pdftoppm'):
            subprocess.run(
                ['pdftoppm', '-f', str(pi + 1), '-l', str(pi + 1), '-r', str(dpi), '-png', '-singlefile', pdf, f[:-4]],
                stderr=subprocess.DEVNULL,
                check=True,
            )
        else:
            try:
                import fitz
            except ImportError:
                raise RuntimeError('Neither pdftoppm nor PyMuPDF (fitz) is installed to render PDF pages')
            doc = fitz.open(pdf)
            pix = doc[pi].get_pixmap(dpi=dpi)
            pix.save(f)
            doc.close()
    return Image.open(f).convert('RGB')


def run_crops(pdf, bbox, bj, out, pre):
    os.makedirs(out, exist_ok=True)
    DPI = 200
    S = DPI / 72
    doc = etree.parse(bbox, etree.HTMLParser())
    pages = doc.findall('.//page')
    qpos = {}
    meta = []
    numlines = []
    norm = lambda t: re.sub(r'[^a-z0-9]', '', re.sub(r'<[^>]+>', '', t).lower())
    for pi, pg in enumerate(pages):
        for ln in pg.iter('line'):
            t = ' '.join(w.text or '' for w in ln.iter('word')).strip()
            x = float(ln.get('xmin'))
            y0 = float(ln.get('ymin'))
            y1 = float(ln.get('ymax'))
            m = re.match(r'^(\d+)\.\s', t)
            if m and x < 100:
                numlines.append((pi, y0, norm(t[m.end():])))
            if re.match(r'^(ANS|NAT|LOC|MSC|TOP|PTS|DIF|REF):?', t) or (y1 < 62):
                meta.append((pi, y1))
    data = json.load(open(bj, encoding='utf-8'))
    k = 0
    miss = 0
    for q in data['q']:
        key = norm(q['stem'])[:18]
        for j in range(k, min(k + 12, len(numlines))):
            if numlines[j][2][:18] == key or (key and numlines[j][2].startswith(key[:10])):
                qpos[q['n']] = numlines[j][:2]
                k = j + 1
                break
        else:
            miss += 1
    print('unmatched questions', miss)

    tmp_dir = tempfile.mkdtemp(prefix='crops_')
    cache = {}
    try:
        def page(pi):
            if pi not in cache:
                cache[pi] = _render_page(pdf, pi, DPI, tmp_dir)
            return cache[pi]

        def trim(im):
            bg = Image.new('RGB', im.size, (255, 255, 255))
            d = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 40 else 0)
            b = d.getbbox()
            return im.crop((max(0, b[0] - 12), max(0, b[1] - 12), min(im.width, b[2] + 12), min(im.height, b[3] + 12))) if b else None

        def region(pi, ya, yb):
            im = page(pi)
            return trim(im.crop((int(58 * S), int(ya * S), int(556 * S), int(yb * S))))

        def above(n):
            pi, y = qpos[n]
            prev = [m[1] for m in meta if m[0] == pi and m[1] < y - 2]
            top = max(prev) if prev else 62
            im = region(pi, top + 2, y - 3)
            if (im is None or im.height < 40) and pi > 0:  # exhibit sits at the bottom of the previous page
                prev = [m[1] for m in meta if m[0] == pi - 1]
                im = region(pi - 1, (max(prev) if prev else 62) + 2, 738)
            return im

        made = {}
        for x in data['x']:
            if not x['img']:
                continue
            users = [q['n'] for q in data['q'] if q['ex'] == x['id']]
            if not users:
                print('no users', x['id'])
                continue
            if users[0] not in qpos:
                print('missing qpos', x['id'], users[0])
                continue
            im = above(users[0])
            if im is None:
                print('EMPTY', x['id'])
                continue
            fn = f'{pre}-{x["id"].split("-")[1]}.png'
            im.save(os.path.join(out, fn), optimize=True)
            x['src'] = fn
            made[x['id']] = im.size
        for n in data.get('qcrop', []):   # whole-question crops (graph options etc.)
            if n not in qpos:
                continue
            pi, y = qpos[n]
            nxt = [m[1] for m in meta if m[0] == pi and m[1] > y]
            im = region(pi, y - 2, min(nxt) - 12 if nxt else 738)
            if im is not None:
                fn = f'{pre}-q{n:03d}.png'
                im.save(os.path.join(out, fn), optimize=True)
        with open(bj, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=0)
        print('crops', len(made), 'qnums found', len(qpos))
    finally:
        for im in cache.values():
            im.close()
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == '__main__':
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    run_crops(*sys.argv[1:6])
