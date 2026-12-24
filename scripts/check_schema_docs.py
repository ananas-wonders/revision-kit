#!/usr/bin/env python3
"""Check that every C.<field> and q.<field> read in the engine is documented.

Compares the fields read in assets/template/engine/app.js and
assets/template/engine/labs.js against:
  1. references/course-schema.md (the single full schema reference)
  2. assets/template/SCHEMA.md (the short pointer + generated field index)

Supports both C.field and C().field access, nested dotted keys such as
credits.lecturer and theme.accentInk, and q.noPairWith.

Also supports --write-index to regenerate the field index in SCHEMA.md.

usage:
  python3 scripts/check_schema_docs.py
  python3 scripts/check_schema_docs.py --app-js PATH --labs-js PATH --schema PATH --index PATH
  python3 scripts/check_schema_docs.py --write-index
exit code 0 = every field documented, 1 = undocumented field(s) found.
"""
import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_APP_JS = REPO / 'assets' / 'template' / 'engine' / 'app.js'
DEFAULT_LABS_JS = REPO / 'assets' / 'template' / 'engine' / 'labs.js'
DEFAULT_SCHEMA = REPO / 'references' / 'course-schema.md'
DEFAULT_INDEX = REPO / 'assets' / 'template' / 'SCHEMA.md'

# Non-schema locals in app.js: q.i is runtime array index, q.x/q.y is pointer {x,y} in Viewer.
RUNTIME_Q_LOCALS = {'i', 'x', 'y'}
# Legacy question-object aliases read as fallbacks in labs.js, not schema fields.
LEGACY_Q_ALIASES = {'q', 'text'}
# Schema fields required by the kit even before every engine file reads them.
EXTRA_C_FIELDS = {'attribution', 'credits'}
EXTRA_Q_FIELDS = {'noPairWith'}
EXTRA_C_NESTED = {'credits.lecturer', 'credits.contributors', 'credits.note'}
# Runtime JS array/string members seen after C.<collection>. / q.<collection>. chains.
JS_RUNTIME_PROPS = {
    'length', 'map', 'forEach', 'some', 'every', 'indexOf', 'lastIndexOf', 'slice',
    'filter', 'find', 'findIndex', 'push', 'pop', 'shift', 'unshift', 'join', 'split',
    'trim', 'replace', 'replaceAll', 'toLowerCase', 'toUpperCase', 'includes', 'concat',
    'reduce', 'sort', 'reverse', 'charAt', 'substring', 'substr', 'startsWith', 'endsWith',
    'match', 'test', 'keys', 'values', 'entries',
}

# Section model fields (references/course-schema.md): written by build_course.py and read as
# sections[].* / q.beat, so the C.* / q.* scan above cannot see them.
SECTION_FIELDS = ('beats', 'lede', 'checks', 'minutes', 'kind', 'merged', 'secAlias', 'beat')

INDEX_START = '<!-- BEGIN GENERATED FIELD INDEX -->'
INDEX_END = '<!-- END GENERATED FIELD INDEX -->'

_C_CHAIN_RE = re.compile(r'(?<![.\w$])C(?:\(\))?((?:\s*\??\.\s*[a-zA-Z_]\w*)+)')
_Q_CHAIN_RE = re.compile(r'(?<![.\w$])q((?:\s*\??\.\s*[a-zA-Z_]\w*)+)')
_DOT_SPLIT_RE = re.compile(r'\??\.')


def _strip_js(src):
    """Strip comments and single-line quoted strings so CSS selectors are skipped."""
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        nxt = src[i:i + 2]
        if nxt == '/*':
            j = src.find('*/', i + 2)
            i = n if j < 0 else j + 2
            out.append(' ')
        elif nxt == '//' and (i == 0 or src[i - 1] in ' \t\n;{}()[]'):
            j = src.find('\n', i + 2)
            i = n if j < 0 else j
            out.append(' ')
        elif c in ('"', "'"):
            q = c
            j = i + 1
            while j < n and src[j] != '\n':
                if src[j] == '\\':
                    j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                j += 1
            out.append(' ')
            i = j
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def _collect_chain(text, regex, exclude_first=()):
    top, nested = set(), set()
    for m in regex.finditer(text):
        segs = [s.strip() for s in _DOT_SPLIT_RE.split(m.group(1)) if s.strip()]
        if not segs or segs[0] in exclude_first:
            continue
        top.add(segs[0])
        if len(segs) >= 2 and segs[1] not in JS_RUNTIME_PROPS:
            nested.add(segs[0] + '.' + segs[1])
    return top, nested


def extract_fields(app_js_path=None, labs_js_path=None):
    """Return (c_fields, q_fields, c_nested, q_nested) read by the engine files."""
    c_fields, q_fields, c_nested, q_nested = set(), set(), set(), set()
    paths = [app_js_path, labs_js_path]
    for p in paths:
        if not p:
            continue
        path = Path(p)
        if not path.is_file():
            if p in (app_js_path,):
                raise FileNotFoundError(f'engine file not found: {path}')
            continue
        stripped = _strip_js(path.read_text(encoding='utf-8'))
        cf, cn = _collect_chain(stripped, _C_CHAIN_RE)
        qf, qn = _collect_chain(stripped, _Q_CHAIN_RE, RUNTIME_Q_LOCALS | LEGACY_Q_ALIASES)
        c_fields.update(cf)
        c_nested.update(cn)
        q_fields.update(qf)
        q_nested.update(qn)
    c_fields.update(EXTRA_C_FIELDS)
    q_fields.update(EXTRA_Q_FIELDS)
    c_nested.update(EXTRA_C_NESTED)
    return sorted(c_fields), sorted(q_fields), sorted(c_nested), sorted(q_nested)


def extract_app_fields(app_js_path):
    """Back-compat helper returning (c_fields, q_fields) read by app.js."""
    c_fields, q_fields, _, _ = extract_fields(app_js_path, None)
    return c_fields, q_fields


def documented_fields(md_text):
    """Return (top_level_fields, dotted_fields) documented via backticks or headings."""
    found = set()
    dotted = set()
    for m in re.finditer(r'`([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*)`', md_text):
        token = m.group(1)
        found.add(token.split('.')[0])
        if '.' in token:
            dotted.add(token)
        else:
            found.add(token)
    for m in re.finditer(r'^#{2,3}\s+([a-zA-Z_]\w*)\b', md_text, re.M):
        found.add(m.group(1))
    return found, dotted


def _nested_documented(key, top_docs, dotted_docs, md_text):
    if key in dotted_docs:
        return True
    child = key.split('.', 1)[1]
    if child in top_docs or '.' in child and child.split('.', 1)[1] in top_docs:
        return True
    return bool(re.search(r'(?<![\w.])' + re.escape(key) + r'(?![\w.])', md_text))


def render_schema_stub(c_fields, q_fields, c_nested=(), q_nested=()):
    """Render the short pointer + generated field index for assets/template/SCHEMA.md."""
    c_list = ', '.join(f'`{f}`' for f in c_fields)
    q_list = ', '.join(f'`{f}`' for f in q_fields)
    nested_lines = ''
    if c_nested:
        nested_lines += '- **Nested course fields:** ' + ', '.join(f'`{f}`' for f in c_nested) + '\n'
    if q_nested:
        nested_lines += '- **Nested question fields:** ' + ', '.join(f'`{f}`' for f in q_nested) + '\n'
    return (
        '# Course data schema (`course/course.js`)\n\n'
        'The single full schema reference lives in [`../../references/course-schema.md`](../../references/course-schema.md) '
        '(everything about `credits`, `chapters`, `sections`, `notes`, `cards`, `exhibits`, `questions`, `papers`, `formulas`, '
        '`frameworks`, `essay`, `searchAliases`, `updated`/`build` stamping, and progress migration).\n\n'
        'Keep changes in `references/course-schema.md` only, then refresh the generated field index below with:\n\n'
        '```bash\n'
        'python3 scripts/check_schema_docs.py --write-index\n'
        '```\n\n'
        f'{INDEX_START}\n'
        '## Generated field index\n\n'
        '_Generated from `engine/app.js` and `engine/labs.js` by `scripts/check_schema_docs.py --write-index`._\n\n'
        f'- **Course (`C.*`, {len(c_fields)} fields):** {c_list}\n'
        f'{nested_lines}'
        f'- **Questions (`q.*`, {len(q_fields)} fields):** {q_list}\n'
        f'- **Section model (`sections[].*`, `q.beat`):** ' + ', '.join(f'`{f}`' for f in SECTION_FIELDS) + '\n'
        f'{INDEX_END}\n'
    )


def main():
    ap = argparse.ArgumentParser(description='Check engine schema fields against course-schema.md and template SCHEMA.md.')
    ap.add_argument('--app-js', default=str(DEFAULT_APP_JS), help='Path to engine/app.js')
    ap.add_argument('--labs-js', default=str(DEFAULT_LABS_JS), help='Path to engine/labs.js')
    ap.add_argument('--schema', default=str(DEFAULT_SCHEMA), help='Path to references/course-schema.md')
    ap.add_argument('--index', default=str(DEFAULT_INDEX), help='Path to assets/template/SCHEMA.md')
    ap.add_argument('--write-index', action='store_true', help='Regenerate assets/template/SCHEMA.md field index')
    args = ap.parse_args()

    c_fields, q_fields, c_nested, q_nested = extract_fields(args.app_js, args.labs_js)
    if args.write_index:
        Path(args.index).write_text(
            render_schema_stub(c_fields, q_fields, c_nested, q_nested), encoding='utf-8')
        print(f'wrote {args.index} ({len(c_fields)} C.*, {len(q_fields)} q.*, '
              f'{len(set(c_nested) | set(q_nested))} nested fields)')

    schema_text = Path(args.schema).read_text(encoding='utf-8')
    index_text = Path(args.index).read_text(encoding='utf-8')
    schema_top, schema_dotted = documented_fields(schema_text)
    index_top, index_dotted = documented_fields(index_text)

    errors = []
    for label, fields in (('C', c_fields), ('q', q_fields)):
        miss_schema = [f for f in fields if f not in schema_top]
        miss_index = [f for f in fields if f not in index_top]
        if miss_schema:
            errors.append(f'{Path(args.schema).name}: missing {label}.* fields: {", ".join(miss_schema)}')
        if miss_index:
            errors.append(f'{Path(args.index).name}: missing {label}.* fields: {", ".join(miss_index)}')

    for label, fields in (('C', c_nested), ('q', q_nested)):
        miss_schema = [f for f in fields if not _nested_documented(f, schema_top, schema_dotted, schema_text)]
        miss_index = [f for f in fields if not _nested_documented(f, index_top, index_dotted, index_text)]
        if miss_schema:
            errors.append(f'{Path(args.schema).name}: missing nested {label}.* fields: {", ".join(miss_schema)}')
        if miss_index:
            errors.append(f'{Path(args.index).name}: missing nested {label}.* fields: {", ".join(miss_index)}')

    miss_section = [f for f in SECTION_FIELDS if f not in schema_top or f not in index_top]
    if miss_section:
        errors.append(f'section model: missing fields: {", ".join(miss_section)}')

    if errors:
        for e in errors:
            print('FAIL:', e, file=sys.stderr)
        sys.exit(1)

    print(f'ok: {len(c_fields)} C.*, {len(q_fields)} q.* and '
          f'{len(set(c_nested) | set(q_nested))} nested fields documented in '
          f'{Path(args.schema).name} and {Path(args.index).name}')


if __name__ == '__main__':
    main()
