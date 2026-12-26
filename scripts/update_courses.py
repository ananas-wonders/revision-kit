#!/usr/bin/env python3
"""Update one or more built revision apps with a newer engine and re-verify.

Copies engine/ (preserving any existing engine/sync-data/), sw.js, and
.htaccess from <engine-src> into each <course-app-folder>, runs stamp.py,
runs the standard checks (node syntax, stamp --check, check_course --strict,
search_check, phone_check, tests/run_all.py), packages <course>-upload.zip
with dotfiles (.htaccess included) and without _source/docs/sync-data, and
prints a summary table.

usage:
  python3 scripts/update_courses.py <engine-src> <course-app-folder> [...]
      [--tz UTC] [--zip-dir DIR] [--skip-phone] [--skip-tests] [--no-zip]
exit code 0 = all courses passed all checks, 1 = any check failed.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
TESTS_RUN = REPO / 'tests' / 'run_all.py'

UPLOAD_FILES = ('index.html', 'sw.js', 'manifest.webmanifest', '.htaccess')
UPLOAD_DIRS = ('engine', 'course', 'icons')
SKIP_NAMES = {'__pycache__', '.DS_Store', 'Thumbs.db', 'sync-data'}


def read_engine_version(app_dir):
    app_js = Path(app_dir) / 'engine' / 'app.js'
    if not app_js.is_file():
        return '?'
    text = app_js.read_text(encoding='utf-8')
    m = re.search(r'''ENGINE_VERSION\s*=\s*['"]([0-9]+\.[0-9]+\.[0-9]+)['"]''', text)
    return m.group(1) if m else '?'


LABS_CSS = '<link rel="stylesheet" href="engine/labs.css">'
LABS_JS = '<script src="engine/labs.js"></script>'


def _insert_after_line(text, anchor, tag, marker):
    """Put `tag` on its own line straight after the line containing `anchor`, once.

    `marker` is the path the tag loads: checking it (not the whole tag) keeps this
    idempotent after stamp.py has added ?v=. Keeps indentation and line endings."""
    if marker in text:
        return text
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if anchor not in line:
            continue
        indent = line[:len(line) - len(line.lstrip())]
        nl = '\r\n' if line.endswith('\r\n') else '\n'
        if not line.endswith(('\n', '\r')):
            lines[i] = line + nl
        lines.insert(i + 1, indent + tag + nl)
        return ''.join(lines)
    return text


FONT_FAMILIES = {
    'Chivo+Mono': 'Chivo+Mono:wght@400;500;600',
    'Literata': 'Literata:ital,opsz,wght@0,7..72,400..700;1,7..72,400..600',
    'STIX+Two+Text': 'STIX+Two+Text:ital,wght@0,400..700;1,400..700',
}


def _ensure_fonts_link(text):
    """Make sure index.html's Google Fonts URL loads Literata 400..700/400..600, Chivo Mono 400;500;600 and STIX Two Text (formulas)."""
    m = re.search(r'https://fonts\.googleapis\.com/css2\?[^"\']+', text)
    if not m:
        return text
    raw_url = m.group(0)
    url = html.unescape(raw_url)
    base, _, query = url.partition('?')
    parts = [p for p in query.split('&') if p]
    out_parts, seen = [], set()
    for p in parts:
        if p.startswith('family='):
            fam = p[len('family='):].split(':')[0]
            if fam in FONT_FAMILIES:
                if fam in seen:
                    continue
                out_parts.append('family=' + FONT_FAMILIES[fam])
                seen.add(fam)
                continue
        out_parts.append(p)
    for fam, val in FONT_FAMILIES.items():
        if fam not in seen:
            out_parts.append('family=' + val)
    new_url = base + '?' + '&'.join(out_parts)
    if '&amp;' in raw_url:
        new_url = new_url.replace('&', '&amp;')
    return text[:m.start()] + new_url + text[m.end():]


def sync_engine_files(src_dir, dst_dir):
    src_dir = Path(src_dir).resolve()
    dst_dir = Path(dst_dir).resolve()
    if src_dir == dst_dir:
        return
    src_eng = src_dir / 'engine'
    dst_eng = dst_dir / 'engine'
    dst_eng.mkdir(parents=True, exist_ok=True)
    # engine/ is copied whole, so a new engine file (labs.js, labs.css) needs no list here
    for item in src_eng.iterdir():
        if item.name in SKIP_NAMES:
            continue
        target = dst_eng / item.name
        if item.is_dir():
            shutil.copytree(
                item,
                target,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'sync-data', '.DS_Store'),
            )
        else:
            shutil.copy2(item, target)
    for fname in ('sw.js', '.htaccess'):
        sf = src_dir / fname
        if sf.is_file():
            shutil.copy2(sf, dst_dir / fname)
    # a course built before Labs has the files but not the tags; add them once so the
    # engine is actually loaded. stamp.py runs next and stamps ?v= onto them.
    ix = dst_dir / 'index.html'
    if ix.is_file():
        text = ix.read_text(encoding='utf-8')
        new = text
        if (dst_eng / 'labs.css').is_file():
            new = _insert_after_line(new, 'engine/app.css', LABS_CSS, 'engine/labs.css')
        if (dst_eng / 'labs.js').is_file():
            new = _insert_after_line(new, 'engine/app.js', LABS_JS, 'engine/labs.js')
        new = _ensure_fonts_link(new)
        if new != text:
            ix.write_text(new, encoding='utf-8', newline='\n')


def run_step(label, cmd):
    print(f'  [{label}] ...', flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    ok = r.returncode == 0
    status = 'PASS' if ok else f'FAIL (exit {r.returncode})'
    print(f'  [{label}] {status}', flush=True)
    if not ok:
        out = (r.stdout or '').strip()
        err = (r.stderr or '').strip()
        for block in (out, err):
            if block:
                lines = block.splitlines()
                for line in lines[:20]:
                    print(f'      {line}', flush=True)
                if len(lines) > 20:
                    print(f'      ... ({len(lines) - 20} more lines)', flush=True)
    return ok


def write_upload_zip(course_dir, zip_path):
    course_dir = Path(course_dir).resolve()
    zip_path = Path(zip_path).resolve()
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in UPLOAD_FILES:
            fp = course_dir / fname
            if fp.is_file():
                zf.write(fp, fname)
                count += 1
        for dname in UPLOAD_DIRS:
            dp = course_dir / dname
            if not dp.is_dir():
                continue
            for root, dirs, files in os.walk(dp):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_NAMES)
                for f in sorted(files):
                    if f in SKIP_NAMES or f.endswith('.pyc'):
                        continue
                    fp = Path(root) / f
                    arc = fp.relative_to(course_dir).as_posix()
                    zf.write(fp, arc)
                    count += 1
    return count


def visual_state(course_dir):
    """(passed, required, line) of the visual review kept beside the app, or (True, False, '') when there is no source folder"""
    from visual_review import summary
    for src in [course_dir.parent / 'course-src', course_dir.parent / '_source']:
        if src.is_dir():
            ok, required, line = summary(src / 'verification', course_dir)
            return ok, required, line + ('' if ok or required else ' Recommended for this course.')
    return True, False, ''


def format_table(rows):
    headers = ('course', 'old engine', 'new engine', 'checks', 'upload zip')
    widths = [len(h) for h in headers]
    for r in rows:
        for i, cell in enumerate(r):
            widths[i] = max(widths[i], len(cell))
    fmt = '  '.join(f'{{:<{w}}}' for w in widths)
    sep = '  '.join('-' * w for w in widths)
    lines = [fmt.format(*headers), sep]
    for r in rows:
        lines.append(fmt.format(*r))
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description='Update course apps with a newer engine, stamp, check, and package upload zips.')
    ap.add_argument('engine_src', help='Source template/app folder containing engine/, sw.js, .htaccess')
    ap.add_argument('courses', nargs='+', help='One or more built course app folders to update')
    ap.add_argument('--tz', default='UTC', help='IANA timezone passed to stamp.py (default: UTC)')
    ap.add_argument('--zip-dir', help='Directory to write <course>-upload.zip files (default: each course parent)')
    ap.add_argument('--skip-phone', action='store_true', help='Skip phone_check.py (faster smoke runs)')
    ap.add_argument('--skip-tests', action='store_true', help='Skip tests/run_all.py')
    ap.add_argument('--no-zip', action='store_true', help='Do not create <course>-upload.zip')
    args = ap.parse_args()

    engine_src = Path(args.engine_src)
    if not (engine_src / 'engine' / 'app.js').is_file():
        sys.exit(f'Error: {engine_src} does not look like an app/engine folder (missing engine/app.js)')

    new_ver = read_engine_version(engine_src)
    has_node = shutil.which('node') is not None
    summary_rows = []
    any_fail = False

    for c_arg in args.courses:
        course_dir = Path(c_arg).resolve()
        if not (course_dir / 'course' / 'course.js').is_file():
            print(f'FAIL {course_dir}: missing course/course.js', file=sys.stderr)
            summary_rows.append((course_dir.name, '?', new_ver, 'FAIL (invalid)', '-'))
            any_fail = True
            continue

        old_ver = read_engine_version(course_dir)
        print(f'=== Updating {course_dir.name} ({old_ver} -> {new_ver}) ===', flush=True)
        sync_engine_files(engine_src, course_dir)

        stamp_cmd = [sys.executable, str(SCRIPTS / 'stamp.py'), str(course_dir)]
        if args.tz:
            stamp_cmd.extend(['--tz', args.tz])

        checks = [
            ('stamp', stamp_cmd),
            ('stamp --check', [sys.executable, str(SCRIPTS / 'stamp.py'), str(course_dir), '--check']),
        ]
        if has_node:
            node_targets = ['sw.js', 'course/course.js']
            eng_dir = course_dir / 'engine'
            if eng_dir.is_dir():
                node_targets.extend(
                    p.relative_to(course_dir).as_posix() for p in sorted(eng_dir.glob('*.js')))
            for js_rel in dict.fromkeys(node_targets):
                jp = course_dir / js_rel
                if jp.is_file():
                    checks.append((f'node {js_rel}', ['node', '--check', str(jp)]))
        checks.append(('check_course --strict', [sys.executable, str(SCRIPTS / 'check_course.py'), str(course_dir / 'course' / 'course.js'), '--strict']))
        checks.append(('search_check', [sys.executable, str(SCRIPTS / 'search_check.py'), str(course_dir)]))
        if not args.skip_phone:
            checks.append(('phone_check', [sys.executable, '-u', str(SCRIPTS / 'phone_check.py'), str(course_dir), '--widths', '320,375']))
        if not args.skip_tests and TESTS_RUN.is_file():
            checks.append(('tests/run_all', [sys.executable, str(TESTS_RUN), str(course_dir)]))

        passed = 0
        failed_names = []
        for label, cmd in checks:
            if run_step(label, cmd):
                passed += 1
            else:
                failed_names.append(label)

        look_ok, look_required, look_line = visual_state(course_dir)
        if look_line:
            print(look_line, flush=True)
        if look_required and not look_ok:
            failed_names.append('visual review')
        zip_label = '-'
        if look_required and not look_ok:
            zip_label = 'none until the visual review passes'
        elif not args.no_zip:
            zdir = Path(args.zip_dir).resolve() if args.zip_dir else course_dir.parent
            zpath = zdir / f'{course_dir.name}-upload.zip'
            nfiles = write_upload_zip(course_dir, zpath)
            zip_label = f'{zpath.name} ({nfiles} files)'

        total = len(checks) + (1 if look_required else 0)
        passed += 1 if look_required and look_ok else 0
        if failed_names:
            any_fail = True
            chk_str = f'FAIL ({passed}/{total}: {", ".join(failed_names)})'
        else:
            chk_str = f'PASS ({passed}/{total})'
        summary_rows.append((course_dir.name, old_ver, read_engine_version(course_dir), chk_str, zip_label))

    print('\n' + format_table(summary_rows), flush=True)
    sys.exit(1 if any_fail else 0)


if __name__ == '__main__':
    main()
