#!/usr/bin/env python3
"""Stamp a built revision app before every delivery or upload.

usage: python3 scripts/stamp.py <app-folder> [--tz UTC] [--check]

* course/course.js: sets "updated" to the current date and time and "build" to a short hash of
  the content, so Settings shows exactly which content version a phone is running.
* index.html: adds ?v=<engine version> to engine/app.css, engine/app.js and engine/labs.* and
  ?v=<build> to course/course.js, so no browser, proxy or host cache can serve an old copy
  after an upload.
* .htaccess: copies the template's cache rules if the folder has none (Apache/LiteSpeed hosts
  such as Apache/LiteSpeed): app files are revalidated on every load, images are cached for a week.
With --check: verify without modifying files that course.js has exactly one "updated" and one
"build" key and that index.html ?v= tags match.
Prints the engine version, content build and time. Run it last, after every other build step."""
import argparse
import datetime
import hashlib
import os
import re
import shutil
import sys


def _find_top_keys(s, target_keys=('updated', 'build')):
    """Find top-level occurrences of target_keys inside `window.COURSE = { ... }`.

    Returns (course_open_idx, occurrences_dict) where each entry in occurrences_dict[k] is:
      {'key': k, 'val': val_str, 'prop_start': i0, 'prop_end': i1,
       'val_start': vs, 'val_end': ve, 'remove_start': rs, 'remove_end': re_}
    """
    m = re.search(r'window\.COURSE\s*=\s*\{', s)
    if not m:
        raise ValueError('course.js must assign window.COURSE = {...}')
    open_idx = m.end()
    n = len(s)
    i = open_idx
    brace_depth = 1
    bracket_depth = 0
    found = {k: [] for k in target_keys}

    def skip_ws_comments(pos):
        while pos < n:
            if s[pos].isspace():
                pos += 1
            elif s.startswith('//', pos):
                nl = s.find('\n', pos)
                pos = n if nl == -1 else nl + 1
            elif s.startswith('/*', pos):
                end = s.find('*/', pos + 2)
                pos = n if end == -1 else end + 2
            else:
                break
        return pos

    def read_string(pos):
        q = s[pos]
        j = pos + 1
        while j < n:
            ch = s[j]
            if ch == '\\':
                j += 2
            elif ch == q:
                return s[pos + 1:j], j + 1
            else:
                j += 1
        return s[pos + 1:], n

    expect_key = True
    while i < n and brace_depth > 0:
        i = skip_ws_comments(i)
        if i >= n:
            break
        ch = s[i]
        if ch in ('"', "'", '`'):
            if brace_depth == 1 and bracket_depth == 0 and expect_key and ch in ('"', "'"):
                prop_start = i
                key_name, after_key = read_string(i)
                colon_pos = skip_ws_comments(after_key)
                if colon_pos < n and s[colon_pos] == ':' and key_name in found:
                    val_pos = skip_ws_comments(colon_pos + 1)
                    if val_pos < n and s[val_pos] in ('"', "'"):
                        val_str, after_val = read_string(val_pos)
                        comma_pos = skip_ws_comments(after_val)
                        rem_end = comma_pos + 1 if (comma_pos < n and s[comma_pos] == ',') else after_val
                        while rem_end < n and s[rem_end] in ' \t':
                            rem_end += 1
                        if rem_end < n and s[rem_end] == '\r':
                            rem_end += 1
                        if rem_end < n and s[rem_end] == '\n':
                            # Only eat newline if property started on its own line
                            line_start = s.rfind('\n', 0, prop_start) + 1
                            if s[line_start:prop_start].strip() == '':
                                rem_start = line_start
                                rem_end += 1
                            else:
                                rem_start = prop_start
                        else:
                            rem_start = prop_start
                        found[key_name].append({
                            'key': key_name,
                            'val': val_str,
                            'prop_start': prop_start,
                            'prop_end': after_val,
                            'val_start': val_pos + 1,
                            'val_end': after_val - 1,
                            'remove_start': rem_start,
                            'remove_end': rem_end,
                        })
                        i = after_val
                        expect_key = False
                        continue
            _, i = read_string(i)
            expect_key = False
            continue

        if ch == '{':
            brace_depth += 1
            expect_key = True
            i += 1
        elif ch == '}':
            brace_depth -= 1
            expect_key = False
            i += 1
        elif ch == '[':
            bracket_depth += 1
            i += 1
        elif ch == ']':
            bracket_depth = max(0, bracket_depth - 1)
            i += 1
        elif ch == ',':
            if brace_depth == 1 and bracket_depth == 0:
                expect_key = True
            i += 1
        elif brace_depth == 1 and bracket_depth == 0 and expect_key and (ch.isalpha() or ch in ('_', '$')):
            prop_start = i
            j = i + 1
            while j < n and (s[j].isalnum() or s[j] in ('_', '$')):
                j += 1
            key_name = s[i:j]
            colon_pos = skip_ws_comments(j)
            if colon_pos < n and s[colon_pos] == ':' and key_name in found:
                val_pos = skip_ws_comments(colon_pos + 1)
                if val_pos < n and s[val_pos] in ('"', "'"):
                    val_str, after_val = read_string(val_pos)
                    comma_pos = skip_ws_comments(after_val)
                    rem_end = comma_pos + 1 if (comma_pos < n and s[comma_pos] == ',') else after_val
                    while rem_end < n and s[rem_end] in ' \t':
                        rem_end += 1
                    if rem_end < n and s[rem_end] == '\r':
                        rem_end += 1
                    if rem_end < n and s[rem_end] == '\n':
                        line_start = s.rfind('\n', 0, prop_start) + 1
                        if s[line_start:prop_start].strip() == '':
                            rem_start = line_start
                            rem_end += 1
                        else:
                            rem_start = prop_start
                    else:
                        rem_start = prop_start
                    found[key_name].append({
                        'key': key_name,
                        'val': val_str,
                        'prop_start': prop_start,
                        'prop_end': after_val,
                        'val_start': val_pos + 1,
                        'val_end': after_val - 1,
                        'remove_start': rem_start,
                        'remove_end': rem_end,
                    })
                    i = after_val
                    expect_key = False
                    continue
            i = j
            expect_key = False
        else:
            if ch == ':':
                expect_key = False
            i += 1

    return open_idx, found


def _compute_build(s, found):
    spans = sorted(
        [(occ['remove_start'], occ['remove_end']) for lst in found.values() for occ in lst],
        reverse=True,
    )
    bare = s
    for a, b in spans:
        bare = bare[:a] + bare[b:]
    return hashlib.sha256(bare.encode('utf8')).hexdigest()[:8]


def _read_engine_version(root):
    app_js = os.path.join(root, 'engine', 'app.js')
    m = re.search(r"""ENGINE_VERSION\s*=\s*(['"])([0-9.]+)\1""", open(app_js, encoding='utf8').read())
    if not m:
        raise ValueError(f'ENGINE_VERSION not found in {app_js}')
    return m.group(2)


def _engine_refs(html_text):
    """Engine asset paths loaded by index.html (<script src>, <link href>), in page order."""
    refs = []
    for m in re.finditer(r'''(?:src|href)\s*=\s*["'](engine/[^"'?]+)''', html_text):
        path = m.group(1)
        if path not in refs:
            refs.append(path)
    return refs


def check_app(root):
    cj = os.path.join(root, 'course', 'course.js')
    s = open(cj, encoding='utf8').read()
    eng = _read_engine_version(root)
    _, found = _find_top_keys(s)
    errs = []
    for k in ('updated', 'build'):
        occs = found[k]
        if len(occs) == 0:
            errs.append(f'course.js: missing "{k}" key')
        elif len(occs) > 1:
            lines = [s[:o['prop_start']].count('\n') + 1 for o in occs]
            errs.append(f'course.js: {len(occs)} "{k}" keys found (lines {lines})')
        elif not occs[0]['val'].strip():
            errs.append(f'course.js: empty "{k}" value')
    build_val = found['build'][-1]['val'] if found['build'] else ''
    ix = os.path.join(root, 'index.html')
    if os.path.exists(ix):
        h = open(ix, encoding='utf8').read()
        refs = _engine_refs(h)
        for required in ('engine/app.css', 'engine/app.js'):
            if required not in refs:
                refs.append(required)
        targets = [(path, eng) for path in refs]
        targets.append(('course/course.js', build_val))
        for path, v in targets:
            m = re.search(r'(["\'])%s(?:\?v=([^"\']*))?\1' % re.escape(path), h)
            if not m:
                errs.append(f'index.html: missing link to {path}')
            elif m.group(2) != v:
                errs.append(f'index.html: {path}?v={m.group(2) or ""} does not match {v}')
    if errs:
        for e in errs:
            print('FAIL:', e, file=sys.stderr)
        return 1
    print(f'ok: engine {eng} · build {build_val} · updated {found["updated"][0]["val"]}')
    return 0


def stamp_app(root, tz='UTC'):
    now = datetime.datetime.now(__import__('zoneinfo').ZoneInfo(tz or 'UTC'))
    cj = os.path.join(root, 'course', 'course.js')
    s = open(cj, encoding='utf8').read()
    eng = _read_engine_version(root)
    open_idx, found = _find_top_keys(s)
    build = _compute_build(s, found)
    stamp = now.strftime('%Y-%m-%d %H:%M')
    values = {'updated': stamp, 'build': build}

    # Build edit list: keep last occurrence of each key (the one JS applies at runtime),
    # remove any earlier duplicates, and insert missing keys right after `window.COURSE = {`.
    edits = []
    inserts = []
    for k in ('build', 'updated'):
        occs = found[k]
        if not occs:
            inserts.append(f'"{k}": "{values[k]}", ')
        else:
            for dup in occs[:-1]:
                edits.append((dup['remove_start'], dup['remove_end'], ''))
            last = occs[-1]
            edits.append((last['val_start'], last['val_end'], values[k]))
    if inserts:
        edits.append((open_idx, open_idx, ''.join(inserts)))

    for a, b, rep in sorted(edits, key=lambda x: (x[0], x[1]), reverse=True):
        s = s[:a] + rep + s[b:]

    with open(cj, 'w', encoding='utf8', newline='\n') as f:
        f.write(s)

    ix = os.path.join(root, 'index.html')
    h = open(ix, encoding='utf8').read()
    targets = [(path, eng) for path in _engine_refs(h)]
    for required in ('engine/app.css', 'engine/app.js'):
        if required not in [p for p, _ in targets]:
            targets.append((required, eng))
    targets.append(('course/course.js', build))
    for path, v in targets:
        h = re.sub(r'(["\'])%s(\?v=[^"\']*)?\1' % re.escape(path), r'\g<1>%s?v=%s\g<1>' % (path, v), h)
    with open(ix, 'w', encoding='utf8', newline='\n') as f:
        f.write(h)

    ht = os.path.join(root, '.htaccess')
    tpl = os.environ.get('REV_HTACCESS') or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'template', '.htaccess'
    )
    if not os.path.exists(ht) and os.path.exists(tpl):
        shutil.copy(tpl, ht)
    print(f'engine {eng} · content build {build} · updated {stamp}')
    return 0


def main():
    ap = argparse.ArgumentParser(description='Stamp a built revision app before delivery or upload.')
    ap.add_argument('app', help='App folder (containing index.html, engine/, course/)')
    ap.add_argument('--tz', default='UTC', help='IANA time zone (default: UTC)')
    ap.add_argument('--check', action='store_true', help='Verify single updated/build keys and ?v= links')
    args = ap.parse_args()
    if args.check:
        sys.exit(check_app(args.app))
    sys.exit(stamp_app(args.app, args.tz))


if __name__ == '__main__':
    main()
