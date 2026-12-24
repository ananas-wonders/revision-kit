#!/usr/bin/env python3
"""LibreOffice mis-renders the VML relative moveto ('t'), which turns sloped curves flat.
Rewrite every VML path so 't dx,dy' becomes an absolute 'm x,y' (and 'r'/'v' become 'l'/'c').

usage: fixvml.py in.docx out.docx

A path whose position depends on a formula reference ('@0') can't be computed here. It is left
exactly as it was and reported, so check those figures in the rendered pages.
"""
import re
import sys
import zipfile

# Two-letter commands first: 'xt' is close + relative moveto, but 'qx' is one command.
CMD = r'nf|ns|ae|al|at|ar|wa|wr|qx|qy|qb|h[a-i]|[mlcxetrv]'
TOKEN_RE = re.compile(rf'({CMD})|([@#]\d+)|(-?\d+)|(,)')
NO_ARGS = {'x', 'e', 'nf', 'ns'}
# commands after which we no longer know the pen position
UNKNOWN_END = {'ae', 'al', 'at', 'ar', 'wa', 'wr'}


def parse_path(p):
    """'m0,0l10,xt5,5e' -> [('m', [0, 0]), ('l', [10, 0]), ('x', []), ('t', [5, 5]), ('e', [])]"""
    seq, gap = [], True          # gap: a comma here means an empty value, which VML reads as 0
    for cmd, ref, num, comma in TOKEN_RE.findall(p):
        if cmd:
            if seq and seq[-1][1] and gap:
                seq[-1][1].append(0)
            seq.append((cmd, []))
            gap = True
        elif not seq:
            return None
        elif comma:
            if gap:
                seq[-1][1].append(0)
            gap = True
        else:
            seq[-1][1].append(ref or int(num))
            gap = False
    if seq and seq[-1][1] and gap:
        seq[-1][1].append(0)
    return seq


def fix_path(p):
    """The path without relative movetos, or None when it depends on a formula reference."""
    seq = parse_path(p)
    if seq is None or not any(c in 'tv' for c, _ in seq):
        return p
    out = []
    pen = start = (0, 0)         # None = position unknown

    def pad(n, size):
        return n + [0] * (-len(n) % size or (size if not n else 0))

    for c, n in seq:
        refs = any(isinstance(v, str) for v in n)
        if c in 'trv':
            n = pad(n, 6 if c == 'v' else 2)
            if refs or pen is None:
                return None
            pts, (bx, by) = [], pen
            for k in range(0, len(n), 6 if c == 'v' else 2):
                for j in range(k, k + (6 if c == 'v' else 2), 2):
                    pts.append((bx + n[j], by + n[j + 1]))
                bx, by = pts[-1]
            pen = (bx, by)
            if c == 't':
                start = pen
            out.append({'t': 'm', 'r': 'l', 'v': 'c'}[c] + ','.join(f'{x},{y}' for x, y in pts))
            continue
        if c == 'x':
            pen = start          # closing a subpath returns the pen to where it began
        elif c in UNKNOWN_END or c.startswith('h'):
            pen = None
        elif c not in NO_ARGS:
            n = pad(n, 6 if c == 'c' else 2)
            pen = None if any(isinstance(v, str) for v in n[-2:]) else (n[-2], n[-1])
            if c == 'm':
                start = pen
        out.append(c + ','.join(map(str, n)))
    return ''.join(out)


def fix_docx(src, dst):
    """-> (paths fixed, paths left alone because they use formula references)"""
    fixed = left = 0

    def rep(m):
        nonlocal fixed, left
        new = fix_path(m.group(2))
        if new is None:
            left += 1
            return m.group(0)
        fixed += new != m.group(2)
        return m.group(1) + new + m.group(3)

    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            d = zi.read(it.filename)
            if it.filename == 'word/document.xml':
                d = re.sub(r'(\spath=")([^"]*)(")', rep, d.decode('utf8')).encode('utf8')
            zo.writestr(it, d)
    return fixed, left


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    fixed, left = fix_docx(*sys.argv[1:3])
    print('paths fixed', fixed)
    if left:
        print(f'paths left as they were {left} (they use formula references): check those figures by eye')


if __name__ == '__main__':
    main()
