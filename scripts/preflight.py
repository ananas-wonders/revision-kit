#!/usr/bin/env python3
"""Check the tools this kit uses, before any work starts.

usage: preflight.py [--require-browser] [--require-extract] [--json]

Lists every Python package and command-line tool, what each one is for, and the exact commands
that install what is missing. Exits 0 even when something is missing, unless you ask for more:
  --require-browser  exit 1 without node, Playwright and its Chromium (the app checks need them)
  --require-extract  exit 1 when a format can't be read: Word, PowerPoint, PDF text and pages, .doc
                     (Tesseract is only for scans, and PyMuPDF can stand in for Poppler)
"""
import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parent.parent / 'requirements.txt'

# import names, pip name, group, what it is for
PACKAGES = [
    (('PIL',), 'pillow', 'extract', 'cropping figures, icons and the share image'),
    (('playwright',), 'playwright', 'browser', 'phone, search and app checks'),
    (('lxml',), 'lxml', 'extract', 'Word and PowerPoint files (used by python-docx and python-pptx)'),
    (('docx',), 'python-docx', 'extract', 'Word notes and test banks'),
    (('pptx',), 'python-pptx', 'extract', 'PowerPoint slides and speaker notes'),
    (('openpyxl',), 'openpyxl', 'extract', 'Excel (.xlsx) spreadsheets and solver workbooks'),
    (('pymupdf', 'fitz'), 'pymupdf', 'extract', 'PDF text, columns and page images'),
    (('yaml',), 'pyyaml', 'build', 'course.yaml (the build has a simple reader without it)'),
]
# command names, label, group, what it is for, {package manager: package}
TOOLS = [
    (('node', 'nodejs'), 'node', 'browser', 'reading hand-written course.js, engine tests',
     {'apt': 'nodejs', 'dnf': 'nodejs', 'pacman': 'nodejs', 'brew': 'node', 'winget': 'OpenJS.NodeJS.LTS'}),
    (('pdftotext',), 'pdftotext', 'extract', 'PDF text and question positions',
     {'apt': 'poppler-utils', 'dnf': 'poppler-utils', 'pacman': 'poppler', 'brew': 'poppler', 'winget': 'oschwartz10612.Poppler'}),
    (('pdftoppm',), 'pdftoppm', 'extract', 'PDF pages as images',
     {'apt': 'poppler-utils', 'dnf': 'poppler-utils', 'pacman': 'poppler', 'brew': 'poppler', 'winget': 'oschwartz10612.Poppler'}),
    (('soffice', 'libreoffice'), 'soffice', 'extract', '.doc and .ppt files, Word banks to PDF',
     {'apt': 'libreoffice', 'dnf': 'libreoffice', 'pacman': 'libreoffice-fresh', 'brew': '--cask libreoffice', 'winget': 'TheDocumentFoundation.LibreOffice'}),
    (('tesseract',), 'tesseract', 'scans', 'reading scans and photos (not needed if your agent can view images)',
     {'apt': 'tesseract-ocr', 'dnf': 'tesseract', 'pacman': 'tesseract', 'brew': 'tesseract', 'winget': 'UB-Mannheim.TesseractOCR'}),
]
INSTALL = {'apt': 'sudo apt install -y', 'dnf': 'sudo dnf install -y', 'pacman': 'sudo pacman -S --needed',
           'brew': 'brew install', 'winget': 'winget install -e --id'}


def has_package(names):
    for n in names:
        try:
            if importlib.util.find_spec(n) is not None:
                return True
        except (ImportError, ValueError):
            pass
    return False


def has_chromium():
    """True when Playwright's own Chromium is installed."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return Path(p.chromium.executable_path).exists()
    except Exception:       # any failure here means the browser can't be started
        return False


def package_manager():
    if sys.platform == 'darwin':
        return 'brew'
    if sys.platform.startswith('win'):
        return 'winget'
    return next((m for m, cmd in (('apt', 'apt-get'), ('dnf', 'dnf'), ('pacman', 'pacman')) if shutil.which(cmd)), 'apt')


def survey():
    """[{name, kind, ok, group, use}] for everything the kit can use."""
    rows = [{'name': pip, 'kind': 'python', 'ok': has_package(mods), 'group': g, 'use': use} for mods, pip, g, use in PACKAGES]
    if next(r['ok'] for r in rows if r['name'] == 'playwright'):
        rows.append({'name': 'chromium', 'kind': 'browser', 'ok': has_chromium(), 'group': 'browser', 'use': "Playwright's browser"})
    rows += [{'name': label, 'kind': 'tool', 'ok': any(shutil.which(c) for c in cmds), 'group': g, 'use': use}
             for cmds, label, g, use, _ in TOOLS]
    return rows


def install_commands(rows, manager=None):
    manager = manager or package_manager()
    missing = {r['name'] for r in rows if not r['ok']}
    out = []
    pips = [pip for _, pip, _, _ in PACKAGES if pip in missing]
    if pips:
        out.append(f'"{sys.executable}" -m pip install ' + ' '.join(pips))
    if missing & {'playwright', 'chromium'}:
        out.append(f'"{sys.executable}" -m playwright install chromium')
    names = list(dict.fromkeys(pk[manager] for _, label, _, _, pk in TOOLS if label in missing))
    if manager in ('brew', 'winget'):
        out += [f'{INSTALL[manager]} {n}' for n in names]
    elif names:
        out.append(f'{INSTALL[manager]} ' + ' '.join(names))
    return out


def lacking(rows, group):
    ok = {r['name']: r['ok'] for r in rows}
    gone = [r['name'] for r in rows if r['group'] == group and not r['ok']]
    if group == 'extract' and ok.get('pymupdf'):
        gone = [n for n in gone if n not in ('pdftotext', 'pdftoppm')]
    if group == 'extract' and ok.get('pdftotext') and ok.get('pdftoppm'):
        gone = [n for n in gone if n != 'pymupdf']
    return gone


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--require-browser', action='store_true')
    ap.add_argument('--require-extract', action='store_true')
    ap.add_argument('--json', action='store_true', help='print the results as JSON')
    args = ap.parse_args(argv)

    rows = survey()
    commands = install_commands(rows)
    need = (lacking(rows, 'browser') if args.require_browser else []) + (lacking(rows, 'extract') if args.require_extract else [])
    if args.json:
        print(json.dumps({'items': rows, 'install': commands, 'required_missing': need}, indent=1))
        return 1 if need else 0

    print(f'Python {sys.version.split()[0]} · {sys.executable}')
    if sys.version_info < (3, 9):
        print('  ! this kit needs Python 3.9 or newer')
    width = max(len(r['name']) for r in rows)
    for r in rows:
        print(f'  {"ok     " if r["ok"] else "MISSING"}  {r["name"]:<{width}}  {r["use"]}')
    if commands:
        print('\nTo install what is missing:')
        for c in commands:
            print('  ' + c)
        if any(r['kind'] == 'python' and not r['ok'] for r in rows):
            print(f'  (or every package at once: "{sys.executable}" -m pip install -r {REQUIREMENTS.name})')
    else:
        print('\nEverything is ready.')
    if need:
        print('\nRequired and missing: ' + ', '.join(need))
    return 1 if need else 0


if __name__ == '__main__':
    sys.exit(main())
