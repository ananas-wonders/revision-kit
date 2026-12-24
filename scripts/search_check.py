#!/usr/bin/env python3
"""search_check.py: run a course's searchTests through the real engine search.

usage: search_check.py path/to/app [--show N]

Needs Playwright (pip install playwright && playwright install chromium).
Each entry in COURSE.searchTests is {q, expect}: one of the top 3 results must
have a title containing `expect` (case-insensitive). Prints the top results for
every query and exits 1 if any test fails. Add a test whenever you find a
search that returned the wrong thing, so it can't regress.
"""
import asyncio
import json
import os
import re
import sys
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'tests'))
from fontroute import route_fonts


def _ui_init_script(app_dir: Path) -> str:
    """Skip tour/setup: set rev-tour-v1=done and pre-seed U.setup.done when course id is known."""
    js = "try{localStorage.setItem('rev-tour-v1','done');"
    cj = app_dir / 'course' / 'course.js'
    if cj.is_file():
        m = re.search(r'\bid\s*:\s*["\']([^"\']+)["\']', cj.read_text(encoding='utf-8'))
        if m:
            key = f'rev:{m.group(1)}:ui'
            js += (f"var _k={json.dumps(key)};var _u={{}};try{{_u=JSON.parse(localStorage.getItem(_k)||'{{}}')||{{}};}}catch(e){{}}"
                   "_u.setup=Object.assign({v:1,step:0},_u.setup,{done:true});localStorage.setItem(_k,JSON.stringify(_u));")
    return js + "}catch(e){}"


async def main(app, show):
    from playwright.async_api import async_playwright
    app_dir = Path(app).resolve()
    url = app_dir.joinpath('index.html').as_uri()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page()
        await pg.add_init_script(_ui_init_script(app_dir))
        await route_fonts(pg)
        await pg.goto(url)
        await pg.evaluate("() => document.fonts.ready")
        await pg.wait_for_timeout(300)
        course_id = await pg.evaluate("() => (window.COURSE && window.COURSE.id) || ''")
        tests = await pg.evaluate("window.REVISION.course.searchTests||[]")
        if course_id != 'demo101' and len(tests) < 15:
            print(f'WARN: {course_id or "course"}: only {len(tests)} searchTests (recommended ≥ 15)', flush=True)
        if not tests:
            print('No searchTests in course.js')
            await b.close()
            return 0
        fails = 0
        for t in tests:
            hits = await pg.evaluate("q=>REVISION.search(q).slice(0,%d)" % max(show, 3), t['q'])
            ok = any(t['expect'].lower() in h['title'].lower() for h in hits[:3])
            fails += not ok
            print(('PASS ' if ok else 'FAIL ') + repr(t['q']) + '  (expect "' + t['expect'] + '")')
            for h in hits[:show]:
                print('      ', h['kind'].ljust(5), h['title'][:70])
        await b.close()
        print(f'{len(tests) - fails}/{len(tests)} passed')
        return 1 if fails else 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    show = int(sys.argv[sys.argv.index('--show') + 1]) if '--show' in sys.argv else 3
    sys.exit(asyncio.run(main(sys.argv[1], show)))
