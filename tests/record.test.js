/* Node unit test for the learning model (plan 02): drives the real record() and
   status() from engine/app.js with a fake clock.

   usage: node tests/record.test.js <app-folder>/engine/app.js

   The engine is a browser IIFE, so this harness lifts the four small functions
   that hold the model (status, record, touchAct, checkSession) out of the file
   and runs them in a bare scope with fake progress, storage and time. Any edit
   that removes or renames them fails loudly here. */
'use strict';
const fs = require('fs');

const HOUR = 3600 * 1000;
const T0 = 1700000000000;

function fail(msg) {
  throw new Error(msg);
}

/* ---------- extract a top-level function declaration by name ---------- */
function functionSource(src, name) {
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
      if (!depth) return src.slice(start, p + 1);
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

/* ---------- build the harness ---------- */
const file = process.argv[2];
if (!file) {
  console.error('usage: node tests/record.test.js <app-folder>/engine/app.js');
  process.exit(2);
}
const src = fs.readFileSync(file, 'utf8');
const parts = ['status', 'record', 'touchAct', 'checkSession'].map(n => functionSource(src, n));

const IDLE_SESS_MS = 2 * HOUR;
const SOLID_GAP_MS = 20 * HOUR;

const store = new Map();
const localStorage = {
  getItem: k => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: k => store.delete(k),
};
const KA = 'test:last-act';
let clock = T0;
const P = { v: 1, q: {}, cards: {}, mocks: [], resetAt: 0, migr: 34, sess: 1 };
const ANIM = { prev: {} };
const noSave = () => {};

const harness = new Function(
  'P', 'ANIM', 'save', 'now', 'localStorage', 'KA', 'SOLID_GAP_MS', 'IDLE_SESS_MS',
  parts.join('\n') + '\nreturn {status:status, record:record, touchAct:touchAct, checkSession:checkSession};'
)(P, ANIM, noSave, () => clock, localStorage, KA, SOLID_GAP_MS, IDLE_SESS_MS);

const Q = { id: 'q-test', type: 'mcq' };
const status = q => harness.status(q);
const record = (r, unsure, at) => harness.record(Q, 0, r, !!unsure, at);
const again = (r, unsure) => record(r, unsure, clock);

function reset(sess) {
  store.clear();
  clock = T0;
  P.q = {};
  P.sess = sess == null ? 1 : sess;
}

function expect(name, cond, detail) {
  if (!cond) fail(name + (detail ? ' — ' + detail : ''));
}

/* 1. First correct, sure -> Likely (not Solid) */
reset();
again(1, false);
let r = P.q[Q.id];
expect('first correct answer is Likely', status(Q) === 'likely', JSON.stringify(r));
expect('Likely is stored as k=1 + l=1 (3.3-safe)', r.k === 1 && r.l === 1 && !r.g, JSON.stringify(r));

/* 2. Correct again one hour later in the same session -> still Likely */
clock = T0 + 1 * HOUR;
again(1, false);
r = P.q[Q.id];
expect('same-session repeat after 1 h stays Likely', status(Q) === 'likely', JSON.stringify(r));
expect('the first-correct time is kept', r.lt === T0, 'lt=' + r.lt);

/* 3. Correct again 21 h after the first correct answer -> Solid */
clock = T0 + 21 * HOUR;
again(1, false);
r = P.q[Q.id];
expect('20 h after the first correct answer makes it Solid', status(Q) === 'solid', JSON.stringify(r));
expect('Solid is k>=2 and drops the likely flag', r.k >= 2 && !r.l, JSON.stringify(r));

/* 4. Exactly 20 h after the first correct, even with a same-session repeat in between */
reset();
again(1, false);
clock = T0 + 19 * HOUR;
again(1, false);
expect('19 h after the first correct is still Likely', status(Q) === 'likely');
clock = T0 + 20 * HOUR;
again(1, false);
expect('exactly 20 h after the first correct is Solid', status(Q) === 'solid');

/* 5. Correct again in a later session -> Solid even after minutes */
reset();
again(1, false);
clock = T0 + 30 * 60 * 1000;
expect('30 min away is the same session', harness.checkSession() === false && P.sess === 1, 'sess=' + P.sess);
again(1, false);
expect('same-session confirmation stays Likely', status(Q) === 'likely');

reset();
again(1, false);
clock = T0 + 3 * HOUR; // the app was closed for 3 h: a new session starts
expect('3 h idle starts a new session', harness.checkSession() === true && P.sess === 2, 'sess=' + P.sess);
again(1, false);
expect('a later session makes a correct repeat Solid', status(Q) === 'solid');

/* 6. Any wrong answer -> Shaky, and a following correct answer starts at Likely again */
reset();
again(1, false);
clock = T0 + 2 * HOUR;
again(0, false);
r = P.q[Q.id];
expect('a wrong answer is Shaky', status(Q) === 'shaky' && r.k === 0, JSON.stringify(r));
expect('a wrong answer drops the likely flag', !r.l && !r.lt, JSON.stringify(r));
again(1, false);
expect('a correct answer after a wrong one is Likely', status(Q) === 'likely');

/* 7. Marked as a guess -> Shaky, on the first answer and after a correct one */
reset();
again(1, true);
r = P.q[Q.id];
expect('a guessed correct answer is Shaky', status(Q) === 'shaky', JSON.stringify(r));
expect('a guess is stored as k=1 with no likely flag', r.k === 1 && !r.l && r.g === 1, JSON.stringify(r));

reset();
again(1, false);
clock = T0 + HOUR;
again(1, true);
expect('guessing a repeat knocks it back to Shaky', status(Q) === 'shaky');

/* 8. A Solid answer stays Solid on repeats, and unseen questions are New */
reset();
expect('an unseen question is New', status(Q) === 'new');
again(1, false);
clock = T0 + 21 * HOUR;
again(1, false);
clock = T0 + 22 * HOUR;
again(1, false);
r = P.q[Q.id];
expect('a Solid answer only gets stronger', status(Q) === 'solid' && r.k === 3, JSON.stringify(r));

console.log('PASS t_record (learning model: likely/solid/session/guess rules)');
