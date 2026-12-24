/* Node unit test for engine 4.1.2 answers and mock sampling: parseNum() (dashes, currency,
   thousands spaces, accounting brackets), groupShuffle() (parts of a shared exhibit stay in
   source order) and revealsQ() (a random mock must not contain a question that gives away
   another question's numbers).

   usage: node tests/parse.test.js <app-folder>/engine/app.js

   The engine is a browser IIFE, so this harness lifts the real functions out of the file and
   runs them in a bare scope. Any edit that removes or renames them fails loudly here. */
'use strict';
const fs = require('fs');

function fail(msg) {
  throw new Error(msg);
}

/* ---------- extract a top-level function declaration by name ---------- */
function functionRange(src, name) {
  const re = new RegExp('function\\s+' + name + '\\s*\\(');
  const m = re.exec(src);
  if (!m) fail('engine/app.js no longer defines function ' + name + '()');

  let i = m.index + m[0].length - 1; // at '('
  let paren = 0;
  for (; i < src.length; i++) {
    const ch = src[i];
    if (ch === '(') paren++;
    else if (ch === ')') {
      paren--;
      if (!paren) { i++; break; }
    }
  }
  while (i < src.length && src[i] !== '{') i++;
  if (i >= src.length) fail('could not find the body of ' + name + '()');

  const start = m.index;
  let depth = 0;
  for (let p = i; p < src.length; p++) {
    const ch = src[p];
    if (ch === '{') depth++;
    else if (ch === '}') {
      depth--;
      if (!depth) return [start, p + 1];
    } else if (ch === '"' || ch === "'" || ch === '`') {
      const quote = ch;
      p++;
      while (p < src.length) {
        if (src[p] === '\\') p++;
        else if (src[p] === quote) break;
        p++;
      }
    } else if (ch === '/' && src[p + 1] === '/') {
      p = src.indexOf('\n', p);
      if (p < 0) break;
    } else if (ch === '/' && src[p + 1] === '*') {
      p = src.indexOf('*/', p + 2);
      if (p < 0) break;
      p++;
    }
  }
  fail('unbalanced braces while reading ' + name + '()');
}

function functionSource(src, name) {
  const [a, b] = functionRange(src, name);
  return src.slice(a, b);
}

/* a top-level block that starts at `from` and ends with the body of function `to` */
function blockSource(src, from, to) {
  const a = src.indexOf(from);
  if (a < 0) fail('engine/app.js no longer contains ' + JSON.stringify(from));
  const rest = src.slice(a);
  return rest.slice(0, functionRange(rest, to)[1]);
}

/* ---------- build the harness ---------- */
const file = process.argv[2];
if (!file) {
  console.error('usage: node tests/parse.test.js <app-folder>/engine/app.js');
  process.exit(2);
}
const src = fs.readFileSync(file, 'utf8');

const parseChunk = blockSource(src, 'const DASHES=', 'parseNum');
const numOKChunk = functionSource(src, 'numOK');
const shuffleChunk = functionSource(src, 'shuffle');
const groupChunk = blockSource(src, 'let QPOS=null;', 'groupShuffle');
const leakChunk = blockSource(src, 'const numKeys=', 'revealsQ');

const Q = [
  { id: 'a1', ex: ['E1'] }, { id: 'a2', ex: ['E1'] }, { id: 'a3', ex: ['E1'] },
  { id: 'b1' }, { id: 'b2' },
];
const strip = s => String(s == null ? '' : s).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

const h = new Function(
  'Q', 'strip',
  parseChunk + '\n' + numOKChunk + '\n' + shuffleChunk + '\n' + groupChunk + '\n' + leakChunk +
  '\nreturn {parseNum:parseNum, numOK:numOK, groupShuffle:groupShuffle, revealsQ:revealsQ};'
)(Q, strip);

const num = h.parseNum;

function expect(name, cond, detail) {
  if (!cond) fail(name + (detail ? ' — ' + detail : ''));
}
function eq(name, got, want) {
  const ok = Number.isNaN(want) ? Number.isNaN(got) : got === want;
  expect(name, ok, 'got ' + got + ', want ' + want);
}
const close = (name, got, want) => expect(name, Math.abs(got - want) < 1e-9, 'got ' + got + ', want ' + want);

/* 1. every unicode dash a student might type reads as a minus */
eq('U+2212 minus', num('\u221220'), -20);
eq('en dash', num('\u201320'), -20);
eq('em dash', num('\u201420'), -20);
eq('non-breaking hyphen', num('\u201120'), -20);
eq('small hyphen-minus', num('\uFE6320'), -20);
eq('fullwidth hyphen-minus', num('\uFF0D20'), -20);
eq('dash inside an expression', num('50\u221220*2'), 10);

/* 2. currency before and after, alone or wrapped in accounting brackets */
eq('code before the number', num('EGP 450'), 450);
eq('code after the number', num('450 EGP'), 450);
eq('code before a negative', num('EGP -20'), -20);
eq('lowercase code', num('egp 450'), 450);
eq('another code', num('SAR 1,500'), 1500);
eq('accounting brackets', num('(1,500)'), -1500);
eq('brackets with a currency code', num('(EGP 1,500)'), -1500);
eq('plain brackets', num('(20)'), -20);
eq('dollar sign', num('$1,299.50'), 1299.5);
eq('percent', num('45%'), 45);
eq('unit after the number', num('2.5 km'), 2.5);

/* 3. space thousands read as one number; two short numbers do not merge */
eq('thousand space', num('1 500'), 1500);
eq('two thousand spaces', num('1 500 000'), 1500000);
eq('nbsp thousand space', num('1\u00a0500'), 1500);
eq('space thousands in a sum', num('1 500 + 250'), 1750);
eq('two numbers that are not a group', num('12 34'), NaN);

/* 4. expressions still work, and unparseable text is still NaN */
close('division', num('10/3'), 10 / 3);
eq('expression in brackets is not a negative', num('(25-15)'), 10);
eq('expression with brackets', num('12000/(25-15)'), 1200);
eq('unparseable text', num('abc'), NaN);
eq('empty', num(''), NaN);
eq('missing', num(null), NaN);
eq('two numbers side by side', num('12 34 56'), NaN);

/* 5. numOK on the same raw text keeps answering like the stored answer */
expect('numOK accepts a currency answer', h.numOK({ a: 450 }, 'EGP 450') === true);
expect('numOK accepts a thousands-space answer', h.numOK({ a: 1500 }, '1 500') === true);
expect('numOK rejects a wrong answer', h.numOK({ a: 450 }, 'EGP 455') === false);
expect('numOK rejects unparseable text', h.numOK({ a: 450 }, 'abc') === false);

/* 6. groupShuffle: groups may move, the parts inside a group stay in source order */
for (let k = 0; k < 40; k++) {
  const out = h.groupShuffle([Q[2], Q[0], Q[4], Q[1], Q[3]], Math.random).map(q => q.id);
  expect('every question is kept once', out.length === 5 && new Set(out).size === 5, JSON.stringify(out));
  const at = id => out.indexOf(id);
  expect('exhibit parts stay together', Math.abs(at('a2') - at('a1')) === 1 && Math.abs(at('a3') - at('a2')) === 1, JSON.stringify(out));
  expect('exhibit parts keep source order', at('a1') < at('a2') && at('a2') < at('a3'), JSON.stringify(out));
}

/* 7. revealsQ: two of a calculation's answers written into a stem is a leak */
const calc = { id: 'n1', ch: 'ch1', type: 'num', parts: [{ a: 500 }, { a: 250 }] };
const shortTwo = { id: 's1', ch: 'ch1', type: 'short', stem: 'A firm sells 500 units for 250 each. Explain the effect.' };
const shortOne = { id: 's2', ch: 'ch1', type: 'short', stem: 'A firm sells 500 units. Explain the effect.' };
const otherCh = { id: 's3', ch: 'ch2', type: 'short', stem: '500 units at 250 each. Explain.' };
const small = { id: 'n2', ch: 'ch1', type: 'num', parts: [{ a: 5 }, { a: 2 }] };
const shortSmall = { id: 's4', ch: 'ch1', type: 'short', stem: 'Use 5 and 2 in the formula.' };
expect('two numbers in the stem is a leak', h.revealsQ(calc, shortTwo) === true);
expect('one number in the stem is fine', h.revealsQ(calc, shortOne) === false);
expect('another chapter is fine', h.revealsQ(calc, otherCh) === false);
expect('single-digit answers are not tracked', h.revealsQ(small, shortSmall) === false);
expect('a named pair is always a leak', h.revealsQ(Object.assign({}, calc, { noPairWith: ['s2'] }), shortOne) === true);
expect('the named pair works from either side', h.revealsQ(shortOne, Object.assign({}, calc, { noPairWith: ['s2'] })) === true);
expect('a number inside a larger number is not a hit', h.revealsQ({ id: 'n3', ch: 'ch1', type: 'num', parts: [{ a: 250 }, { a: 500 }] }, { id: 's5', ch: 'ch1', type: 'short', stem: 'Read 2500 and 5000 from the table.' }) === false);

console.log('PASS t_parse (numbers, currency, thousands spaces, exhibits, mock leak guard)');
