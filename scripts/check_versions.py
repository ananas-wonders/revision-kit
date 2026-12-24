#!/usr/bin/env python3
"""Check that skill and engine version strings agree across the kit.

Checks skill version across:
  - SKILL.md (frontmatter version + main heading)
  - CHANGELOG.md (top ## X.Y.Z heading)
  - README.md (Skill vX.Y.Z)

Checks engine version across:
  - assets/template/engine/app.js (ENGINE_VERSION)
  - assets/template/sw.js (VERSION)
  - assets/template/CHANGELOG.md (top ## X.Y.Z heading)
  - assets/template/README.md (# Revision app template · engine vX.Y.Z)
  - README.md (Engine vX.Y.Z)
  - SKILL.md (metadata.engine)
  - assets/template/index.html (engine ?v= cache headers)

usage:
  python3 scripts/check_versions.py [--require-skill X.Y.Z] [--require-engine X.Y.Z]
exit code 0 = all aligned, 1 = mismatch or missing version.
"""
import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _grab(path, pattern, group=1):
    text = Path(path).read_text(encoding='utf-8')
    m = re.search(pattern, text, re.M)
    return m.group(group) if m else None


def _engine_asset_checks(root):
    """Derive engine ?v= checks from <script/link> engine/... tags in index.html."""
    ix = Path(root) / 'assets' / 'template' / 'index.html'
    text = ix.read_text(encoding='utf-8') if ix.is_file() else ''
    out = {}
    for m in re.finditer(r'''(?:src|href)\s*=\s*["'](engine/[^"']+)["']''', text):
        url = m.group(1)
        path, _, query = url.partition('?')
        vm = re.search(r'(?:^|&)v=([0-9]+\.[0-9]+\.[0-9]+)(?:&|$)', query)
        out[f'index.html ({path} ?v)'] = vm.group(1) if vm else None
    for core in ('engine/app.js', 'engine/app.css'):
        out.setdefault(f'index.html ({core} ?v)', None)
    return out


def collect_versions(root):
    root = Path(root)
    skill = {
        'SKILL.md (frontmatter)': _grab(root / 'SKILL.md', r'^version:\s*([0-9]+\.[0-9]+\.[0-9]+)'),
        'SKILL.md (heading)': _grab(root / 'SKILL.md', r'^#\s+Revision App Builder\s*·\s*v([0-9]+\.[0-9]+\.[0-9]+)'),
        'SKILL.md (bottom skill v)': _grab(root / 'SKILL.md', r'This skill is v([0-9]+\.[0-9]+\.[0-9]+)'),
        'CHANGELOG.md (head)': _grab(root / 'CHANGELOG.md', r'^##\s+([0-9]+\.[0-9]+\.[0-9]+)\b'),
        'README.md (skill)': _grab(root / 'README.md', r'\*\*Skill:\*\*[^\n]*?\bv([0-9]+\.[0-9]+\.[0-9]+)'),
        'README.md (skill badge)': _grab(root / 'README.md', r'badge/skill-v([0-9]+\.[0-9]+\.[0-9]+)-'),
    }
    engine = {
        'app.js (ENGINE_VERSION)': _grab(root / 'assets/template/engine/app.js', r'''ENGINE_VERSION\s*=\s*['"]([0-9]+\.[0-9]+\.[0-9]+)['"]'''),
        'sw.js (VERSION)': _grab(root / 'assets/template/sw.js', r'''VERSION\s*=\s*['"]([0-9]+\.[0-9]+\.[0-9]+)['"]'''),
        'assets/template/CHANGELOG.md (head)': _grab(root / 'assets/template/CHANGELOG.md', r'^##\s+([0-9]+\.[0-9]+\.[0-9]+)\b'),
        'assets/template/README.md (heading)': _grab(root / 'assets/template/README.md', r'^#\s+Revision app template\s*·\s*engine v([0-9]+\.[0-9]+\.[0-9]+)'),
        'README.md (engine)': _grab(root / 'README.md', r'\*\*Engine:\*\*[^\n]*?\bv([0-9]+\.[0-9]+\.[0-9]+)'),
        'README.md (engine badge)': _grab(root / 'README.md', r'badge/engine-v([0-9]+\.[0-9]+\.[0-9]+)-'),
        'README.md (engine mention)': _grab(root / 'README.md', r'engine \(v([0-9]+\.[0-9]+\.[0-9]+)\)'),
        'SKILL.md (metadata.engine)': _grab(root / 'SKILL.md', r'^\s*engine:\s*["\']?[>=~^\s]*([0-9]+\.[0-9]+\.[0-9]+)'),
        'SKILL.md (bottom engine)': _grab(root / 'SKILL.md', r'This skill is v[0-9]+\.[0-9]+\.[0-9]+ and needs engine\s*(?:≥|>=|>)?\s*v?([0-9]+\.[0-9]+\.[0-9]+)'),
        **_engine_asset_checks(root),
    }
    return skill, engine


def check_group(label, mapping, required=None):
    errs = []
    missing = [k for k, v in mapping.items() if not v]
    if missing:
        errs.append(f'{label}: missing version in {", ".join(missing)}')
    vals = {v for v in mapping.values() if v}
    if len(vals) > 1:
        detail = '; '.join(f'{k}={v}' for k, v in mapping.items())
        errs.append(f'{label}: mismatched versions ({detail})')
    if required and (vals != {required} or missing):
        errs.append(f'{label}: expected {required}, found {dict(mapping)}')
    return errs, (next(iter(vals)) if len(vals) == 1 and not missing else None)


def main():
    ap = argparse.ArgumentParser(description='Verify skill and engine version consistency across revision-app-kit.')
    ap.add_argument('--root', default=str(REPO), help='Kit root (default: repo root)')
    ap.add_argument('--require-skill', help='Fail unless all skill versions equal this string')
    ap.add_argument('--require-engine', help='Fail unless all engine versions equal this string')
    args = ap.parse_args()

    skill, engine = collect_versions(args.root)
    errs1, skill_v = check_group('skill', skill, args.require_skill)
    errs2, engine_v = check_group('engine', engine, args.require_engine)
    errs = errs1 + errs2

    for k, v in skill.items():
        print(f'  skill  {k}: {v or "MISSING"}')
    for k, v in engine.items():
        print(f'  engine {k}: {v or "MISSING"}')

    if errs:
        for e in errs:
            print('FAIL:', e, file=sys.stderr)
        sys.exit(1)

    print(f'ok: skill v{skill_v} · engine v{engine_v}')


if __name__ == '__main__':
    main()
