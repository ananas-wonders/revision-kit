#!/usr/bin/env python3
"""Preview figures as a phone or desktop browser shows them.

usage:
  python3 scripts/figprev.py --figs path/to/figs.py [--figs path/to/figs_n.py ...] [fid ...] [--wide] [--dark] [--css app.css] [--out dir]
  python3 scripts/figprev.py [--course path/to/course.js] [fid ...] [--wide] [--dark] [--out dir]

Writes PNG previews and prints checks: viewBox width/height, scale, smallest rendered
label size in px, and any text that leaves the canvas. Without --wide it renders the
narrow (phone, 375 px) layout registered with @fig_pair (or class fig-n)."""
import argparse
import asyncio
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'scripts'))
sys.path.insert(0, os.path.join(REPO, 'tests'))

from figkit import figure
from fontroute import route_fonts
from playwright.async_api import async_playwright


def _load_course(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'window\.COURSE\s*=\s*', s)
    if not m:
        raise ValueError(f'{path}: must assign window.COURSE = {{...}}')
    body = s[m.end():].strip().rstrip(';').strip()
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        js = s + '\nprocess.stdout.write(JSON.stringify(window.COURSE));'
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
            f.write('var window={};\n' + js)
            tmp = f.name
        out = subprocess.run(['node', tmp], capture_output=True, text=True, encoding='utf-8')
        os.unlink(tmp)
        if out.returncode:
            raise RuntimeError(f'Could not parse {path}: {out.stderr[:500]}')
        return json.loads(out.stdout)


def _extract_course_figures(course_path):
    C = _load_course(course_path)
    wide_map = {}
    narrow_map = {}
    figs = []
    idx = 0
    for ch, html in (C.get('notes') or {}).items():
        for m in re.finditer(r'<figure\b([^>]*)>(.*?)</figure>', html, re.S):
            idx += 1
            attrs, body = m.group(1), m.group(2)
            fn_m = re.search(r'<span\s+class=["\']fn["\'][^>]*>(.*?)</span>', body, re.S)
            fn_label = re.sub(r'<[^>]+>', '', fn_m.group(1)).strip() if fn_m else f'Figure {idx}'
            fid = re.sub(r'[^a-z0-9]+', '-', fn_label.lower()).strip('-') or f'fig-{idx}'
            cap_m = re.search(r'<figcaption\b[^>]*>(.*?)</figcaption>', body, re.S)
            cap_html = cap_m.group(1) if cap_m else ''
            cap_html = re.sub(r'^<span\s+class=["\']fn["\'][^>]*>.*?</span>\s*', '', cap_html, flags=re.S)
            svgs = re.findall(r'<svg\b[^>]*>.*?</svg>', body, re.S)
            w_svg = next((sv for sv in svgs if 'fig-w' in sv.split('>', 1)[0]), svgs[0] if svgs else '')
            n_svg = next((sv for sv in svgs if 'fig-n' in sv.split('>', 1)[0]), None)
            if w_svg:
                w_svg_clean = re.sub(r'\sclass="[^"]*"', '', w_svg, count=1)
                wide_map[fid] = (w_svg_clean, fn_label, cap_html)
                if n_svg:
                    n_svg_clean = re.sub(r'\sclass="[^"]*"', '', n_svg, count=1)
                    narrow_map[fid] = n_svg_clean
                figs.append(fid)
    return figs, wide_map, narrow_map


def _load_fig_modules(paths):
    mods = []
    for p in paths:
        ap = os.path.abspath(p)
        parent = os.path.dirname(ap)
        if parent not in sys.path:
            sys.path.insert(1, parent)
        name = os.path.splitext(os.path.basename(ap))[0]
        spec = importlib.util.spec_from_file_location(name, ap)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        mods.append(mod)
    figs, figs_n = {}, {}
    for mod in mods:
        figs.update(getattr(mod, 'FIGS', {}))
        figs_n.update(getattr(mod, 'FIGS_N', {}))
    return figs, figs_n


async def _run(items, css, out_dir, wide, dark):
    os.makedirs(out_dir, exist_ok=True)
    problems = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        W = 900 if wide else 375
        pg = await b.new_page(viewport={'width': W, 'height': 700}, device_scale_factor=2)
        await route_fonts(pg)
        for fid, label, html_fig in items:
            if html_fig is None:
                print(fid, 'NO NARROW LAYOUT REGISTERED')
                continue
            html = (
                f'<!doctype html><html data-theme="{"dark" if dark else "light"}"><head><meta charset="utf-8">'
                '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&family=Chivo+Mono:wght@400;600&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap">'
                f'<style>{css}\nbody{{margin:0;padding:16px;background:var(--surface)}} figure.fig svg{{min-width:0!important}}</style>'
                f'</head><body><div class="notes">{html_fig}</div></body></html>'
            )
            await pg.set_content(html)
            await pg.evaluate('() => document.fonts.ready')
            await pg.wait_for_timeout(150)
            r = await pg.evaluate("""()=>{
                const s=document.querySelector('figure.fig svg');
                if(!s) return {error:'no svg'};
                const b=s.getBoundingClientRect(), vb=s.viewBox.baseVal, k=vb.width?b.width/vb.width:1;
                let min=99, out=[];
                s.querySelectorAll('text').forEach(t=>{
                    if(!t.textContent.trim()) return;
                    const fs=parseFloat(getComputedStyle(t).fontSize)*k;
                    if(fs<min) min=fs;
                    const r=t.getBoundingClientRect();
                    if(r.left<b.left-1||r.right>b.right+1||r.top<b.top-1||r.bottom>b.bottom+1)
                        out.push(t.textContent.trim().slice(0,30));
                });
                return {vbw:vb.width,vbh:vb.height,scale:+k.toFixed(2),minLabelPx:min===99?0:+min.toFixed(1),clipped:out};
            }""")
            el = await pg.query_selector('figure.fig')
            path = os.path.join(out_dir, f'{fid}{"_wide" if wide else ""}{"_dark" if dark else ""}.png')
            await el.screenshot(path=path)
            flag = []
            if 'error' in r:
                flag.append(r['error'])
            else:
                if not wide and r['minLabelPx'] and r['minLabelPx'] < 10.0:
                    flag.append('LABELS TOO SMALL (<10px)')
                if r['clipped']:
                    flag.append('TEXT OUTSIDE CANVAS')
            if flag:
                problems += 1
            print(fid, r, path, ' '.join(flag) or 'ok')
        await b.close()
    return problems


def main():
    ap = argparse.ArgumentParser(description='Preview figures at phone (375px) or desktop (900px) width.')
    ap.add_argument('ids', nargs='*', help='Figure IDs to render (default: all registered)')
    ap.add_argument('--figs', action='append', default=[], help='Python figure module path (repeatable)')
    ap.add_argument('--course', help='Extract figures from a built course.js (defaults to template if --figs omitted)')
    ap.add_argument('--css', default=os.path.join(REPO, 'assets', 'template', 'engine', 'app.css'), help='Path to engine app.css')
    ap.add_argument('--out', default=tempfile.mkdtemp(prefix='figprev_'), help='Output directory for PNG screenshots')
    ap.add_argument('--wide', action='store_true', help='Render desktop wide layouts at 900 px')
    ap.add_argument('--dark', action='store_true', help='Render in dark mode')
    args = ap.parse_args()

    css = open(args.css, encoding='utf-8').read()
    items = []

    if args.figs:
        figs, figs_n = _load_fig_modules(args.figs)
        ids = args.ids or list(figs.keys())
        for fid in ids:
            if fid not in figs:
                print(fid, 'UNKNOWN FIGURE ID', file=sys.stderr)
                sys.exit(2)
            fn, cap = figs[fid]
            if args.wide:
                items.append((fid, 'Figure', figure(fn(), 'Figure', cap)))
            elif fid in figs_n:
                items.append((fid, 'Figure', figure(figs_n[fid](), 'Figure', cap)))
            else:
                items.append((fid, 'Figure', None))
    else:
        course_path = args.course or os.path.join(REPO, 'assets', 'template', 'course', 'course.js')
        all_ids, wide_map, narrow_map = _extract_course_figures(course_path)
        ids = args.ids or all_ids
        for fid in ids:
            if fid not in wide_map:
                print(fid, 'UNKNOWN FIGURE ID', file=sys.stderr)
                sys.exit(2)
            w_svg, fn_label, cap = wide_map[fid]
            if args.wide:
                html_fig = f'<figure class="fig"><div class="fig-scroll">{w_svg}</div><figcaption><span class="fn">{fn_label}</span>{cap}</figcaption></figure>'
                items.append((fid, fn_label, html_fig))
            elif fid in narrow_map:
                html_fig = f'<figure class="fig"><div class="fig-scroll">{narrow_map[fid]}</div><figcaption><span class="fn">{fn_label}</span>{cap}</figcaption></figure>'
                items.append((fid, fn_label, html_fig))
            else:
                items.append((fid, fn_label, None))

    if not items:
        print('No figures to render.', file=sys.stderr)
        sys.exit(1)

    problems = asyncio.run(_run(items, css, args.out, args.wide, args.dark))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
