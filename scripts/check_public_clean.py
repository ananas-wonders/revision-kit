#!/usr/bin/env python3
"""Scan a directory tree for public-release hygiene problems.

Checks for forbidden private directories/files and for local machine paths or
secret tokens in text files. Project-specific private terms (personal names,
domains, real course codes) live in a separate JSON rules file, never here.

usage:
  python3 scripts/check_public_clean.py [ROOT] [--rules PATH] [--allow-private-dirs]

  ROOT                  Directory to check (default: kit root)
  --rules PATH          JSON file with extra {"rules": [...], "allowed": [...]}
                        (auto-loads <ROOT>/.public-clean-rules.json when
                        --allow-private-dirs is set)
  --allow-private-dirs  Skip private working directories (plans/, labs/, _audits/,
                        materials/, .cortexkit/, .claude/, .venv/) so the private
                        repo can be checked for public-bound files only.

exit code 0 = clean; 1 = findings (printed as file:line: rule).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

FORBIDDEN_DIRS = ['plans', 'labs', '_audits', 'materials', '.cortexkit', '.claude', '.venv']
PRIVATE_DIRS = set(FORBIDDEN_DIRS)
PRIVATE_FILES = {'AGENTS.md', 'CLAUDE.md', '.public-clean-rules.json'}

BINARY_EXTENSIONS = {
    '.png', '.jpg', '.jpeg', '.gif', '.ico', '.webp', '.woff', '.woff2', '.ttf', '.otf',
    '.pdf', '.zip', '.pyc', '.mp4', '.webm', '.mp3',
}
EXCLUDED_DIRS = {'.git'}

# Generic public rules only. Never put personal names/domains/course codes here;
# put them in .public-clean-rules.json (excluded from the public export).
BUILTIN_RULES = [
    ('local path /home/<user>', re.compile(r'/home/[A-Za-z0-9._-]+')),
    ('local path /Users/<user>', re.compile(r'/Users/[A-Za-z0-9._-]+')),
    ('local path C:\\Users\\', re.compile(r'[A-Za-z]:\\Users\\')),
    ('local path C:\\MBA\\', re.compile(r'[A-Za-z]:\\MBA\\', re.I)),
    ('local venv path', re.compile(r'[.]venvs/[a-z-]+')),
    ('GitHub token ghp_', re.compile(r'\bghp_[A-Za-z0-9]{20,}')),
    ('GitHub token gho_', re.compile(r'\bgho_[A-Za-z0-9]{20,}')),
    ('API secret key sk-', re.compile(r'\bsk-[A-Za-z0-9]{20,}')),
    ('private key block', re.compile(r'BEGIN (?:RSA |OPENSSH |EC )PRIVATE KEY')),
]


def _compile_rule(item):
    if isinstance(item, dict):
        pattern = item.get('pattern')
        if not pattern:
            raise ValueError(f'Rules entry missing pattern: {item!r}')
        label = item.get('label') or item.get('name') or pattern
        flags_text = str(item.get('flags', '')).lower()
    elif isinstance(item, (list, tuple)) and len(item) >= 2:
        label, pattern = item[0], item[1]
        flags_text = str(item[2]).lower() if len(item) > 2 else ''
    else:
        raise ValueError(f'Unsupported rules entry: {item!r}')
    flags = re.I if 'i' in flags_text else 0
    return str(label), re.compile(str(pattern), flags)


def load_rules(path: Path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    rules = list(BUILTIN_RULES)
    for item in data.get('rules', []):
        rules.append(_compile_rule(item))
    allowed = []
    for item in data.get('allowed', []):
        if isinstance(item, dict):
            item = item.get('pattern')
        if item:
            allowed.append(re.compile(str(item)))
    return rules, allowed


def _is_binary(path: Path) -> bool:
    return path.suffix.lower() in BINARY_EXTENSIONS


def _check_text(rel: str, text: str, findings: list, rules=None, allowed=None) -> None:
    rules = rules or BUILTIN_RULES
    allowed = allowed or []
    for lineno, line in enumerate(text.splitlines(), 1):
        allowed_spans = [(m.start(), m.end()) for pat in allowed for m in pat.finditer(line)]
        for label, rx in rules:
            for m in rx.finditer(line):
                if any(a <= m.start() < b or a < m.end() <= b for a, b in allowed_spans):
                    continue
                findings.append(f'{rel}:{lineno}: {label}')
                break


def scan(root: Path, allow_private_dirs: bool = False, rules=None, allowed=None):
    findings = []
    scanned = 0
    rules = rules or BUILTIN_RULES
    allowed = allowed or []

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        keep_dirs = []
        for d in dirnames:
            if d in EXCLUDED_DIRS:
                continue
            rel = (rel_dir / d).as_posix() if rel_dir != Path('.') else d
            if d in PRIVATE_DIRS:
                if not allow_private_dirs:
                    findings.append(f'{rel}/: forbidden directory')
                continue
            if d == '__pycache__':
                if not allow_private_dirs:
                    findings.append(f'{rel}/: forbidden __pycache__ directory')
                continue
            keep_dirs.append(d)
        dirnames[:] = sorted(keep_dirs)

        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if not fpath.is_file() or fpath.is_symlink():
                continue
            rel = fpath.relative_to(root).as_posix()
            if rel in PRIVATE_FILES:
                if not allow_private_dirs:
                    findings.append(f'{rel}: forbidden private file')
                continue
            if fname.endswith('.pyc'):
                if not allow_private_dirs:
                    findings.append(f'{rel}: forbidden .pyc file')
                continue
            if _is_binary(fpath):
                continue
            scanned += 1
            try:
                text = fpath.read_text(encoding='utf-8', errors='replace')
            except OSError:
                continue
            _check_text(rel, text, findings, rules, allowed)

    return findings, scanned


def main():
    ap = argparse.ArgumentParser(description='Scan a tree for public-release hygiene problems.')
    ap.add_argument('root', nargs='?', default=str(REPO), help='Directory to scan (default: kit root)')
    ap.add_argument('--rules', help='JSON rules file (rules + allowed patterns)')
    ap.add_argument('--allow-private-dirs', action='store_true',
                    help='Skip private working directories instead of flagging them')
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        sys.exit(f'Error: not a directory: {root}')

    rules_path = None
    if args.rules:
        rules_path = Path(args.rules).resolve()
        if not rules_path.is_file():
            sys.exit(f'Error: rules file not found: {rules_path}')
    elif args.allow_private_dirs:
        candidate = root / '.public-clean-rules.json'
        if candidate.is_file():
            rules_path = candidate

    rules, allowed = (load_rules(rules_path) if rules_path else (list(BUILTIN_RULES), []))

    findings, scanned = scan(root, args.allow_private_dirs, rules, allowed)
    if findings:
        for f in findings:
            print(f)
        print(f'FAIL: public hygiene check found {len(findings)} issue(s) in {scanned} scanned files', file=sys.stderr)
        sys.exit(1)

    print(f'ok: public hygiene check passed ({scanned} files scanned)')


if __name__ == '__main__':
    main()
