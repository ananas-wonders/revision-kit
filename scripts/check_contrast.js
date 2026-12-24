#!/usr/bin/env node
/* Dark-mode accent contrast check.
 *
 * In dark mode the accent is a mix of the course colour with the warm ink
 * colour used for text:  --accent: color-mix(in srgb, <course> 45%, <ink>)
 * That mix has to stay readable as text on the dark surface, so this script
 * rebuilds it for each course colour in use and prints the WCAG contrast.
 * Any result under 4.5:1 fails (exit code 1).
 *
 * usage:
 *   node scripts/check_contrast.js [path/to/app.css] [#hex | course-file ...]
 *
 * With no colours or files it probes assets/template/course/course.js.
 */
'use strict';
const fs = require('fs');
const path = require('path');

const KIT = path.join(__dirname, '..');
const DEFAULT_CSS = path.join(KIT, 'assets', 'template', 'engine', 'app.css');
const DEFAULT_COURSE = path.join(KIT, 'assets', 'template', 'course', 'course.js');

/* ---------- tiny colour helpers (CSS color-mix defaults to gamma sRGB) ---------- */
function hex(v) {
  let s = String(v || '').trim().replace(/^#/, '');
  if (s.length === 3) s = s.split('').map(c => c + c).join('');
  if (!/^[0-9a-f]{6}$/i.test(s)) throw new Error('not a hex colour: ' + v);
  return [0, 2, 4].map(i => parseInt(s.substr(i, 2), 16));
}
const toHex = c => '#' + c.map(x => Math.round(Math.max(0, Math.min(255, x))).toString(16).padStart(2, '0')).join('').toUpperCase();
const mix = (a, b, pct) => a.map((v, i) => v * pct / 100 + b[i] * (100 - pct) / 100);   /* pct of a */
const lin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
const lum = c => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };

/* ---------- read acourse accent from a JS/HTML file ---------- */
function accentOf(file) {
  try {
    const s = fs.readFileSync(file, 'utf8');
    const m = /"accent"\s*:\s*"(#[0-9a-fA-F]{6})"/.exec(s)
      || /\baccent\s*:\s*["'](#[0-9a-fA-F]{6})["']/.exec(s)
      || /--accent\s*:\s*(#[0-9a-fA-F]{6})/.exec(s);
    return m ? m[1] : null;
  } catch (e) { return null; }
}

const HEX_RE = /^#?[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?$/;

function parseArgs(argv) {
  let cssPath = DEFAULT_CSS;
  const specs = [];
  for (const raw of argv) {
    const arg = raw.trim();
    if (HEX_RE.test(arg)) {
      const acc = arg.startsWith('#') ? arg : '#' + arg;
      specs.push([acc.toUpperCase(), acc, 'hex']);
    } else if (/\.css$/i.test(arg)) {
      cssPath = path.resolve(arg);
    } else {
      const file = path.resolve(arg);
      const acc = accentOf(file);
      if (!acc) {
        console.error('Could not read an accent colour from ' + file);
        process.exit(2);
      }
      specs.push([path.basename(file), acc, 'file']);
    }
  }
  return { cssPath, specs };
}

const { cssPath, specs } = parseArgs(process.argv.slice(2));

/* ---------- read the dark tokens out of the stylesheet ---------- */
const css = fs.readFileSync(cssPath, 'utf8');
const dark = /html\[data-theme="dark"\]\s*\{([\s\S]*?)\}/.exec(css);
if (!dark) {
  console.error('Could not find the dark theme block in ' + cssPath);
  process.exit(2);
}
const block = dark[1];
const token = name => {
  const m = new RegExp('--' + name + '\\s*:\\s*(#[0-9a-fA-F]{3,8})').exec(block);
  if (!m) {
    console.error('Could not read --' + name + ' from the dark theme block');
    process.exit(2);
  }
  return m[1];
};
const accentMix = /--accent\s*:\s*color-mix\(\s*in\s+srgb\s*,\s*var\(\s*--course-acc\s*,\s*(#[0-9a-fA-F]{6})\s*\)\s*([\d.]+)%\s*,\s*var\(\s*--ink\s*\)\s*\)/.exec(block);
if (!accentMix) {
  console.error('Could not find the dark accent mix (--accent: color-mix(in srgb, var(--course-acc, …) N%, var(--ink)))');
  process.exit(2);
}
const ink = hex(token('ink')), surface = hex(token('surface')), page = hex(token('bg'));
const fallback = accentMix[1], mixPct = parseFloat(accentMix[2]);

/* ---------- the course colours in use ---------- */
const courses = specs.length
  ? specs
  : [['template default', accentOf(DEFAULT_COURSE) || fallback, 'kit']];

/* ---------- report ---------- */
const MIN = 4.5;
console.log('Dark accent contrast check');
console.log('css     ' + path.relative(KIT, cssPath).replace(/\\/g, '/'));
console.log('tokens  ink ' + toHex(ink) + ' · surface ' + toHex(surface) + ' · page ' + toHex(page));
console.log('mix     ' + mixPct + '% course colour + ' + (100 - mixPct) + '% ink');
console.log('');
console.log('course             accent     dark accent   on surface   on page');
console.log('-'.repeat(62));
let worst = Infinity;
for (const [name, acc, where] of courses) {
  const a = mix(hex(acc), ink, mixPct);
  const onSurface = ratio(a, surface), onPage = ratio(a, page);
  worst = Math.min(worst, onSurface);
  console.log(
    name.padEnd(18),
    acc.toUpperCase().padEnd(10),
    toHex(a).padEnd(13),
    onSurface.toFixed(2).padStart(8) + (onSurface < MIN ? ' ✗' : '  ').padEnd(2),
    onPage.toFixed(2).padStart(8),
    where === 'hex' ? '   (colour argument)' : where === 'file' ? '   (course file)' : ''
  );
}
console.log('');
/* text on an accent-filled button is --accent-ink, which is the page colour in dark mode */
const button = ratio(page, mix(hex(courses[0][1]), ink, mixPct));
console.log('accent button ink (' + courses[0][0] + '): ' + button.toFixed(2) + ':1');
if (worst >= MIN) {
  console.log('All ' + courses.length + ' course colours reach ' + MIN + ':1 on the dark surface (worst ' + worst.toFixed(2) + ':1).');
  process.exit(0);
}
console.error('FAIL: ' + worst.toFixed(2) + ':1 is under ' + MIN + ':1 — warm the dark accent mix or lighten it further.');
process.exit(1);
