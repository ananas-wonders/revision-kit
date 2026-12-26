/* ==========================================================================
   Revision engine v5.3.0 — the Studio layout (DESIGN.md §12).
   Everything a student sees. Progress, marking, sync, updates, pacing and mocks
   stay in app.js and are reached through REVISION._core; nothing here writes to
   storage itself. Off with ?classic=1, U.classic === true or C.layout === 'classic'.

   Device-only keys this file owns in U: beats (parts of a section that were read),
   pos (where reading stopped, by section), lastSec, run (the open practice set),
   wr (drafts of written answers), toc, recent (searches).
   ========================================================================== */
(function () {
  'use strict';
  const core = window.REVISION && window.REVISION._core;
  if (!core) return;
  const C = core.C;
  const sheet = n => [...document.querySelectorAll('link[rel=stylesheet]')].find(l => (l.getAttribute('href') || '').includes('engine/' + n + '.css'));
  function enabled() {
    try {
      if (/(?:^|[?&])labs=1(?:&|$)/.test(location.search)) return true;
      if (/(?:^|[?&])classic=1(?:&|$)/.test(location.search)) return false;
    } catch (e) {}
    const u = core.U();
    return typeof u.classic === 'boolean' ? !u.classic : C.layout !== 'classic';
  }
  const ON = enabled() && (C.chapters || []).length > 0;
  /* the two layouts share class names, so only one stylesheet is ever active */
  const off = sheet(ON ? 'app' : 'labs'); if (off) off.disabled = true;
  if (!ON) return;

  /* ───────── 1. The course and the student, on top of the core ───────── */
  const DAY = 864e5, now = core.now;
  const K = (function () {
    const strip = h => core.strip(String(h == null ? '' : h).replace(/<br\s*\/?>|<\/(p|li|td|tr|h\d)>/g, ' '));
    const dkey = d => { d = new Date(d); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
    const midnight = t => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d; };
    const addDays = (t, n) => { const d = midnight(t); d.setDate(d.getDate() + n); return d; };
    const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const hash = s => { let h = 7; for (const c of String(s)) h = h * 31 + c.charCodeAt(0) | 0; return h; };
    const shuffle = (a, r) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
    const by = (list, k) => { const m = {}; list.forEach(x => (m[x[k]] = m[x[k]] || []).push(x)); return m; };

    const ALLQ = C.questions || [], Q = Object.fromEntries(ALLQ.map(q => [q.id, q])), QS = ALLQ.filter(q => !(q.dup && Q[q.dup]));
    /* a course without sections is read one chapter at a time */
    const SECS = C.sections && C.sections.length ? C.sections : C.chapters.map(c => ({ id: c.id, ch: c.id, title: c.title || c.short || 'Chapter ' + c.n, lede: c.intro || '', beats: [], checks: [], virtual: true }));
    SECS.forEach(s => { s.beats = s.beats || []; });
    const SEC = Object.fromEntries(SECS.map(s => [s.id, s])), CH = Object.fromEntries(C.chapters.map(c => [c.id, c])), CARDS = C.cards || [];
    const secOf = q => SEC[q.sec] ? q.sec : SEC[(C.secAlias || {})[q.sec]] ? C.secAlias[q.sec] : SECS[0].virtual ? q.ch : null;
    const findSec = id => SEC[id] || SEC[(C.secAlias || {})[id]] || null;
    const home = new Map(QS.map(q => [q, secOf(q)])), so = q => home.get(q);
    const qBySec = {}; QS.forEach(q => { const s = so(q); if (s) (qBySec[s] = qBySec[s] || []).push(q); });
    const cBySec = {}; CARDS.forEach(c => { const s = secOf(c); if (s) (cBySec[s] = cBySec[s] || []).push(c); });
    const CARD = Object.fromEntries(CARDS.map(c => [c.id, c])), SRC = Object.fromEntries((C.sources || []).map(s => [s.id, s]));
    const no = s => { s = typeof s === 'string' ? SEC[s] || s : s; return typeof s === 'string' ? s.replace('-', '.') : s.virtual ? String(CH[s.ch].n) : s.id.replace('-', '.'); };
    const TYPE = { mcq: 'Multiple choice', tf: 'True or false', multi: 'Several answers', num: 'Calculation', cloze: 'Fill the gaps', order: 'Put in order', match: 'Matching', short: 'Short answer', essay: 'Essay' };
    const written = q => q.type === 'short' || q.type === 'essay';

    /* memo: cleared on every change of progress or plan */
    let memo = {};
    const m1 = (k, f) => k in memo ? memo[k] : (memo[k] = f());
    const touch = progress => { memo = {}; core.save(!!progress); };
    const fresh = () => { memo = {}; };
    const U = core.U, P = core.P;
    const rec = id => { const r = P().q[id]; return r && r.k != null ? r : null; };
    const st = q => core.status(q);
    const inScope = ch => !(U().off || []).includes(ch);
    const pool = () => m1('pool', () => { const u = U(), t = u.offT || [], s = u.offS || []; return QS.filter(q => inScope(q.ch) && !t.includes(q.type) && !s.includes(q.origin)); });
    const cardOK = id => { const r = P().cards[id]; return !!(r && r.k); };
    const beatRead = (s, b) => !!(P().seen && P().seen[s.id]) || !!(U().beats || {})[b.id];
    const beatsRead = s => s.beats.length ? s.beats.filter(b => beatRead(s, b)).length : 0;
    const wasRead = s => s.beats.length ? beatsRead(s) === s.beats.length : !!(P().seen && P().seen[s.id]);
    function readBeat(s, id) { const u = U(); u.beats = u.beats || {}; if (u.beats[id]) return; u.beats[id] = 1; if (s.beats.every(b => u.beats[b.id])) markSeen(s); else touch(); }
    function markSeen(s) { if (!P().seen[s.id]) { P().seen[s.id] = now(); touch(true); } }
    const checksOf = s => (s.checks || []).filter(id => Q[id]);
    const checksDone = s => checksOf(s).filter(id => rec(id)).length;
    const good = r => !!r && r.r === 1 && !r.g;
    const secStat = s => m1('s' + s.id, () => {
      const qs = qBySec[s.id] || [], a = qs.filter(q => rec(q.id)), ok = a.filter(q => good(rec(q.id))).length, acc = a.length ? ok / a.length : 0, br = beatsRead(s);
      const x = a.length >= 3 && acc < .6 ? 'weak' : qs.length && a.length >= Math.min(8, qs.length) && acc >= .8 && wasRead(s) ? 'solid' : a.length || br || wasRead(s) ? 'going' : 'new';
      return { st: x, n: qs.length, done: a.length, good: ok, acc, br };
    });
    const STAT = { solid: 'Solid', weak: 'Needs work', going: 'Started', new: 'Not started' };
    /* due: right once and ready for the second time, or solid and not seen for a while (the engine's own gaps) */
    const BACK = k => k >= 5 ? 35 : k === 4 ? 16 : k === 3 ? 7 : 3;
    const isDue = q => { const r = rec(q.id); if (!r) return false; const s = st(q), at = r.t0 || r.t || 0; return s === 'likely' ? r.s !== P().sess || now() - (r.lt || at) >= 20 * 36e5 : s === 'solid' && now() - at >= BACK(r.k) * DAY; };
    const isMiss = q => { const r = P().q[q.id]; return !!r && (!!r.f || (r.k != null && st(q) === 'shaky')); };
    const isWeak = q => so(q) && secStat(SEC[so(q)]).st === 'weak' && !(good(rec(q.id)) && now() - rec(q.id).t < DAY);
    const isNew = q => !rec(q.id);
    const SETS = { miss: ['Mistakes and guesses', isMiss], weak: ['Sections that need work', isWeak], due: ['Due for review', isDue], new: ['Not seen yet', isNew], all: ['All questions', () => true], method: ['Which method?', q => /method choice/i.test(q.skill || '')] };
    const inSet = k => m1('set' + k, () => pool().filter(SETS[k][1]));

    const mine = () => m1('mine', () => SECS.filter(s => inScope(s.ch))), others = () => m1('others', () => SECS.filter(s => !inScope(s.ch))), chOn = () => C.chapters.filter(c => inScope(c.id)), cardsOn = () => CARDS.filter(c => inScope(c.ch));
    const scoped = () => { const ev = core.Events.chapters(); return SECS.filter(s => inScope(s.ch) && (!ev || ev.includes(s.ch))); };
    const finished = s => wasRead(s) && checksDone(s) >= checksOf(s).length;
    const current = () => { const l = SEC[U().lastSec], open = scoped().filter(s => !finished(s)); return l && inScope(l.ch) && !finished(l) ? l : open[0] || null; };
    const any = () => Object.keys(P().q).some(id => rec(id)) || Object.keys(P().seen || {}).length > 0 || Object.keys(U().beats || {}).length > 0;

    /* A useful mix: a few mistakes, a few due, then new ones from where the student is reading. */
    function smart(n) {
      const r = rng(now()), out = [], seen = new Set(), add = (list, k) => { for (const q of list) { if (k <= 0) break; if (!seen.has(q.id) && !written(q)) { seen.add(q.id); out.push(q); k--; } } };
      const cur = current(), ci = cur ? SECS.indexOf(cur) : -1, ev = core.Events.chapters(), first = l => ev ? [...l].sort((a, b) => ev.includes(b.ch) - ev.includes(a.ch)) : l;
      add(first(shuffle(inSet('miss'), r)), Math.ceil(n * .35)); add(first(shuffle(inSet('due'), r)), Math.ceil(n * .25));
      add(shuffle(inSet('new').filter(q => so(q) && SECS.indexOf(SEC[so(q)]) <= ci), r), n - out.length); add(first(inSet('new')), n - out.length); add(shuffle(pool(), r), n - out.length);
      return shuffle(out, r).map(q => q.id);
    }
    const draw = (list, n) => (n && list.length > n ? shuffle(list, rng(now())).slice(0, n) : list).map(q => q.id);

    /* questions answered on each of the last days, from the time of each answer */
    const hist = () => m1('hist', () => { const h = {}; Object.values(P().q).forEach(r => { if (r && r.k != null && r.t) { const k = dkey(r.t0 || r.t); h[k] = (h[k] || 0) + 1; } }); return h; });
    /* the next exam, or the last one when all of them are over; null with no dates */
    const exam = () => m1('exam', () => { if (core.Events.off()) return null; const e = core.Events.next() || core.Events.list().slice(-1)[0]; return e ? { id: e.id, label: core.Events.name(e), date: e.date, time: e.time || '', chapters: e.chapters, D: core.Events.days(e) } : null; });
    const pace = () => m1('pace', () => {
      const p = core.Pace.plan(), t = core.dailyTarget(), e = exam(), D = e ? e.D : null, auto = p.mode === 'auto', miss = inSet('miss').length;
      const today = hist()[dkey(now())] || 0, off = p.mode === 'off', goal = off ? 0 : !auto ? t.t : D === 0 ? 10 : D === 1 ? Math.max(10, Math.min(30, miss)) : t.t;
      return { D, goal, off, auto, today, left: p.left, spare: auto && D > 2 ? 1 : 0, slack: p.spare, tight: D > 1 && p.late, need: p.enough, days: p.need, reach: D > 0 ? Math.min(p.left, goal * D) : 0, run: off || !goal ? 0 : Math.ceil(Math.max(0, p.left - Math.max(0, goal - today)) / goal), end: addDays(now(), Math.max(0, p.need - 1)) };
    });
    function record(q, resp, res, guess) {
      core.record(q, resp, res, !!guess);
      const r = P().q[q.id]; if (r.f && res === 1 && !guess) { r.f = 0; r.ft = now(); }
      touch(true);
    }

    /* ── answers, in the engine's own formats ── */
    const orderStart = q => { const n = q.items.map((_, i) => i); let o = shuffle(n, rng(hash(q.id))); if (o.every((v, i) => v === i)) o = o.reverse(); return o; };
    const matchOpts = q => shuffle(q.pairs.map((_, i) => i), rng(hash(q.id) + 1));
    const right = q => q.type === 'tf' ? (q.a ? 0 : 1) : q.a;
    const resp = (q, a) => written(q) ? { txt: a || '' } : a;
    const ready = (q, r) => q.type === 'order' ? true : written(q) ? !!(r.a && r.a.trim()) : core.answered(q, r.a);
    const grade = (q, r) => written(q) ? (r.self == null ? null : r.self) : core.grade(q, r.a);
    const badNums = (q, r) => q.type !== 'num' ? [] : q.parts.map((_, i) => i).filter(i => { const v = (r.a || [])[i]; return v && String(v).trim() && isNaN(core.parseNum(v)); });
    const norm = s => String(s == null ? '' : s).toLowerCase().replace(/[’']/g, "'").replace(/[^a-z0-9%.'\- ]/g, '').replace(/\s+/g, ' ').trim();
    const clozeOK = (q, i, v) => [].concat(q.a[i]).some(x => norm(x) === norm(v));

    /* ── notes: each chapter's HTML, split at its section headings ── */
    const notes = {};
    function noteFor(id) {
      if (notes[id] !== undefined) return notes[id];
      const s = SEC[id], t = document.createElement('template'); t.innerHTML = (C.notes || {})[s.ch] || '';
      if (s.virtual) { const d = document.createElement('div'); d.append(t.content); return (notes[id] = d.textContent.trim() ? tidy(d).innerHTML : null); }
      let cur = null; const parts = {}, intro = document.createDocumentFragment();
      [...t.content.childNodes].forEach(n => { if (n.nodeType === 1 && /^s-/.test(n.id) && findSec(n.id.slice(2))) { cur = findSec(n.id.slice(2)).id; parts[cur] = parts[cur] || document.createDocumentFragment(); return; } (cur ? parts[cur] : intro).append(n); });
      SECS.filter(x => x.ch === s.ch).forEach((x, i) => {
        const f = parts[x.id]; if (!f) { notes[x.id] = null; return; }
        const d = document.createElement('div'); if (!i && intro.textContent.trim()) { const c = document.createElement('div'); c.className = 'chint'; c.append(intro); d.append(c); }
        d.append(f); notes[x.id] = tidy(d).innerHTML;
      });
      return notes[id];
    }
    function tidy(d) {
      d.querySelectorAll('.scrollx').forEach(x => x.replaceWith(...x.childNodes));
      d.querySelectorAll('table').forEach(t => {
        const w = document.createElement('div'); w.className = 'tw'; w.tabIndex = 0; w.setAttribute('role', 'region'); w.setAttribute('aria-label', 'Table'); t.replaceWith(w); w.append(t);
        const rows = [...t.rows], cols = Math.max(0, ...rows.map(r => r.cells.length));
        for (let c = 0; c < cols; c++) { const body = rows.filter(r => r.cells[c] && r.cells[c].tagName === 'TD').map(r => r.cells[c]).filter(x => x.textContent.trim()); if (body.length && body.every(x => /^[\s$£€(+−–-]*[\d.,]+[\s%)kKmM]*$/.test(x.textContent))) rows.forEach(r => r.cells[c] && r.cells.length === cols && r.cells[c].classList.add('r')); }
      });
      d.querySelectorAll('.qcheck').forEach(x => { if (!Q[x.dataset.q]) x.remove(); });
      d.querySelectorAll('.formula').forEach(x => { x.innerHTML = math(x.innerHTML); });
      return d;
    }
    const clean = h => { const d = document.createElement('div'); d.innerHTML = h || ''; return tidy(d).innerHTML; };

    return { mine, others, chOn, cardsOn, QS, Q, so, SECS, SEC, CH, CARD, CARDS, SRC, qBySec, cBySec, no, TYPE, STAT, SETS, strip, clean, dkey, addDays, midnight, rng, shuffle, touch, fresh, rec, inScope, pool, cardOK, beatRead, beatsRead, wasRead, readBeat, markSeen, checksOf, checksDone, secStat, finished, current, any, inSet, smart, draw, hist, exam, pace, record, orderStart, matchOpts, right, resp, ready, grade, badNums, clozeOK, noteFor, findSec, written };
  })();

  const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => [...(r || document).querySelectorAll(s)];
  const root = document.documentElement, body = document.body, esc = core.esc;
  let main = null;                                    /* the page; made by mount() */
  const I = (n, c) => (core.ICO[n] || '').replace('class="ph', 'class="i ' + (c || '') + ' ph');
  const AR = I('arrow-right', 'ar plain');
  const nf = n => Number(n).toLocaleString('en-GB'), pl = (n, w, p) => nf(n) + ' ' + (n === 1 ? w : p || w + 's');
  const pct = x => Math.round(x * 100), calm = () => { try { return matchMedia('(prefers-reduced-motion:reduce)').matches; } catch (e) { return false; } };
  const fdate = (d, o) => (d instanceof Date ? d : new Date(/^\d{4}-\d\d-\d\d$/.test(d) ? d + 'T12:00' : d)).toLocaleDateString('en-GB', o || { weekday: 'short', day: 'numeric', month: 'short' });
  const U = core.U, P = core.P, save = () => core.save();
  const isDark = () => root.dataset.theme === 'dark';
  function look(fade, change) {
    const go = () => { if (change) change(); };
    if (fade && !calm()) { root.classList.add('theming'); go(); clearTimeout(look.t); look.t = setTimeout(() => root.classList.remove('theming'), 420); } else go();
  }
  const setQ = (el, k, v) => { if (el) el.setAttribute(k, v); };

  /* ── formulas: the plain text in the course file, typeset ──
     "Q = f ÷ (s − v)" becomes a stacked fraction with italic variables. Text the parser doesn't know is left as it is,
     and nothing is ever dropped: the words, numbers and signs on screen are the ones in the course file. */
  const math = (function () {
    const REL = '=≈≠≤≥<>→⇒⟺⇔', BIN = '+−×·±-', OPEN = { '(': ')', '[': ']', '{': '}' };
    const esc1 = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    function tokens(html) {
      const t = document.createElement('template'); t.innerHTML = html; const lines = [[]]; let bold = false, sp = false;
      const put = k => { lines[lines.length - 1].push(Object.assign({ sp, bold }, k)); sp = false; };
      (function walk(n) {
        n.childNodes.forEach(c => {
          if (c.nodeType === 3) {
            const re = /(\s+)|(\$?\d[\d,]*(?:\.\d+)?%?)|((?:%?[Δ∆]|%)?[\p{L}][\p{L}\p{M}’'₀-₉ₐ-ₜ₊₋]*\*?|%)|([^\s])/gu; let m;
            while ((m = re.exec(c.data))) { const l = lines[lines.length - 1], p = l[l.length - 1]; if (m[1]) sp = true; else if (m[2] && p && !sp && p.t === 'w' && !p.x && /^[A-Za-z]$/.test(p.s) && /^\d$/.test(m[2])) p.x = `<sub>${m[2]}</sub>`; else if (p && p.t === 'o' && p.s === '^') { l.pop(); l[l.length - 1].x = (l[l.length - 1].x || '') + `<span class="sr">^</span><sup>${esc1(m[0])}</sup>`; } else if (m[2]) put({ t: 'n', s: m[2] }); else if (m[3]) put({ t: 'w', s: m[3] }); else put({ t: 'o', s: m[4] }); }
          } else if (c.nodeType === 1) {
            const g = c.tagName; if (g === 'BR') { lines.push([]); sp = false; } else if (g === 'SUB' || g === 'SUP') { const l = lines[lines.length - 1], p = l[l.length - 1]; if (p) p.x = (p.x || '') + `<${g.toLowerCase()}>${c.innerHTML}</${g.toLowerCase()}>`; }
            else { const was = bold; bold = bold || g === 'B' || g === 'STRONG'; walk(c); bold = was; }
          }
        });
      })(t.content);
      return lines;
    }
    /* " · " between statements starts a new line; a tight "α·max" is a product */
    function split(l) { const out = [[]]; let d = 0; l.forEach((k, i) => { if (k.t === 'o' && '([{'.includes(k.s)) d++; if (k.t === 'o' && ')]}'.includes(k.s)) d--; if (k.t === 'o' && k.s === '·' && !d && k.sp && l[i + 1] && l[i + 1].sp) out.push([]); else out[out.length - 1].push(k); }); return out.filter(x => x.length); }
    function word(k) {
      const m = /^(%?[Δ∆]|%)?(.*)$/u.exec(k.s), pre = m[1] || '', w = m[2], sub = k.x ? k.x.replace(/<su[bp]>/g, s => s) : '';
      if (/^[a-z][A-Z]$/.test(w)) return { h: `<i>${w[0]}</i><i>${w[1]}</i>` + sub, words: 0 };
      if (/^[QPE][dsx]$/.test(w)) return { h: `${pre}<i>${w[0]}</i><sub>${w[1]}</sub>` + sub, words: 0 };
      const core1 = w.replace(/[₀-₉ₐ-ₜ₊₋*’']/g, ''), it = core1.length === 1 && /\p{L}/u.test(core1) && core1 !== 'Σ' || /^[A-Za-z]\d+$/.test(w), caps = core1.length > 1 && core1 === core1.toUpperCase();
      const body = core1 === 'Σ' ? `<span class="msum">Σ</span>` : it ? `<i>${esc1(w)}</i>` : caps ? `<span class="mcap">${esc1(w)}</span>` : `<span class="mtx">${esc1(w)}</span>`;
      return { h: (pre ? `<span class="mpre">${pre}</span>` : '') + body + sub, words: !it && !caps && core1 !== 'Σ' ? 1 : 0 };
    }
    function parse(l, i, end, depth) {                      /* → [nodes, next] */
      const out = [];
      for (; i < l.length; i++) {
        const k = l[i]; let n;
        if (k.t === 'o' && end && k.s === end) return [out, i];
        if (k.t === 'o' && OPEN[k.s]) { const [inn, j] = parse(l, i + 1, OPEN[k.s], depth + 1); const e = l[j]; n = { g: k.s, c: e ? e.s : '', inn, x: e && e.x || '' }; i = j; }
        else if (k.t === 'o' && k.s === '|') { let j = i + 1, d = 0; for (; j < l.length; j++) { const s = l[j].t === 'o' && l[j].s; if (s && OPEN[s]) d++; else if (s && ')]}'.includes(s)) d--; else if (s === '|' && !d) break; } if (j < l.length) { n = { g: '|', c: '|', inn: parse(l.slice(i + 1, j), 0, null, depth + 1)[0], x: l[j].x || '' }; i = j; } else n = { h: '|' }; }
        else if (k.t === 'o' && k.s === '÷') n = { op: '÷' };
        else if (k.t === 'o' && k.s === '-' && !k.sp) n = { h: '-' };
        else if (k.t === 'o' && (REL + BIN).includes(k.s)) { const p = out[out.length - 1]; n = { op: k.s, rel: REL.includes(k.s), un: '−-+±'.includes(k.s) && (!p || p.op) }; }
        else if (k.t === 'o') n = { h: esc1(k.s) + (k.x || ''), pun: /[,;:]/.test(k.s) };
        else if (k.t === 'n') n = { h: `<span class="mnum">${k.s}</span>` + (k.x || '') };
        else n = word(k);
        n.sp = k.sp; if (k.bold) n.b = 1; out.push(n);
      }
      return [out, i];
    }
    const wordy = r => r.reduce((a, n) => a + (n.words || 0) + (n.inn ? wordy(n.inn) : 0), 0);
    function frac(ns, depth) {
      ns.forEach(n => { if (n.inn) n.inn = frac(n.inn, depth + 1); });
      const out = []; let run = [], cut = 0;                  /* run = what the next ÷ would divide */
      for (let i = 0; i < ns.length; i++) {
        const n = ns[i];
        if (n.op === '÷') {
          const den = []; let j = i + 1; while (j < ns.length && !ns[j].op && !ns[j].pun && !(den.length && ns[j].inn && ns[j].sp && wordy(ns[j].inn) > 1)) den.push(ns[j++]);
          const num = out.slice(cut), tall = x => x.some(y => y.f || y.inn && tall(y.inn));
          if (num.length && den.length && wordy(num) < 7 && wordy(den) < 7 && !(depth > 1 && (tall(num) || tall(den)))) { out.length = cut; out.push({ f: [num, den], sp: num[0].sp, deep: tall(num) || tall(den) }); i = j - 1; continue; }
          out.push(Object.assign(n, { op: '÷' })); cut = out.length; continue;
        }
        out.push(n); if (n.op || n.pun) cut = out.length;
      }
      return out;
    }
    const peel = r => r.length === 1 && r[0].g && '([{'.includes(r[0].g) && !r[0].x ? r[0].inn : r;
    const hasF = r => r.some(n => n.f || n.inn && hasF(n.inn));
    function draw(ns, top) {
      return ns.map((n, i) => {
        let h; const gap = n.sp && i && !n.op && !(ns[i - 1] || {}).op ? ' ' : '';
        if (n.f) { const [a, b] = n.f, pa = peel(a), pb = peel(b); h = `<span class="mf"><span class="mn">${pa !== a ? `<span class="sr">${a[0].g}</span>` : ''}${draw(pa)}${pa !== a ? `<span class="sr">${a[0].c}</span>` : ''}</span><span class="sr"> ÷ </span><span class="md">${pb !== b ? `<span class="sr">${b[0].g}</span>` : ''}${draw(pb)}${pb !== b ? `<span class="sr">${b[0].c}</span>` : ''}</span></span>`; }
        else if (n.inn) { const t = hasF(n.inn) ? ' tall' : ''; h = `<span class="mg${t}"><span class="mb">${n.g}</span>${draw(n.inn)}<span class="mb">${n.c}</span></span>${n.x}`; }
        else if (n.op) h = `${top && i && !n.un ? '<wbr>' : ''}<span class="${n.un ? 'mun' : n.rel ? 'mrel' : 'mbin'}">${esc1(n.op)}</span>`;   /* a long line may break before a sign */
        else h = n.h;
        return gap + (n.b ? `<b>${h}</b>` : h);
      }).join('');
    }
    const memo = {};
    return html => memo[html] || (memo[html] = (() => { try { return `<span class="math">${tokens(html).flatMap(split).map(l => `<span class="ml">${draw(frac(parse(l, 0, null, 0)[0], 0), true)}</span>`).join('')}</span>`; } catch (e) { return html; } })());
  })();

  /* ───────── glide pill ───────── */
  const last = {};
  function glide(el, id) {
    if (!el) return; const y = el.dataset.glide === 'y', on = $('[aria-current],[aria-pressed=true],[aria-selected=true]', el); let p = $(':scope>.pill', el), fresh = !p;
    if (!p) { p = document.createElement('span'); p.className = 'pill'; el.prepend(p); }
    if (!on) { p.style.opacity = 0; return; } p.style.opacity = 1;
    const a = y ? on.offsetTop : on.offsetLeft, b = y ? el.offsetHeight - on.offsetTop - on.offsetHeight : Math.max(0, el.scrollWidth - on.offsetLeft - on.offsetWidth), was = last[id];
    if (!el.offsetWidth) return;
    const set = (g1, g2) => { p.style.setProperty('--g1', g1 + 'px'); p.style.setProperty('--g2', g2 + 'px'); };
    if (!y) p.style.width = el.scrollWidth + 'px';
    if (was && (was[0] !== a || was[1] !== b)) { p.style.transition = 'none'; set(was[0], was[1]); p.offsetWidth; p.classList.toggle('back', a > was[0]); p.style.transition = ''; set(a, b); }
    else if (!was || was[0] !== a || fresh) { p.style.transition = 'none'; set(a, b); p.offsetWidth; p.style.transition = ''; } else set(a, b);
    last[id] = [a, b];
  }
  const glides = r => $$('[data-glide]', r).forEach(e => glide(e, e.dataset.gid));
  addEventListener('resize', () => { Object.keys(last).forEach(k => delete last[k]); glides(document); });
  const seg = (gid, act, items, cur, o) => { o = o || {}; const tab = o.tab; return `<div class="seg ${o.cls || ''}" data-glide="x" data-gid="${gid}" role="${tab ? 'tablist' : 'group'}" aria-label="${esc(o.label || '')}">${items.map(([v, t, n]) => `<button type="button" data-a="${act}" data-v="${v}" ${tab ? `role="tab" aria-selected="${v === cur}"` : `aria-pressed="${String(v) === String(cur)}"`}>${t}${n != null ? `<span class="n num">${n}</span>` : ''}</button>`).join('')}</div>`; };

  /* ───────── shell ───────── */
  /* the rail shows what this course has, in one fixed order; phones keep four tabs and reach the rest from Practise */
  const has = { cards: K.CARDS.length > 0, papers: !!(C.papers && (C.papers.items || []).length), written: !!(C.essay && (C.essay.prompts || []).length), methods: !!(C.frameworks && (C.frameworks.items || []).length), formulas: !!(C.formulas && (C.formulas.items || []).length) };
  const BASE = [['home', 'Home', 'house'], ['sections', 'Sections', 'list-bullets'], K.QS.length && ['practise', 'Practise', 'target']].filter(Boolean);
  const MODS = [has.cards && ['cards', 'Flashcards', 'cards'], has.papers && ['papers', C.papers.label || 'Past papers', 'exam'], has.written && ['written', C.essay.label || 'Written answers', 'note-pencil'], has.methods && ['methods', C.frameworks.label || 'Methods', 'compass'], (has.formulas || has.cards) && ['formulas', 'Reference', 'notebook']].filter(Boolean);
  const NAV = BASE.concat(MODS), PHONE = BASE.concat(MODS.filter(m => m[0] === 'formulas'));
  const under = { read: 'sections', run: 'practise', one: 'practise', mock: 'practise' };
  const refName = () => has.formulas ? 'Formulas' : 'Key ideas';
  const letter = (C.shortTitle || C.title || C.code || 'R').trim()[0].toUpperCase();
  function mount() {
    /* the Classic shell stays in the page, out of sight, because the core looks for some of its parts */
    const cl = $('#classic-shell') || document.createElement('div'); cl.id = 'classic-shell'; cl.hidden = true; cl.inert = true;
    const toastEl = $('#toast'); [...body.childNodes].forEach(n => { if (n !== cl && n.nodeName !== 'SCRIPT') cl.append(n); }); $$('#main,#view,.skip', cl).forEach(e => { if (e.id === 'main') e.removeAttribute('id'); });
    const app = document.createElement('div'); app.id = 'app';
    app.innerHTML = `<a class="skip" href="#main" data-a="skip">Skip to content</a><header class="phtop" id="phtop"></header><aside class="rail" id="rail"></aside><div class="toc-scrim" id="tscrim" data-a="toc"></div><nav class="toc" id="toc" aria-label="Contents" inert></nav><main id="main" tabindex="-1"></main><nav class="phnav" id="phnav" data-glide="x" data-gid="phnav" aria-label="Main" style="--n:${PHONE.length}"></nav>
      <dialog class="find" id="find" aria-label="Search"></dialog><dialog class="setd" id="set" aria-label="Settings"></dialog><dialog class="dlg" id="dlg" aria-label="Options"></dialog><dialog class="lightbox" id="box" aria-label="Figure"></dialog><div class="mtip" id="mtip" aria-hidden="true"></div>`;
    body.prepend(cl); body.prepend(app); if (toastEl) body.append(toastEl); main = $('#main', app); body.classList.add('labs-on'); shell(); dialogs(); look();
  }
  function shell() {
    const b = (v, l, ic, x) => `<button type="button" class="rb" data-a="${x || 'nav'}" data-v="${v}" aria-label="${esc(l)}">${I(ic)}`, key = v => NAV.findIndex(n => n[0] === v) + 1;
    const item = ([v, l, ic]) => b(v, l, ic) + `<span class="tip">${esc(l)}<kbd>${key(v)}</kbd></span></button>`;
    $('#rail').innerHTML = `<button type="button" class="dt" data-a="nav" data-v="home" aria-label="${esc(C.title || C.code)}, home">${esc(letter)}<span class="tip">${esc(C.title || C.code)}</span></button>
      <nav data-glide="y" data-gid="rail" aria-label="Main">${BASE.map(item).join('')}${MODS.length ? '<i class="cutr" aria-hidden="true"></i>' + MODS.map(item).join('') : ''}</nav>
      <div class="foot">${b('', 'Search', 'magnifying-glass', 'search')}<span class="tip">Search<kbd>/</kbd></span></button><span id="thB"></span>${b('', 'Settings', 'sliders-horizontal', 'settings')}<i class="pip" hidden></i><span class="tip">Settings</span></button></div>`;
    $('#phtop').innerHTML = `<span class="dt" aria-hidden="true">${esc(letter)}</span><b>${esc(C.shortTitle || C.title || C.code)}</b><button class="ic" data-a="search" aria-label="Search">${I('magnifying-glass')}</button><button class="ic" data-a="settings" aria-label="Settings">${I('sliders-horizontal')}<i class="pip" hidden></i></button>`;
    $('#phnav').innerHTML = PHONE.map(([v, l, ic]) => `<button type="button" data-a="nav" data-v="${v}">${I(ic)}<span>${esc(l)}</span></button>`).join('');
  }
  function paintRail() {
    if (!main) return; const v = under[R.view] || R.view, inPh = PHONE.some(n => n[0] === v);
    $$('#rail nav button,#phnav button').forEach(b => b.dataset.v === (b.closest('#phnav') && !inPh ? 'practise' : v) ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
    const d = isDark(); $('#thB').innerHTML = `<button type="button" class="rb" data-a="theme" aria-label="Use ${d ? 'light' : 'dark'} theme">${I(d ? 'sun' : 'moon')}<span class="tip">${d ? 'Light theme' : 'Dark theme'}</span></button>`;
    glide($('#rail nav'), 'rail'); glide($('#phnav'), 'phnav');
  }
  let tt; function toast(m, act) { const t = $('#toast'); if (!t) return; clearTimeout(t._t); t.innerHTML = `<span>${esc(m)}</span>${act ? `<button type="button">${esc(act[0])}</button>` : ''}`; if (act) $('button', t).onclick = () => { t.classList.remove('on'); act[1](); }; t.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => t.classList.remove('on'), act ? 7000 : 3200); }

  /* ───────── router ───────── */
  const R = { view: '', a: [] }; const VIEWS = {}; const scrolls = {};
  const go = h => { if (location.hash === h) route(true); else location.hash = h; };
  const head = (t, o) => { o = o || {}; return `<header class="pgh"><div class="ttl">${o.back ? `<button class="ic" data-a="go" data-v="${o.back}" aria-label="Back">${I('arrow-left', 'plain')}</button>` : ''}<h1 tabindex="-1">${t}</h1></div>${o.right || ''}</header>`; };
  /* addresses from every earlier engine still open the right page */
  function parse(raw) {
    const p = String(raw || '').replace(/^#\/?/, '').split('/').map(x => { try { return decodeURIComponent(x); } catch (e) { return x; } }), h = p[0], a = p.slice(1);
    if (h === 's') return ['read', ...a]; if (h === 'notes') return a[1] ? ['read', a[1].replace(/^s-/, '')] : ['sections']; if (h === 'q') return ['one', a[0]];
    if (h === 'practice' || h === 'exam') return ['practise']; if (h === 'revisit') return ['run', 'miss', '20']; if (h === 'mock') return U().mock ? ['mock'] : ['practise'];
    if (h === 'keys') return ['formulas', 'ideas']; if (h === 'cram') return ['formulas']; if (h === 'frameworks') return ['methods', ...a]; if (h === 'essay') return ['written', ...a];
    return [h || 'home', ...a];
  }
  function route(force) {
    if (!main || (!force && R.key === location.hash)) return;
    const p = parse(location.hash); let v = p[0]; if (!VIEWS[v]) { v = 'home'; if (location.hash.length > 2) toast('That link isn’t in this course'); }
    if (R.key != null) scrolls[R.key] = scrollY;
    const same = R.view === v, was = R.key; leave(); closeAll(); R.view = v; R.a = p.slice(1); R.key = location.hash;
    body.classList.toggle('read', v === 'read'); body.classList.toggle('focus', ['run', 'mock', 'one'].includes(v));
    main.classList.remove('enter'); const deep = VIEWS[v](...R.a); if (R.key !== location.hash) return; void main.offsetWidth; main.classList.add('enter'); clearTimeout(route.t); route.t = setTimeout(() => main.classList.remove('enter'), 1400);
    tocSync(); paintRail(); glides(main);
    const h = $('h1', main); document.title = (h ? h.textContent + ' | ' : '') + (C.code || C.title);
    if (!deep) scrollTo(0, R.back && scrolls[R.key] || 0);
    if (was != null && h && !same) h.focus({ preventScroll: true }); R.back = false;
  }
  addEventListener('hashchange', () => route());
  addEventListener('popstate', () => { R.back = true; }, true);
  const redraw = () => { if (!main) return; const y = scrollY, f = document.activeElement, k = f && main.contains(f) && f.dataset.a && `[data-a="${f.dataset.a}"][data-v="${f.dataset.v}"]`; VIEWS[R.view](...R.a); glides(main); paintRail(); scrollTo(0, y); if (k) { const e = $(k, main); if (e) e.focus({ preventScroll: true }); } };
  function leave() { hideTip(); clearInterval(clock); clearInterval(WT); }

  /* ───────── home ───────── */
  const beatTitle = (s, id) => { const b = s.beats.find(x => x.id === id); return b ? b.title : ''; };
  const segbar = (n, on) => n > 14 ? `<span class="segbar"><i style="flex:${on || .0001}" class="on"></i><i style="flex:${Math.max(.0001, n - on)}"></i></span>` : `<span class="segbar" aria-hidden="true">${Array.from({ length: n }, (_, i) => `<i class="${i < on ? 'on' : ''}"></i>`).join('')}</span>`;
  function hero() {
    const pc = K.pace(), s = K.current(), miss = K.inSet('miss').length, weak = K.inSet('weak').length, due = K.inSet('due').length, any = K.any();
    const lab = (K.exam() || {}).label || 'Exam', btn = (h, t) => `<a class="btn" href="${h}">${t}${AR}</a>`, gh = (h, t) => `<a class="btn gh" href="${h}">${t}</a>`;
    const wrap = (where, h1, say, btns, extra) => `<div class="slab"><div class="in"><p class="where">${where}</p><h1 tabindex="-1">${h1}</h1><p class="say">${say}</p><div class="btns">${btns}</div>${extra || ''}</div>${[0, 1].includes(pc.D) ? '' : quick()}</div>`;
    const warm = pc.D === 0 ? K.pool().filter(q => { const r = K.rec(q.id); return r && r.r === 1 && !r.g && !K.written(q); }).length : 0;
    if (pc.D === 0) return wrap(esc(lab), 'It’s today', warm > 2 ? 'One short warm-up on things you already know, then leave it alone.' : 'Skim the formulas and the traps. That is the best use of the next half hour.', warm > 2 ? btn('#/run/warm', `Warm up with ${Math.min(10, warm)} questions`) + gh('#/formulas', refName()) : btn('#/formulas', 'Open ' + refName().toLowerCase()) + gh('#/formulas/traps', 'Common traps'));
    if (pc.D === 1) return wrap(esc(lab) + ' is tomorrow', miss ? 'Go back over what you missed' : 'Keep it light tonight', miss ? `${pl(miss, 'question')} you got wrong or guessed. Fixing those is worth more tonight than starting anything new.` : 'Nothing is marked as a mistake. Read the formulas and traps once, then sleep.', (miss ? btn('#/run/miss/20', miss > 20 ? 'Review 20 mistakes' : 'Review ' + pl(miss, 'mistake')) : btn('#/formulas', 'Open ' + refName().toLowerCase())) + gh('#/formulas/traps', 'Common traps'));
    if (!s) { const w = miss ? ['miss', 'Review your mistakes', `${pl(miss, 'question')} you got wrong or guessed the last time round.`] : due ? ['due', 'Keep it fresh', `${pl(due, 'question')} you knew a while ago and haven’t seen since.`] : ['smart', 'Everything is up to date', 'Every section is read and nothing is due. A mixed set keeps it that way.'];
      return wrap('You’ve covered every section', w[1], w[2], btn('#/run/' + w[0] + '/20', 'Start 20 questions') + gh('#/practise', 'Sit a mock')); }
    const x = K.secStat(s), ck = K.checksOf(s), cd = K.checksDone(s), cards = K.cBySec[s.id] || [], kd = cards.filter(c => K.cardOK(c.id)).length, at = (U().pos || {})[s.id], started = x.br || cd, nb = s.beats.length;
    const mins = Math.max(1, Math.round((s.minutes || nb * 2 || 8) * (nb ? 1 - x.br / nb : 1)));
    const say = !any ? `Start here. It takes about ${pl(mins, 'minute')} to read${ck.length ? `, with ${pl(ck.length, 'quick check')} along the way` : ''}.` : !started ? esc(K.strip(s.lede)) || `About ${pl(mins, 'minute')} to read.` : x.br < nb ? `You stopped at “${esc(K.strip(beatTitle(s, at) || s.beats.find(b => !K.beatRead(s, b)).title))}”. About ${pl(mins, 'minute')} left.` : `You’ve read it all. ${pl(ck.length - cd, 'check')} left to finish the section.`;
    return wrap(`${s.virtual ? esc(chWord(K.CH[s.ch])) : K.no(s) + ' in ' + esc(K.CH[s.ch].title || K.CH[s.ch].short)}`, esc(s.title), say, btn('#/read/' + s.id + (started && at && beatTitle(s, at) ? '/' + at : ''), !started ? 'Start reading' : nb && x.br === nb ? 'Finish the checks' : 'Continue reading') + (miss + weak && any ? gh('#/run/miss/20', pl(miss, 'mistake') + ' to review') : ''),
      `<dl class="trio">${nb ? `<div><dt>Read</dt><dd class="num">${x.br} of ${nb}</dd>${segbar(nb, x.br)}</div>` : ''}${ck.length ? `<div><dt>Checked</dt><dd class="num">${cd} of ${ck.length}</dd>${segbar(ck.length, cd)}</div>` : ''}${cards.length ? `<div><dt>Cards known</dt><dd class="num">${kd} of ${cards.length}</dd>${segbar(cards.length, kd)}</div>` : ''}</dl>`);
  }
  const quick = () => !K.QS.length ? '' : `<button type="button" class="quick" data-a="go" data-v="#/run/smart/5">${I('timer')}<span><b>Quick 5</b><span>when you only have a few minutes</span></span>${AR}</button>`;

  function pacePanel() {
    const e = K.exam(), pc = K.pace(), D = pc.D, past = D != null && D < 0, edit = `<button class="ic" data-a="settings" data-v="exam" aria-label="Change exam date and daily goal">${I('pencil-simple')}</button>`;
    const form = (t, l) => `<form data-f="exam"><label for="exd">${l}</label><input type="date" id="exd" min="${K.dkey(Date.now())}" required><div class="rowb"><button class="btn">Set date</button><button type="button" class="btn bare" data-a="noexam">${t}</button></div></form>`;
    if (past) return `<section class="pace" aria-labelledby="pcT"><h2 id="pcT" class="hi">${I('calendar-x', 'warm')}${esc(e.label)} was ${D === -1 ? 'yesterday' : D > -45 ? pl(-D, 'day') + ' ago' : 'on ' + fdate(e.date, { day: 'numeric', month: 'long' })}</h2><p class="say">${K.any() ? 'Your progress is all still here. Set the next date and the daily pace is worked out again from what is left.' : 'Set the date of your next exam and the app works out a daily pace.'}</p>${form('Study without a date', 'Next exam')}</section>`;
    const H = K.hist(), seenAny = Object.keys(H).length, goalL = pc.goal;
    if (!seenAny && D == null && !pc.off) return `<section class="pace" aria-labelledby="pcT"><h2 id="pcT" class="hi">${I('target', 'warm')}Set a pace you can keep</h2><p class="say">You can change this at any time.</p><div class="picker" role="group" aria-label="Daily goal">${[['light', 10, 'Light', 'about 10 minutes'], ['auto', 15, 'Automatic', 'about 15 minutes'], ['sprint', 35, 'Medium', 'about 40 minutes']].filter(x => x[0] !== 'sprint' || bigEnough()).map(([k, n, a, b]) => `<button type="button" data-a="goal" data-v="${k}" aria-pressed="${core.Pace.goal().mode === k}"><b>${n} a day</b><span>${a}, ${b}</span></button>`).join('')}</div><button class="lnk" data-a="settings" data-v="exam">Add an exam date ${AR}</button></section>`;
    const T = Date.now(), bars = [], P7 = 7, vals = Array.from({ length: P7 }, (_, i) => H[K.dkey(K.addDays(T, i - P7))] || 0);
    const top = Math.max(goalL * 1.18, ...vals.map(v => v * 1.05), pc.today * 1.05, 5), h = v => Math.max(0, Math.min(100, v / top * 100)).toFixed(1) + '%'; let n = 0;
    if (seenAny) vals.forEach((v, i) => bars.push(`<i class="bar ${v && v >= goalL ? 'hit' : ''}" style="--h:${h(v)};--n:${n++}" title="${fdate(K.addDays(T, i - P7))}: ${pl(v, 'question')}"></i>`));
    bars.push(`<i class="bar now" style="--h:${h(Math.max(goalL, pc.today))};--f:${Math.min(100, pc.today / Math.max(goalL, pc.today, 1) * 100)}%;--n:${n++}" title="Today: ${pc.today} of ${goalL}"></i>`);
    const ahead = D == null || pc.off ? 0 : Math.max(0, D - 1), show = Math.min(ahead, 30);
    for (let i = 1; i <= show; i++) { const real = ahead > show && i > show - pc.spare ? ahead - (show - i) : i; const rev = real > pc.run || real > ahead - pc.spare; bars.push(`<i class="bar ${rev ? 'rev' : 'plan'}" style="--h:${rev ? '3px' : h(goalL)};--n:${n++}" title="${fdate(K.addDays(T, real))}: ${rev ? 'free' : goalL + ' planned'}"></i>`); }
    if (D > 1 && !pc.off) bars.push(`<span class="bar exam" style="--n:${n}">${I('graduation-cap')}</span>`);
    const quiet = pc.off || D === 0 || D === 1, low = goalL / top < .3, line = quiet ? '' : `<div class="goal ${low ? 'low' : ''}" style="bottom:${h(goalL)}"><span class="num">goal ${goalL}</span></div>`;
    const pp = K.pool().some(q => !K.so(q)) ? ', past papers included' : '';
    let say = ''; const lastDay = D > 1 ? fdate(K.addDays(T, D - 2), { weekday: 'long', day: 'numeric', month: 'long' }) : '';
    const lastly = D > 1 && pc.end < K.addDays(T, D - 2) ? fdate(pc.end, { weekday: 'long', day: 'numeric', month: 'long' }) : '';
    const undone = K.inSet('new').length;
    if (D === 0) say = K.any() ? 'After the warm-up, you’re done. Good luck.' : 'A quick skim, and you’re done. Good luck.';
    else if (D === 1) say = (K.inSet('miss').length ? 'Tonight is only for mistakes.' : 'Nothing has to be done tonight.') + (pc.left ? ' Anything you haven’t seen can wait.' : '');
    else if (!undone && pc.left) say = `You’ve answered everything. ${pl(pc.left, 'question')} you missed ${pc.left === 1 ? 'is' : 'are'} worth another try. <a href="#/run/miss/20">Try ${pc.left === 1 ? 'it' : 'them'} again</a>`;
    else if (pc.off) say = pc.left ? `No daily goal. ${pl(pc.left, 'question')} still to learn${pp}.` : 'You’ve answered everything on this exam.';
    else if (!pc.left) say = 'You’ve answered everything on this exam. From here it’s review.';
    else if (D != null && pc.auto) say = pc.goal > 100 ? `Each day starts with what helps most: your mistakes, then the sections you know least.` : lastly ? `<b>${goalL} a day</b> finishes everything by ${lastly}. The days after that are free for review.` : `<b>${goalL} a day</b> finishes everything by ${lastDay}, with the day before the exam free.`;
    else if (D != null) say = pc.tight ? `At ${goalL} a day you’ll get through about ${nf(pc.reach)} of ${nf(pc.left)}. Each set starts with what you know least.` : `At ${goalL} a day you finish on ${fdate(pc.end, { weekday: 'long', day: 'numeric', month: 'long' })}.`;
    else say = pc.left ? `${pl(pc.left, 'question')} still to learn${pp}. At ${goalL} a day that is ${pl(pc.days, 'day')}.` : 'You’ve answered everything. From here it’s review.';
    const note = '';
    const title = D == null ? 'Your week' : D === 0 ? 'Today' : D === 1 ? 'Tonight' : `${D} days to ${esc(/^(the|my) /i.test(e.label) ? e.label : e.label.replace(/ exam$/i, ''))}`;
    return `<section class="pace" aria-labelledby="pcT"><header><div><h2 id="pcT" class="hi">${I('calendar-blank', 'warm')}${title}</h2>${e ? `<p class="d">${D === 0 || D === 1 ? esc(e.label) + ', ' : ''}${fdate(e.date, { weekday: 'long', day: 'numeric', month: 'long' })}${e.time ? ' · ' + esc(e.time) : ''}</p>` : ''}</div>${edit}</header>
      <p class="today"><b class="num">${pc.today}</b><span>${quiet || !pc.left ? 'answered today' : pc.today >= goalL ? (D === 0 ? 'answered today' : `today, goal of ${goalL} met`) : `of ${goalL} ${D === 1 ? 'questions tonight' : 'questions today'}`}</span></p>
      ${pc.off && D !== 0 && D !== 1 && vals.filter(Boolean).length < 2 ? `<div class="wk" role="img" aria-label="Questions answered on each of the last 7 days: ${vals.slice(1).concat(pc.today).join(', ')}">${vals.slice(1).concat(pc.today).map((v, i) => `<span class="${v ? 'on' : ''}"><b class="num">${v || '·'}</b>${i === 6 ? 'Today' : fdate(K.addDays(T, i - 6), { weekday: 'short' })}</span>`).join('')}</div>` : quiet && vals.filter(Boolean).length < 2 || D === 0 || D === 1 ? '' : `<div class="plot" role="img" aria-label="${seenAny ? 'Questions answered on each of the last 7 days: ' + vals.join(', ') + '. ' : ''}Today ${pc.today}.${pc.off ? '' : ` Goal ${goalL} a day.`}">${line}${bars.join('')}</div>
      <div class="axis" aria-hidden="true"><span>${seenAny ? fdate(K.addDays(T, -P7), { day: 'numeric', month: 'short' }) : 'Today'}</span>${ahead > show ? `<span>${ahead - show} days not drawn</span>` : ''}<span>${D > 0 && !pc.off ? fdate(e.date, { day: 'numeric', month: 'short' }) : seenAny ? 'Today' : ''}</span></div>`}
      ${note || (say ? `<p class="say">${say}</p>` : '')}${D == null ? `<button class="lnk" data-a="settings" data-v="exam">Add an exam date ${AR}</button>` : ''}</section>`;
  }
  const cw = () => { const w = String(C.chapterWord || ''); return w.length >= 4 ? w : 'Chapter'; }, chWord = c => cw() + ' ' + c.n;
  const restN = () => C.chapters.length - K.chOn().length;
  const restLine = () => restN() ? `<p class="rest">${pl(restN(), cw().toLowerCase())} not on this exam. <button type="button" class="lnk" data-a="settings" data-v="scope">Change</button></p>` : '';
  function mapPanel() {
    const cur = K.current(); let n = 0;
    return `<section class="cmap" aria-labelledby="mpT"><header><h2 id="mpT" class="hi">${I('stack', 'warm')}Where you stand</h2><div class="legend">${[['solid', 'so', 'Solid'], ['going', 'go', 'Started'], ['weak', 'we', 'Needs work'], ['new', '', 'Not seen']].filter(l => K.mine().some(s => K.secStat(s).st === l[0])).map(l => `<span><i class="${l[1]}"></i>${l[2]}</span>`).join('')}</div></header>
      ${K.chOn().map(c => { const ss = K.SECS.filter(s => s.ch === c.id), off = false; if (!ss.length) return ''; const t = ss.reduce((a, s) => { const x = K.secStat(s); return [a[0] + x.done, a[1] + x.n]; }, [0, 0]);
      return `<div class="crow ${off ? 'off' : ''}"><p class="cn"><i>${esc(c.n)}</i><span>${esc(c.short || c.title)}</span></p><div class="cells">${ss.map(s => { const x = K.secStat(s); return `<a class="cell ${x.st} ${cur === s ? 'here' : ''}" href="#/read/${s.id}" data-sec="${s.id}" style="--w:${Math.max(6, Math.sqrt(x.n) * 4).toFixed(1)};--p:${x.n ? Math.max(x.done ? 6 : 0, pct(x.done / x.n)) : x.br ? 100 : 0}%;--n:${n++}" aria-label="${K.no(s)} ${esc(K.strip(s.title))}, ${K.STAT[x.st].toLowerCase()}, ${x.done} of ${x.n} questions answered"><span aria-hidden="true">${K.no(s)}</span></a>`; }).join('')}</div><span class="pc num">${off ? 'Not on exam' : t[0] ? pct(t[0] / t[1]) + '% seen' : 'Not started'}</span></div>`; }).join('')}${restLine()}</section>`;
  }
  const names = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1];
  function colophon() { const c = C.credits; if (!c && C.attribution === false) return ''; const l = c && c.lecturer, w = c && c.contributors || []; return `<footer class="colophon"><p>${l ? 'From ' + esc(l.name) + '’s lectures' : ''}${w.length ? (l ? ', with notes by ' : 'Notes by ') + esc(names(w.map(x => x.name))) : ''}${l || w.length ? '.' : ''}</p>${C.attribution === false ? '' : `<a class="lnk" href="https://github.com/ananas-wonders/revision-kit" target="_blank" rel="noopener">Built with Revision Kit ${AR}</a>`}</footer>`; }
  VIEWS.home = () => { main.innerHTML = `<div class="page st">${issues()}${notice()}${resumeBar()}<div class="sheet home1">${hero()}${pacePanel()}</div>${[0, 1].includes(K.pace().D) ? lastLook() : mapPanel()}${colophon()}</div>`; };
  /* no targets this late: three traps to keep in mind, from what the student got wrong first */
  const lastLook = () => { const wrong = new Set(K.inSet('miss').map(q => K.so(q))), l = K.cardsOn().filter(c => c.kind === 'trap').sort((a, b) => wrong.has(b.sec) - wrong.has(a.sec)).slice(0, 3); return l.length ? `<section class="last"><h2 class="hi">${I('lightbulb', 'warm')}Worth one last look</h2><div class="ideas traps">${l.map(c => `<article><header><span class="kd">Trap</span>${secLink(c.sec)}</header><h3>${c.front}</h3><p>${c.back}</p></article>`).join('')}</div></section>` : ''; };
  const issues = () => { const l = window.REVISION.issues || []; return l.length && C.showIssues !== false ? `<div class="resume bad" role="alert"><span><b>${pl(l.length, 'content problem')}.</b> ${esc(l.slice(0, 3).join('. '))}</span></div>` : ''; };
  /* one quiet line, never two: an in-app browser that may lose progress, or an offer to install once the app is in use */
  function notice() {
    const st = core.Install.state();
    if (st.kind === 'inapp' && !U().inappOk) return `<div class="resume" id="note"><span><b>This in-app browser may forget your progress.</b> Open the page in Safari or Chrome to keep it.</span><span class="nb"><button class="btn" data-a="nlink">Copy link</button><button class="btn bare" data-a="nok">Got it</button></span></div>`;
    if (st.eligible && !(U().mock && !U().mock.done)) return `<div class="resume plain" id="note"><span><b>Keep this app on your home screen.</b> It opens full screen, works offline and keeps your progress safer.</span><span class="nb"><button class="btn" data-a="${st.captured ? 'install' : 'settings'}" data-v="about">${st.captured ? 'Install' : 'Show me how'}</button><button class="btn bare" data-a="nlater">Not now</button></span></div>`;
    return '';
  }
  const mName = m => m.label || 'Timed mock';
  function resumeBar() { const m = U().mock; if (m && !m.done) { const left = core.Mock.left(); return `<div class="resume"><span><b>${esc(mName(m))}</b> is still open. ${m.dur ? (left > 0 ? 'The clock is running.' : 'Time is up.') : 'It has no time limit.'}</span><button class="btn" data-a="go" data-v="#/mock">${m.dur && left <= 0 ? 'See the result' : 'Go back to it'}</button></div>`; } return ''; }

  /* hover card for map cells */
  const hideTip = () => { const t = $('#mtip'); if (t) t.classList.remove('on'); };
  function showTip(e) { if (!main) return; const tipEl = $('#mtip'), c = e.target.closest && e.target.closest('.cell'); if (!c) { hideTip(); return; } const s = K.SEC[c.dataset.sec], x = K.secStat(s); tipEl.innerHTML = `<b>${K.no(s)} ${esc(s.title)}</b><span>${K.STAT[x.st]}. ${x.done ? `${x.done} of ${x.n} answered, ${pct(x.acc)}% right` : pl(x.n, 'question')}</span>`; const r = c.getBoundingClientRect(), w = tipEl.offsetWidth; tipEl.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px'; const above = r.top - tipEl.offsetHeight - 10; tipEl.style.top = (above > 8 ? above : r.bottom + 10) + 'px'; tipEl.classList.add('on'); }
  document.addEventListener('mouseover', showTip); document.addEventListener('focusin', showTip); addEventListener('scroll', hideTip, { passive: true });

  /* ───────── sections ───────── */
  const stt = (x, words) => `<span class="stt ${x.st}">${x.st === 'new' ? '<i class="o"></i>' : I({ solid: 'check-circle', weak: 'warning', going: 'circle-half' }[x.st])}${words ? K.STAT[x.st] : `<span class="sr">${K.STAT[x.st]}</span>`}</span>`;
  let secF = 'all';
  let restOpen = false;
  VIEWS.sections = () => {
    const cur = K.current(), all = K.mine(), cnt = k => all.filter(s => k === 'all' || (k === 'open' ? ['new', 'going'].includes(K.secStat(s).st) : K.secStat(s).st === k)).length;
    if (secF !== 'all' && !cnt(secF)) secF = 'all';
    const list = all.filter(s => secF === 'all' || (secF === 'open' ? ['new', 'going'].includes(K.secStat(s).st) : K.secStat(s).st === secF));
    const tabs = [['all', 'All', all.length], ['open', 'To do', cnt('open')], ['weak', 'Needs work', cnt('weak')], ['solid', 'Solid', cnt('solid')]].filter(t => t[0] === 'all' || t[2]);
    const ledger = (chs, list, all) => `<div class="sheet led st">${chs.map(c => { const ss = list.filter(s => s.ch === c.id); if (!ss.length) return ''; const cs = all.filter(s => s.ch === c.id), t = cs.reduce((a, s) => { const x = K.secStat(s); return [a[0] + x.done, a[1] + x.n]; }, [0, 0]);
      return `<div class="chap"><div class="stick"><p class="cw">${esc(chWord(c))}</p><h2>${esc(c.title)}</h2><p class="meta num">${nf(t[0])} of ${nf(t[1])} questions seen</p><div class="meter" style="--p:${t[1] ? pct(t[0] / t[1]) : 0}%"><i></i></div></div></div>
        <div class="rows">${ss.map(s => { const x = K.secStat(s); return `<a class="srow ${cur === s ? 'here' : ''}" href="#/read/${s.id}" style="color:inherit;text-decoration:none"><span class="no num">${K.no(s)}</span><span class="nm">${esc(s.title)}</span>${stt(x, 1)}<span class="wtw" aria-hidden="true"><span class="wt ${x.st}" style="display:block;--w:100%;--p:${x.n ? pct(x.done / x.n) : 0}%"><i></i></span></span><span class="ct num">${x.n ? `${x.done} of ${x.n}` : 'Read only'}</span></a>`; }).join('')}</div>`; }).join('')}</div>`;
    main.innerHTML = `<div class="page">${head('Sections', { right: tabs.length > 2 ? seg('secf', 'secf', tabs, secF, { label: 'Show', cls: 'scr' }) : '' })}
      ${ledger(K.chOn(), list, all)}${restN() ? `<details class="restd" ${restOpen ? 'open' : ''}><summary><span><b>Not on this exam</b><span class="num">${pl(restN(), cw().toLowerCase())}, ${pl(K.others().length, 'section')}</span></span></summary>${ledger(C.chapters.filter(c => !K.inScope(c.id)), K.others(), K.others())}<p class="rest">You can still read these. <button type="button" class="lnk" data-a="settings" data-v="scope">Put them back on the exam</button></p></details>` : ''}</div>`;
  };

  /* ───────── reading ───────── */
  let RD = null;
  function tocSync() {
    const t = $('#toc'), on = R.view === 'read', wide = innerWidth >= 1080; if (!on) { t.classList.remove('on'); body.classList.remove('toc-on'); $('#tscrim').classList.remove('on'); return; }
    const cur = R.a[0], tocCh = c => `<li class="ct">${esc(c.n)}. ${esc(c.short || c.title)}</li>` + K.SECS.filter(s => s.ch === c.id).map(s => `<li><button type="button" data-a="go" data-v="#/read/${s.id}" ${s.id === cur ? 'aria-current="page"' : ''}><span class="no num">${K.no(s)}</span><span>${esc(s.title)}</span>${stt(K.secStat(s))}</button></li>`).join(''); t.innerHTML = `<header><span>Contents</span><button class="ic" data-a="toc" aria-label="Hide contents">${I('sidebar-simple')}</button></header><div class="tocs"><ol>${K.chOn().map(tocCh).join('')}</ol>${restN() ? `<details class="restd" ${K.inScope((K.findSec(cur) || {}).ch) ? '' : 'open'}><summary><span><b>Not on this exam</b></span></summary><ol>${C.chapters.filter(c => !K.inScope(c.id)).map(tocCh).join('')}</ol></details>` : ''}</div>`;
    setToc(wide && U().toc !== false, true); const a = $('[aria-current]', t); if (a) { const o = $('.tocs', t); o.scrollTop = a.offsetTop - o.clientHeight / 2; }
  }
  function setToc(on, quiet) { const wide = innerWidth >= 1080; $('#toc').classList.toggle('on', on); $('#toc').inert = !on; body.classList.toggle('toc-on', on && wide); $('#tscrim').classList.toggle('on', on && !wide); if (wide && !quiet) { U().toc = on; save(); } const b = $('.rtop [data-a=toc]'); if (b) { b.setAttribute('aria-expanded', on); b.hidden = on && wide; } if (!quiet && on) { const c = $('#toc [aria-current]'); if (c) c.focus({ preventScroll: true }); } }
  VIEWS.read = (id, beat) => {
    const s = K.findSec(id); if (!s) { main.innerHTML = `<div class="page"><div class="empty"><h2>That section isn’t in this course</h2><p>It may have been renamed or merged when the notes were updated.</p><div class="acts"><a class="btn pri" href="#/sections">See all sections</a></div></div></div>`; return; }
    { const u = U(); if (!K.inScope(s.ch) && !u.off) u.off = []; u.lastSec = s.id; K.touch(); } const run = K.inScope(s.ch) ? K.mine() : K.SECS, i = run.indexOf(s), html = K.noteFor(s.id), cards = K.cBySec[s.id] || [], n = (K.qBySec[s.id] || []).length;
    main.innerHTML = `<div class="rd"><div class="rtop"><button class="ic" data-a="toc" aria-label="Show contents" aria-expanded="false" aria-controls="toc">${I('sidebar-simple')}</button><p class="nm"><span class="num">${K.no(s)}</span> ${esc(s.title)}</p><span class="left"></span>
        ${i ? `<a class="ic" href="#/read/${run[i - 1].id}" aria-label="Previous section, ${esc(run[i - 1].title)}">${I('caret-left', 'plain')}</a>` : ''}${run[i + 1] ? `<a class="ic" href="#/read/${run[i + 1].id}" aria-label="Next section, ${esc(run[i + 1].title)}">${I('caret-right', 'plain')}</a>` : ''}<i class="prog"></i></div>
      <article class="art"><p class="sub num">${K.no(s)}</p><h1 tabindex="-1">${s.title}</h1><div class="notes">${html || `<p class="lede">${s.lede || ''}</p><div class="empty"><h2>No notes for this section yet</h2><p>${n ? 'You can still practise its questions.' : 'Nothing has been added here so far.'}</p></div>`}</div>
        ${cards.length ? `<section class="inkeep"><h2>${I('cards', 'warm')}Cards to keep<span class="n"></span></h2><div class="deck" data-deck="keep"></div></section>` : ''}<section class="endz" id="endz"></section></article>
      <aside class="side"><section class="onpage" ${s.beats.length ? '' : 'hidden'}><h2>${I('list-bullets', 'warm')}On this page<span class="n num"></span></h2><ol>${s.beats.map(b => `<li data-b="${b.id}"><a href="#/read/${s.id}/${b.id}" data-a="beat" data-v="${b.id}">${esc(K.strip(b.title))}</a></li>`).join('')}</ol></section>${cards.length ? `<section><h2>${I('cards', 'warm')}Cards to keep<span class="n"></span></h2><div class="deck" data-deck="keep"></div></section>` : ''}</aside></div>`;
    RD = { s, beats: s.beats.map(b => document.getElementById(b.id)).filter(Boolean) };
    $$('.qcheck', main).forEach(e => { const q = K.Q[e.dataset.q], c = 'c:' + q.id; e.className = 'q'; e.dataset.ctx = c; if (!X[c]) X[c] = { q, r: {}, mode: 'check' }; paintQ(c); });
    if (core.Figs && core.Figs.decorate) { try { core.Figs.decorate($('.notes', main)); } catch (e) {} } $$('.fig-exp', main).forEach(b => b.remove());
    dress(main);
    zooms();
    if (cards.length) deck('keep', cards.map(c => c.id)); endPanel(); readScroll(true);
    if (beat && document.getElementById(beat)) { const el = document.getElementById(beat); requestAnimationFrame(() => { scrollTo(0, el.getBoundingClientRect().top + scrollY - 88); el.classList.add('flash'); }); return true; }
  };
  function zooms() { $$('figure.fig', main).forEach(f => { const b = document.createElement('button'); b.className = 'ic zoom'; b.dataset.a = 'zoom'; b.setAttribute('aria-label', 'Enlarge figure'); b.innerHTML = I('arrows-out-simple', 'plain'); f.append(b); }); }
  function dress(r) { $$('.callout>.lbl', r).forEach(l => { if (!$('svg', l)) l.insertAdjacentHTML('afterbegin', I(l.parentNode.matches('.trap') ? 'warning' : l.parentNode.matches('.tip') ? 'lightbulb' : 'info')); }); }
  function readScroll(first) {
    if (R.view !== 'read' || !RD) return; const { s, beats } = RD, end = $('#endz'); if (!end) return;
    const y = scrollY, H = innerHeight, h1 = $('.art>h1'); $('.rtop').classList.toggle('past', h1.getBoundingClientRect().bottom < 56);
    const top = $('.notes').getBoundingClientRect().top + y, bot = end.getBoundingClientRect().top + y, p = Math.max(0, Math.min(1, (y + H * .7 - top) / (bot - top))); $('.rtop .prog').style.setProperty('--p', p);
    let at = beats[0], ch = false; beats.forEach((b, i) => { const t = b.getBoundingClientRect().top; if (t < H * .35) at = b; const e = (beats[i + 1] || end).getBoundingClientRect().top; if (!first && e < H * .8 && !K.beatRead(s, b)) { K.readBeat(s, b.id); ch = true; } });
    if (!beats.length && !first && p >= .98 && !K.wasRead(s)) { K.markSeen(s); ch = true; }
    if (at && !first) { const u = U(); u.pos = u.pos || {}; if (u.pos[s.id] !== at.id) { u.pos[s.id] = at.id; save(); } }
    if (ch) endPanel();
    $$('.onpage li').forEach(l => { l.classList.toggle('rd1', K.beatRead(s, { id: l.dataset.b })); l.classList.toggle('at', at && l.dataset.b === at.id); }); const n = $('.onpage .n'); if (n) n.textContent = K.beatsRead(s) + ' of ' + s.beats.length;
    const mins = Math.ceil((s.minutes || s.beats.length * 2 || 8) * (1 - p)); $('.rtop .left').textContent = p >= .98 ? '' : pl(Math.max(1, mins), 'min', 'min') + ' left';
  }
  let rq; addEventListener('scroll', () => { if (!rq) rq = requestAnimationFrame(() => { rq = 0; readScroll(); }); }, { passive: true });
  function endPanel() {
    const e = $('#endz'); if (!e || !RD) return; const s = RD.s, ck = K.checksOf(s), left = ck.length - K.checksDone(s), x = K.secStat(s), run = K.inScope(s.ch) ? K.mine() : K.SECS, nx = run[run.indexOf(s) + 1], ready = !left && K.wasRead(s), n = x.n, un = s.beats.length ? s.beats.length - x.br : 0;
    e.innerHTML = `<div class="t"><h2>${ready ? 'Section done' : 'Before you move on'}</h2><p>${ready ? (x.st === 'weak' ? `You’re at ${pct(x.acc)}% here. A short set now would fix that.` : x.done < x.n ? `${pl(x.n - x.done, 'question')} here you haven’t tried yet.` : 'You’ve also answered every question in it.') : [un ? pl(un, 'part') + ' to read' : '', left ? pl(left, 'check') + ' to answer' : ''].filter(Boolean).join(' and ') + (un || left ? '.' : 'Read to the end to finish it.')}</p><div class="row">${nx ? `<a class="btn ${ready && x.st !== 'weak' ? 'pri' : ''}" href="#/read/${nx.id}">Next: ${esc(K.strip(nx.title))}${AR}</a>` : !K.QS.length ? '' : `<a class="btn ${ready ? 'pri' : ''}" href="#/practise">That was the last section. Practise${AR}</a>`}${n ? `<a class="btn ${ready && x.st === 'weak' && nx ? 'pri' : ''}" href="#/run/sec-${s.id}/${Math.min(20, n)}">Practise ${n > 20 ? '20 of ' + n : 'all ' + n}</a>` : ''}${left && !ready ? `<button class="btn bare" data-a="nextcheck">Go to the next check</button>` : ''}</div></div>`;
  }

  /* ───────── cards ───────── */
  const DK = {}, KIND = Object.assign({ term: 'Term', trap: 'Trap', rule: 'Rule', formula: 'Formula', compare: 'Compare', example: 'Example' }, C.cardKinds || {});
  function deck(k, ids) { const first = ids.findIndex(id => !K.cardOK(id)); DK[k] = { ids, i: Math.max(0, first), flip: false, sess: {}, all: first < 0 }; paintDeck(k); }
  function paintDeck(k, dir) {
    const d = DK[k], known = d.ids.filter(id => K.cardOK(id)).length;
    $$(`[data-deck="${k}"]`).forEach(el => {
      const n = el.previousElementSibling && $('.n', el.previousElementSibling); if (n) n.textContent = `${known} of ${d.ids.length} known`;
      if (d.all || d.i >= d.ids.length) { const again = d.ids.filter(id => !K.cardOK(id)).length; el.innerHTML = `<div class="deckend"><b>${again ? pl(again, 'card') + ' to see again' : 'You know all ' + d.ids.length}</b><p>${again ? 'They come back until you know them.' : 'Go through them once more before the exam.'}</p><button class="btn" data-a="dagain" data-k="${k}">${again ? 'Go again' : 'Go through them again'}</button></div>`; return; }
      const c = K.CARD[d.ids[d.i]], r = P().cards[c.id];
      el.innerHTML = `<button type="button" class="flip" data-a="flip" data-k="${k}" aria-pressed="false"><span class="fi"><span class="face"><span class="k"><span>${KIND[c.kind] || 'Card'}</span>${c.sec && k !== 'keep' ? `<span class="num">${K.no(c.sec)}</span>` : ''}</span><span class="x1">${c.front}</span><span class="k tp">Tap to turn over</span></span><span class="face bk" aria-hidden="true"><span class="k"><span>${esc(K.strip(c.front))}</span></span><span class="x1">${c.kind === 'formula' && looksMath(c.back) ? math(c.back) : c.back}</span></span></span></button>
        <div class="rate"><button class="btn turn" data-a="turn" data-k="${k}">Turn it over</button><button class="btn" data-a="rate" data-k="${k}" data-v="0">Not yet</button><button class="btn" data-a="rate" data-k="${k}" data-v="1">Knew it</button></div>
        <div class="dnav"><button class="ic" data-a="dstep" data-k="${k}" data-v="-1" aria-label="Previous card" ${d.i ? '' : 'disabled style="visibility:hidden"'}>${I('caret-left', 'plain')}</button><span class="num">${d.i + 1} of ${d.ids.length}${r && r.t ? (r.k ? ', known' : ', not yet') : ''}</span><button class="ic" data-a="dstep" data-k="${k}" data-v="1" aria-label="Next card">${I('caret-right', 'plain')}</button></div>`;
      if (dir && !calm()) $('.flip', el).animate([{ opacity: 0, transform: `translateX(${dir * 26}px)` }, { opacity: 1, transform: 'none' }], { duration: 320, easing: 'cubic-bezier(.22,1,.36,1)' });
    });
  }
  document.addEventListener('pointermove', e => { const f = e.pointerType === 'mouse' && e.target.closest && e.target.closest('.flip'); $$('.flip.lean').forEach(x => { if (x !== f) { x.classList.remove('lean'); x.style.removeProperty('--rx'); x.style.removeProperty('--ry'); } }); if (!f || calm() || f.getAttribute('aria-pressed') === 'true') return; const r = f.getBoundingClientRect(); f.classList.add('lean'); f.style.setProperty('--ry', ((e.clientX - r.left) / r.width - .5) * 9 + 'deg'); f.style.setProperty('--rx', (.5 - (e.clientY - r.top) / r.height) * 7 + 'deg'); });
  let cardF = 'todo', cardCh = '';
  VIEWS.cards = () => {
    if (!has.cards) return go('#/practise');
    const all = K.CARDS.filter(c => K.inScope(c.ch) && (!cardCh || c.ch === cardCh)), todo = all.filter(c => !K.cardOK(c.id)), list = cardF === 'todo' ? todo : all;
    main.innerHTML = `<div class="page">${head('Flashcards')}<div class="bar2">${seg('cardf', 'cardf', [['todo', 'Still learning', todo.length], ['all', 'All', all.length]], cardF, { label: 'Which cards' })}${chSelect(cardCh, 'cardch')}</div>${list.length ? `<div class="big"><div class="deck" data-deck="cards"></div><p class="keys"><span><kbd>Space</kbd>turn over</span><span><kbd>1</kbd>not yet</span><span><kbd>2</kbd>knew it</span></p></div>` : `<div class="empty"><h2>${all.length ? 'You know every card here' : 'No cards in this chapter'}</h2><p>${all.length ? 'Switch to All to go through them again.' : 'Choose another chapter.'}</p></div>`}</div>`;
    if (list.length) { deck('cards', list.map(c => c.id)); if (cardF === 'all') { DK.cards.i = 0; DK.cards.all = false; paintDeck('cards'); } }
  };
  const chSelect = (v, id) => K.chOn().length > 1 ? `<select data-s="${id}" aria-label="Chapter"><option value="">All ${esc(cw().toLowerCase())}s</option>${K.chOn().map(c => `<option value="${c.id}" ${c.id === v ? 'selected' : ''}>${esc(c.n)}. ${esc(c.short || c.title)}</option>`).join('')}</select>` : '';

  /* ───────── questions ───────── */
  const X = {}; const L = 'ABCDEFGHIJ', nth = n => n + (n % 100 > 10 && n % 100 < 14 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
  function exhibit(q) { return [].concat(q.ex || []).map(k => (C.exhibits || {})[k]).filter(Boolean).map(e => `<div class="exh"><h3>${esc(e.label || 'Exhibit')}</h3>${e.html ? K.clean(e.html) : ''}${e.img ? `<img src="course/figures/${esc(e.img)}" alt="${esc(e.alt || e.label || 'Exhibit')}" loading="lazy">` : ''}</div>`).join(''); }
  const srcLine = q => { const f = q.ref, o = K.SRC[q.origin]; if (o && o.id === 'ai') return 'Written by AI' + (f && f.page ? ` from ${f.file ? esc(String(f.file).split('/').pop().replace(/\.\w+$/, '')) : 'the course material'}, page ${esc(f.page)}` : ''); return `${o && o.id === 'ai' ? 'AI-written question' : o ? esc(o.label) : ''}${f ? `${o ? ', ' : ''}${f.item ? esc(f.item) : ''}${f.page ? (f.item ? ', ' : '') + 'page ' + esc(f.page) : ''}` : ''}`; };
  function qHTML(ctx) {
    const { q, r, mode } = X[ctx], done = r.done, show = done && mode !== 'mock', a = r.a, long = K.strip(q.stem).length > 210, t = q.type, inline = mode === 'check' && !ctx.startsWith('p:');
    let h = `${inline ? exhibit(q) : ''}<div class="hd"><b class="hi">${inline ? I('question', 'warm') : ''}${inline ? 'Check' : ctx.startsWith('p:') ? 'Written answer' : K.TYPE[t]}</b>${inline && t !== 'mcq' ? `<span>${K.TYPE[t]}</span>` : ''}${!inline && K.so(q) && mode !== 'mock' && !ctx.startsWith('p:') ? `<a class="lnk" style="min-height:0;font-weight:500" href="#/read/${K.so(q)}">${K.no(K.so(q))} ${K.SEC[K.so(q)].title}</a>` : ''}${q.minutes ? `<span>about ${q.minutes} min</span>` : ''}${inline && !done && K.rec(q.id) ? `<span class="was">${I(K.rec(q.id).r === 1 ? 'check-circle' : 'circle-half')}Answered before</span>` : ''}</div>`;
    const stem = t === 'cloze' ? q.stem.replace(/\{\{(\d+)\}\}/g, (_, n) => { const i = n - 1, v = (a || [])[i] || '', ok = show && K.clozeOK(q, i, v), ans = [].concat(q.a[i] || [''])[0]; return `<span class="gap ${show ? ok ? 'ok' : 'no' : ''}"><input type="text" data-i="${i}" data-k="g${i}" value="${esc(v)}" aria-label="Gap ${n}" autocomplete="off" autocapitalize="off" spellcheck="false" style="--c:${Math.max(7, Math.min(22, ans.length + 2))}" ${done ? 'disabled' : ''}>${show && !ok ? `<wbr><b class="m ok">${esc(ans)}</b>` : ''}</span>`; }).replace(/(<span class="gap(?:(?!<\/span>)[\s\S])*<\/span>)([,;:.!?)]+)/g, '<span class="nb1">$1$2</span>') : q.stem;
    h += `<div class="stem ${long ? 'long' : ''}" id="st-${ctx.replace(/\W/g, '_')}">${/<table/.test(stem) ? K.clean(stem) : stem}</div>`;
    if (t === 'mcq' || t === 'tf' || t === 'multi') {
      const o = t === 'tf' ? ['True', 'False'] : q.o, ord = core.optOrder(q) || o.map((_, i) => i), sel = i => t === 'multi' ? (a || []).includes(i) : a === i, right = i => t === 'multi' ? q.a.includes(i) : K.right(q) === i;
      h += `${t === 'multi' && !/select (all|every)/i.test(K.strip(q.stem)) ? '<p class="hint">Select all that apply.</p>' : ''}<div class="opts ${t}" role="${t === 'multi' ? 'group' : 'radiogroup'}" aria-labelledby="st-${ctx.replace(/\W/g, '_')}">${ord.map((i, pos) => { const x = o[i], s = sel(i), R1 = right(i), cls = show ? R1 ? 'ok' : s ? 'no' : '' : '', tag = show ? R1 ? (s ? 'Your answer' : t === 'multi' ? 'Missed' : 'Answer') : s ? 'Your answer' : '' : ''; return `<button type="button" class="opt ${cls}" role="${t === 'multi' ? 'checkbox' : 'radio'}" aria-checked="${s}" data-a="opt" data-v="${i}" data-k="o${pos}" ${done ? 'disabled' : ''}><span class="l">${show && (R1 || s) ? I(R1 ? 'check' : 'x', 'plain') : t === 'tf' ? 'TF'[i] : L[pos]}</span><span class="t">${x}</span><span class="tag">${tag}</span>${show && s && !R1 && q.ox && q.ox[i] ? `<span class="ox">${q.ox[i]}</span>` : ''}</button>`; }).join('')}</div>`;
    } else if (t === 'num') {
      h += `<div class="parts">${q.parts.map((p, i) => { const v = (a || [])[i] || '', ok = show && core.numOK(p, v), bad = r.bad && r.bad.includes(i), id = ctx.replace(/\W/g, '_') + '-' + i; return `<div class="part"><label for="${id}">${p.label || 'Answer'}</label><span class="fld ${p.unit ? cur(p.unit) ? 'hasc' : 'hasu' : ''} ${show ? ok ? 'ok' : 'no' : bad ? 'no' : ''}" style="--uc:${(cur(p.unit) ? cur(p.unit)[2] : p.unit || '').length};--cc:${cur(p.unit) ? cur(p.unit)[1].length : 0}"><input id="${id}" type="text" inputmode="text" data-i="${i}" data-k="n${i}" value="${esc(v)}" placeholder="${esc(p.ph || '')}" autocomplete="off" spellcheck="false" ${done ? 'disabled' : ''} ${bad ? 'aria-invalid="true"' : ''}>${p.unit ? cur(p.unit) ? `<span class="u c">${esc(cur(p.unit)[1])}</span>${cur(p.unit)[2] ? `<span class="u">${esc(cur(p.unit)[2])}</span>` : ''}` : `<span class="u" title="${esc(p.unit)}">${esc(p.unit)}</span>` : ''}</span>${show && !ok ? `<span class="m ok">${v.trim() ? '' : 'Left blank. '}Answer: ${withUnit(nf2(p.a), p.unit)}</span>` : bad ? '<span class="m bad">Type a number, such as 1,200 or −3.5 or 1/4.</span>' : ''}</div>`; }).join('')}</div>`;
    } else if (t === 'order') {
      const o0 = a || K.orderStart(q), o = show ? q.items.map((_, i) => i) : o0;
      if (show && o0.some((v, i) => v !== i)) h += '<p class="hint">The right order:</p>';
      h += `${done ? '' : '<p class="hint">Drag the rows, or use the arrows.</p>'}<ol class="ord">${o.map((v, i) => `<li data-id="${v}" class="${done ? 'fix' : ''} ${show ? o0[i] === v ? 'ok' : 'mvd' : ''}"><span class="p num">${i + 1}</span><span>${q.items[v]}</span>${done ? show && o0[i] !== v ? `<span class="m num">you put it ${nth(o0.indexOf(v) + 1)}</span>` : '' : `<span class="mv"><button class="ic" data-a="mv" data-v="-1" data-k="u${v}" aria-label="Move up: ${esc(K.strip(q.items[v]))}" ${i ? '' : 'aria-disabled="true" style="opacity:.3"'}>${I('arrow-up', 'plain')}</button><button class="ic" data-a="mv" data-v="1" data-k="d${v}" aria-label="Move down: ${esc(K.strip(q.items[v]))}" ${i < o.length - 1 ? '' : 'aria-disabled="true" style="opacity:.3"'}>${I('arrow-down', 'plain')}</button></span>`}</li>`).join('')}</ol>`;
    } else if (t === 'match') {
      const opts = K.matchOpts(q).filter((x, i, l) => l.findIndex(y => q.pairs[y][1] === q.pairs[x][1]) === i); h += `<div class="pairs">${q.pairs.map((p, i) => { const v = (a || [])[i], ok = show && v != null && v >= 0 && q.pairs[v][1] === p[1]; return `<div class="pair ${show ? ok ? 'ok' : 'no' : ''}"><span>${p[0]}</span><select data-i="${i}" data-k="m${i}" aria-label="Match for ${esc(K.strip(p[0]))}" ${done ? 'disabled' : ''}><option value="">Choose a match</option>${opts.map(x => `<option value="${x}" ${v != null && v >= 0 && q.pairs[v][1] === q.pairs[x][1] ? 'selected' : ''}>${esc(K.strip(q.pairs[x][1]))}</option>`).join('')}</select>${show && !ok ? `<span class="m ok">Answer: ${p[1]}</span>` : ''}</div>`; }).join('')}</div>`;
    } else if (K.written(q)) {
      h += `${q.plan && !done && mode !== 'mock' ? `<details class="try" style="margin-top:1rem"><summary>Show a plan</summary><div>${q.plan}</div></details>` : ''}<textarea data-i="w" data-k="w" aria-label="Your answer" placeholder="Write it as you would in the exam." ${done ? 'readonly' : ''}>${esc(a || '')}</textarea>`;
    }
    if (mode === 'mock') return h;
    if (!done && q.steps && q.steps.length && !K.written(q)) { const n = r.st || 0; h += `<div class="stepz">${n ? `<ol>${q.steps.slice(0, n).map(x => `<li>${x}</li>`).join('')}</ol>` : ''}${n < q.steps.length ? `<button type="button" class="lnk" data-a="step" data-k="stp">${I('lightbulb', 'warm')}${n ? 'Show the next step' : 'Show a step'}<span class="num quiet-t">${n} of ${q.steps.length}</span></button>` : ''}</div>`; }
    if (!done) h += `<div class="acts main"><button class="btn ${K.ready(q, r) ? 'pri' : ''}" data-a="check" data-k="chk" aria-disabled="${!K.ready(q, r) && !K.written(q)}">${K.written(q) ? (a && a.trim() ? 'Compare with the model' : 'Show the model answer') : 'Check'}</button>${K.written(q) ? '' : `<button class="guess" data-a="guess" data-k="gs" aria-pressed="${!!r.g}">${I('question')}I’m guessing</button>`}${mode === 'run' && RN.key !== 'one' ? `<span class="grow"></span><button class="btn bare" data-a="rnext" data-k="skip">Skip</button>` : ''}</div>`;
    return h + (done ? feedback(ctx) : '');
  }
  /* a sum never breaks in the middle: 60 − 30 = £30k */
  const tight = h => String(h).replace(/([\d%)]) ([−–+×÷=]) (?=[£$€]?[\d(])/g, '$1\u00a0$2\u00a0');
  /* £k belongs on both sides of the number, % right after it, hours after a space */
  const cur = u => /^\s*([£$€¥₹]|EGP\b)\s*(.*)$/.exec(u || '');
  const withUnit = (v, u) => { if (!u) return v; const m = cur(u); return m ? (/^[-−]/.test(v) ? '−' : '') + esc(m[1]) + (m[1].length > 1 ? ' ' : '') + String(v).replace(/^[-−]/, '') + (/^[a-z]{1,2}$/i.test(m[2]) ? '' : m[2] ? ' ' : '') + esc(m[2]) : v + (/^%/.test(u) ? '' : ' ') + esc(u); };
  const nf2 = n => typeof n === 'number' ? n.toLocaleString('en-GB', { maximumFractionDigits: 6 }) : esc(n);
  /* "2 of 3 right" says more than "not quite" */
  const tally = (q, r) => { const a = r.a || [], n = q.type === 'num' ? q.parts.filter((p, i) => core.numOK(p, a[i] || '')).length : q.type === 'cloze' ? q.a.filter((_, i) => K.clozeOK(q, i, a[i] || '')).length : q.type === 'match' ? q.pairs.filter((p, i) => a[i] != null && a[i] >= 0 && q.pairs[a[i]][1] === p[1]).length : 0, of = (q.parts || q.pairs || (q.type === 'cloze' ? q.a : [])).length; return n && of > 1 ? `${n} of ${of} right` : ''; };
  function feedback(ctx) {
    const { q, r, mode } = X[ctx], w = K.written(q), res = r.res, b = q.beat && K.so(q) && K.SEC[K.so(q)].beats.find(x => x.id === q.beat);
    const next = mode === 'run' ? `<button class="btn ${w && res == null ? '' : 'pri'}" data-a="rnext" data-k="nx">${RN && RN.key === 'one' ? 'Done' : RN && RN.at >= RN.ids.length - 1 ? 'See how it went' : 'Next'}${AR}</button>` : mode === 'check' && res !== 1 && !w ? `<button class="btn" data-a="retry" data-k="rt">Try again</button>` : '';
    let h = `<div class="fb" role="status">`;
    if (w) h += `<h4 style="margin-top:0">Model answer</h4><div class="w">${K.clean(q.model || q.why || '')}</div>${q.points ? `<h4>Tick what your answer covers</h4><div class="rub">${q.points.map((p, i) => `<label><input type="checkbox" data-pt="${i}" data-k="p${i}" ${(r.pts || []).includes(i) ? 'checked' : ''}><span>${p}</span></label>`).join('')}</div>` : ''}<h4>So, how did it go?</h4><div class="acts" style="margin-top:.5rem">${[[0, 'Missed it'], [.5, 'Partly'], [1, 'Got it']].map(([v, t]) => `<button class="btn" data-a="self" data-v="${v}" data-k="s${v}" aria-pressed="${r.self === v}" ${r.self === v ? 'style="border-color:var(--accent);background:var(--accent-soft)"' : ''}>${t}</button>`).join('')}</div>`;
    else { const k = res === 1 ? 'ok' : res ? 'pt' : 'no'; h += `<p class="v ${k}">${I(res === 1 ? 'check-circle' : res ? 'circle-half' : 'x', res ? '' : 'plain')}${res === 1 ? (r.g ? 'Right, but you guessed. It will come back.' : 'Right') : tally(q, r) || (res ? 'Partly right' : 'Not quite')}</p>`; const txt = [q.why, q.work ? (q.why ? '<br>' : '') + q.work : ''].filter(Boolean).join(''); h += txt ? `<div class="w">${K.clean(txt)}</div>` : res === 1 ? '' : '<div class="w">The course file has no explanation for this one. The section notes cover it.</div>'; if (q.steps && q.steps.length && !q.work) h += `<details class="try" style="margin-top:1rem"><summary>Steps</summary><div class="w"><ol>${q.steps.map(x => `<li>${x}</li>`).join('')}</ol></div></details>`; }
    h += `<div class="sc"><span>${srcLine(q)}${q.whyBy === 'ai' ? '. Explanation written by AI' : ''}</span>${b && mode !== 'check' ? `<a class="lnk" href="#/read/${K.so(q)}/${q.beat}">Reread “${esc(K.strip(b.title))}”</a>` : ''}</div>`;
    return h + (next ? `<div class="acts main">${next}</div>` : '') + '</div>';
  }
  function paintQ(ctx, focus) { if (!X[ctx]) return; if (X[ctx].mode === 'desk') { paintDesk(ctx); const f = focus && $(`#dskb [data-k="${focus}"]`); if (f) f.focus({ preventScroll: true }); return; } $$(`[data-ctx="${ctx}"]`).forEach(el => { const k = focus || (el.contains(document.activeElement) && document.activeElement.dataset.k); el.innerHTML = qHTML(ctx); if (k) { const f = $(`[data-k="${k}"]`, el) || $('[data-k=nx],[data-k=rt]', el); if (f) f.focus({ preventScroll: true }); } }); }
  const ctxOf = el => { const e = el.closest('[data-ctx]'); return e && e.dataset.ctx; };
  function checkQ(ctx) {
    const x = X[ctx], { q, r } = x, el = $(`[data-ctx="${ctx}"]`); if (r.done) return;
    if (!K.written(q) && !K.ready(q, r)) { const e = $('.opts,.parts,.pairs,.stem', el); e.classList.remove('damp'); void e.offsetWidth; e.classList.add('damp'); toast(q.type === 'num' || q.type === 'cloze' ? 'Fill in at least one box first' : 'Choose an answer first'); return; }
    const bad = K.badNums(q, r); if (bad.length) { r.bad = bad; paintQ(ctx, 'n' + bad[0]); $$('.fld.no', el).forEach(f => f.classList.add('damp')); return; } r.bad = null;
    if (q.type === 'order' && !r.a) r.a = K.orderStart(q);
    r.done = true; r.res = K.grade(q, r); if (!K.written(q)) { K.record(q, r.a, r.res, r.g); core.buzz(r.res === 1); }
    paintQ(ctx, x.mode === 'run' ? 'nx' : r.res === 1 ? '' : 'rt'); if (r.res === 0 && !K.written(q)) { const w = $('.opt.no,.parts,.ord,.pairs,.gap.no', el); if (w) w.classList.add('damp'); }
    if (x.mode === 'run') { trackRun(); saveRun(); const f = $('.fb', el); if (f && f.getBoundingClientRect().top > innerHeight - 160) f.scrollIntoView({ block: 'center', behavior: calm() ? 'auto' : 'smooth' }); } else if (x.mode === 'check') endPanel();
  }
  /* ordering with FLIP */
  function moveRow(ctx, id, to) { const x = X[ctx], o = (x.r.a || K.orderStart(x.q)).slice(), i = o.indexOf(id); if (to < 0 || to >= o.length || to === i) return false; const els = $(`[data-ctx="${ctx}"] .ord`), was = {}; $$('li', els).forEach(l => { was[l.dataset.id] = l.getBoundingClientRect().top; }); o.splice(i, 1); o.splice(to, 0, id); x.r.a = o; persistDraft(ctx); return () => { if (calm()) return; $$(`[data-ctx="${ctx}"] .ord li`).forEach(l => { const d = was[l.dataset.id] - l.getBoundingClientRect().top; if (d && !l.classList.contains('drag')) l.animate([{ transform: `translateY(${d}px)` }, { transform: 'none' }], { duration: 220, easing: 'cubic-bezier(.22,1,.36,1)' }); }); }; }
  let DG = null;
  document.addEventListener('pointerdown', e => { const li = e.target.closest('.ord li:not(.fix)'); if (!li || e.target.closest('button') || e.button) return; if (e.pointerType !== 'mouse' && !e.target.closest('.p')) return; e.preventDefault(); DG = { ctx: ctxOf(li), id: +li.dataset.id, y: e.clientY }; li.classList.add('drag'); });
  document.addEventListener('pointermove', e => { if (!DG) return; const list = $(`[data-ctx="${DG.ctx}"] .ord`), rows = $$('li', list), me = rows.find(l => +l.dataset.id === DG.id), others = rows.filter(l => l !== me); let to = 0; others.forEach(l => { const r = l.getBoundingClientRect(); if (e.clientY > r.top + r.height / 2) to++; }); if (rows.indexOf(me) !== to) { const f = moveRow(DG.ctx, DG.id, to); others.length && list.insertBefore(me, others[to] || null); $$('li .p', list).forEach((p, i) => { p.textContent = i + 1; }); f && f(); } });
  addEventListener('pointerup', () => { if (DG) { const c = DG.ctx; DG = null; paintQ(c); } });
  const persistDraft = ctx => { if (ctx === 'run') saveRun(); if (ctx === 'mock') { const x = X.mock, m = U().mock; if (m && !m.done) { m.resp[x.q.id] = K.resp(x.q, x.r.a); save(); } } if (ctx.startsWith('p:')) { const u = U(); u.wr = u.wr || {}; u.wr[ctx.slice(2)] = X[ctx].r; save(); } };
  const blankA = q => Array(q.type === 'num' ? q.parts.length : q.type === 'cloze' ? q.a.length : q.pairs.length).fill(q.type === 'match' ? null : '');

  /* ───────── practise hub ───────── */
  const onExam = l => { const a = l.filter(x => !x.ch || !K.CH[x.ch] || K.inScope(x.ch)); return a.length ? a : l; };
  const tools = () => { const t = {
    cards: () => { const l = K.cardsOn(), n = l.filter(c => !K.cardOK(c.id)).length; return n ? `${n} of ${l.length} still to learn` : `All ${l.length} known`; },
    papers: () => pl(C.papers.items.length, 'full paper') + ', timed or untimed', written: () => pl(onExam(C.essay.prompts).length, 'question') + ' with a marking guide', methods: () => pl(onExam(C.frameworks.items).length, 'step-by-step page') };
    return MODS.filter(m => t[m[0]]).map(m => ['#/' + m[0], m[2], m[1], t[m[0]]()]); };
  const MK = { n: null, t: 'auto' };
  const mockPool = () => { const cfg = Object.assign({}, core.Mock.cfg()); return core.Mock.pool(cfg); }, mockMins = n => { const p = mockPool(); return p.length ? Math.max(5, Math.round(core.Mock.autoMinutes(p) / p.length * n)) : 0; };
  VIEWS.practise = () => {
    if (!K.QS.length) return go('#/sections');
    const c = k => K.inSet(k).length, tl = tools(), any = K.any(), max = mockPool().length, opts = [10, 20, 30, 50].filter(n => n < max).slice(0, 4), def = C.mock && C.mock.n || 20; if (!opts.length && max) opts.push(max); if (MK.n == null || !opts.includes(MK.n)) MK.n = opts.length ? opts.reduce((a, b) => Math.abs(b - def) < Math.abs(a - def) ? b : a) : 0;
    const mins = mockMins(MK.n), rows = [['miss', c('miss'), 'Mistakes and guesses', any ? 'none left to fix' : 'answers you miss collect here'], ['weak', c('weak'), 'Sections that need work', 'nothing below 60%'], ['due', c('due'), 'Due for review', 'nothing due today'], ['new', c('new'), 'Not seen yet', 'you’ve seen them all']].concat(c('method') >= 5 ? [['method', c('method'), 'Which method?', '']] : []);
    const span = tl.map(() => 12 / tl.length), ms = P().mocks.slice(-6).map(m => ({ s: m.pct })), best = Math.max(0, ...ms.map(m => m.s));
    main.innerHTML = `<div class="page">${head('Practise')}${resumeBar()}${runResume()}<div class="sheet hub st"><div class="slab"><div class="in"><h2 class="bigh">${any ? 'Pick up where you left off' : 'Start with a short set'}</h2><p class="say">${any ? 'A mix of what you missed, what’s due and what’s new, 20 at a time.' : 'Twenty questions from the first sections. Each answer is explained as you go.'}</p><div class="btns"><a class="btn" href="#/run/smart/20">Start 20 questions${AR}</a><button class="btn gh" data-a="build">Build your own set</button></div></div>
        <div class="setrows">${rows.map(([k, n, t, z]) => `<button type="button" data-a="go" data-v="#/run/${k}/20" aria-disabled="${!n}"><span class="c num">${nf(n)}</span><span>${t}${n ? '' : `<span class="s">${z}</span>`}</span>${AR}</button>`).join('')}</div></div>
      <div class="mockt" ${max ? '' : 'hidden'}><div><h2 class="hi">${I('exam', 'warm')}Timed mock</h2><p>Nothing is marked until you finish. ${MK.t === 'tight' ? 'A quarter less time than the exam gives.' : MK.t === 'off' ? 'Take as long as you like.' : `${mins} min is the pace of the exam.`}</p></div>
        <fieldset><legend class="hi">${I('question', 'warm')}Questions</legend>${seg('mkn', 'mkn', opts.map(n => [n, n]), MK.n, { label: 'Questions' })}</fieldset><fieldset><legend class="hi">${I('timer', 'warm')}Time</legend>${seg('mkt', 'mkt', [['auto', mins + ' min'], ['tight', Math.round(mins * .75) + ' min'], ['off', 'No limit']], MK.t, { label: 'Time' })}</fieldset>
        <button class="btn" data-a="mock" ${max ? '' : 'disabled'}>Start mock</button>
        ${ms.length ? `<div class="hist"><p>${ms.length === 1 ? `Last mock: <b class="num">${ms[0].s}%</b>` : `Your last ${ms.length}: <b class="num">${ms[ms.length - 1].s}%</b> most recently${best > ms[ms.length - 1].s ? `, ${best}% at best` : ', your best so far'}`}</p>${ms.length > 1 ? `<div class="spark" role="img" aria-label="Mock scores: ${ms.map(m => m.s + '%').join(', ')}">${ms.map(m => `<i style="--h:${Math.max(8, m.s)}%"></i>`).join('')}</div>` : ''}</div>` : ''}</div>
      ${tl.map(([h, ic, t, d], i) => `<a class="tool ${i === tl.length - 1 && tl.length % 2 ? 'odd' : ''} ${tl.length === 1 ? 'solo' : ''}" href="${h}" style="--s:${span[i]};color:inherit;text-decoration:none">${I(ic, 'warm')}<h2>${esc(t)}${AR}</h2><p class="n">${esc(d)}</p></a>`).join('')}</div></div>`;
  };
  function runResume() { const r = U().run; if (!r || r.done || !r.ids) return ''; const n = r.ids.filter(id => r.r[id] && r.r[id].done).length; return n && n < r.ids.length ? `<div class="resume" style="background:var(--surface);border-color:var(--line)"><span><b>${esc(r.name)}</b> is ${n} of ${r.ids.length} done.</span><button class="btn" data-a="go" data-v="#/run/resume">Finish it</button></div>` : ''; }

  /* ───────── practice run ───────── */
  let RN = null; const saveRun = () => { if (RN && RN.key !== 'one') U().run = RN; save(); };
  const setName = k => k === 'smart' ? 'Mixed practice' : k === 'warm' ? 'Warm-up' : k === 'custom' ? 'Your set' : k.startsWith('sec-') ? K.SEC[k.slice(4)] ? K.strip(K.SEC[k.slice(4)].title) : 'Section' : K.SETS[k] ? K.SETS[k][0] : 'Practice';
  let custom = null;
  function newRun(k, n) { let ids; n = +n || 20; if (k === 'smart') ids = K.smart(n); else if (k === 'warm') ids = K.draw(K.pool().filter(q => { const r = K.rec(q.id); return r && r.r === 1 && !r.g && !K.written(q); }), 10); else if (k === 'custom') ids = custom || []; else if (k.startsWith('sec-')) { const l = K.qBySec[k.slice(4)] || []; ids = K.draw([...l].sort((a, b) => (K.rec(a.id) ? 1 : 0) - (K.rec(b.id) ? 1 : 0)).slice(0, n)); } else ids = K.draw(K.SETS[k] ? K.inSet(k) : [], n); return { key: k, name: setName(k), ids, r: {}, at: 0 }; }
  VIEWS.run = (k, n) => {
    const st = U().run && Array.isArray(U().run.ids) ? U().run : null; if (k === 'resume' && st) RN = st; else if (!RN || RN.want !== k + '/' + n || RN.done || !R.back) { const back = st && !st.done && st.want === k + '/' + n && Object.keys(st.r).length && !(RN && RN === st && !R.back) && !RN; RN = back ? st : newRun(k || 'smart', n); RN.want = k + '/' + n; }
    saveRun(); drawRun();
  };
  VIEWS.one = id => { const q = K.Q[id]; if (!q) { toast('That question isn’t in this course'); return go('#/practise'); } RN = { key: 'one', name: 'Question', ids: [id], r: {}, at: 0 }; drawRun(); };
  function drawRun() {
    if (!RN.ids.length) { const e = { miss: ['No mistakes to review', 'Anything you get wrong or flag as a guess turns up here.'], weak: ['No section needs extra work', 'Sections where you score under 60% turn up here.'], due: ['Nothing is due', 'Questions you know come back after a few days, then at longer gaps.'], new: ['You’ve seen every question', 'Review what is due, or sit a mock.'], warm: ['Nothing to warm up with yet', 'Answer a few questions first.'] }[RN.key] || ['No questions match', 'Widen the set and try again.'];
      main.innerHTML = `<div class="page">${head(esc(RN.name), { back: '#/practise' })}<div class="empty"><h2>${e[0]}</h2><p>${e[1]}</p><div class="acts"><a class="btn pri" href="#/run/smart/20">Start a mixed set</a><button class="btn" data-a="build">Build your own set</button></div></div></div>`; body.classList.remove('focus'); return; }
    if (RN.done) return drawDone(); const q = K.Q[RN.ids[RN.at]]; if (!q) { RN.at++; return RN.at < RN.ids.length ? drawRun() : drawDone(); }
    const r = RN.r[q.id] = RN.r[q.id] || {}; X.run = { q, r, mode: 'run' }; const ex = exhibit(q);
    main.innerHTML = `<div class="run ${ex ? 'wide' : ''}"><div class="runh"><button class="ic" data-a="go" data-v="${RN.key === 'one' ? 'back' : '#/practise'}" aria-label="Leave this set">${I('x', 'plain')}</button><h1 tabindex="-1">${esc(RN.name)}</h1>${RN.ids.length > 1 ? `<span class="pos num">${RN.at + 1} of ${RN.ids.length}</span>` : ''}</div><div id="track"></div>
      <div class="qwrap">${ex ? `<div class="exs">${ex}</div>` : ''}<div><div class="qcard"><div class="q" data-ctx="run"></div></div><p class="keys kq">${['mcq', 'multi'].includes(q.type) ? `<span><kbd>A</kbd>to<kbd style="margin-left:.25rem">${L[q.o.length - 1]}</kbd>choose</span>` : ''}<span><kbd>Enter</kbd>check, then next</span>${K.written(q) ? '' : '<span><kbd>G</kbd>guessing</span>'}</p></div></div></div>`;
    paintQ('run'); trackRun();
  }
  const cls = r => !r || !r.done || r.res == null ? '' : r.res === 1 ? r.g ? 'pt' : 'ok' : r.res ? 'pt' : 'no';
  function track(ids, at, f, act) { return ids.length > 60 ? `<div class="track bar" style="--p:${(at + 1) / ids.length * 100}%"><i></i></div>` : `<div class="track">${ids.map((id, i) => `<button data-a="${act}" data-v="${i}" class="${f(id)}" ${i === at ? 'aria-current="true"' : ''} aria-label="Question ${i + 1}"></button>`).join('')}</div>`; }
  function trackRun() { const t = $('#track'); if (t && RN.ids.length > 1) t.innerHTML = track(RN.ids, RN.at, id => cls(RN.r[id]), 'rgo'); }
  function step(i) { RN.at = i; saveRun(); drawRun(); scrollTo(0, 0); $('#main h1').focus({ preventScroll: true }); if (!calm()) $('.qwrap').animate([{ opacity: 0, transform: 'translateX(18px)' }, { opacity: 1, transform: 'none' }], { duration: 300, easing: 'cubic-bezier(.22,1,.36,1)' }); }
  function nextQ() { if (RN.key === 'one') return history.length > 1 ? history.back() : go('#/practise'); if (RN.at < RN.ids.length - 1) return step(RN.at + 1); const open = RN.ids.findIndex(id => !(RN.r[id] && RN.r[id].done)); if (open >= 0 && !RN.asked) { RN.asked = 1; toast(pl(RN.ids.filter(id => !(RN.r[id] && RN.r[id].done)).length, 'skipped question') + ' left', ['Finish anyway', () => { RN.done = 1; saveRun(); drawDone(); }]); return step(open); } RN.done = 1; saveRun(); drawDone(); }
  function bySec(ids, f) { const m = {}; ids.forEach(id => { const q = K.Q[id], k = K.so(q) || q.ch; (m[k] = m[k] || [0, 0]); m[k][1]++; m[k][0] += f(id); }); return Object.entries(m).map(([k, v]) => ({ k, t: K.SEC[k] ? (K.SEC[k].virtual ? '' : K.no(k) + ' ') + K.strip(K.SEC[k].title) : K.strip((K.CH[k] || {}).title), g: v[0], n: v[1], sec: !!K.SEC[k] })).sort((a, b) => a.g / a.n - b.g / b.n || b.n - a.n); }
  const breakdown = l => `<ul class="brk">${l.map(x => `<li><span>${x.sec ? `<a href="#/read/${x.k}" style="color:inherit">${esc(x.t)}</a>` : esc(x.t)}</span><span class="meter ${x.g / x.n < .6 ? 'low' : ''}" style="--p:${pct(x.g / x.n)}%"><i></i></span><span class="num">${+x.g.toFixed(1)} of ${x.n}</span></li>`).join('')}</ul>`;
  const reviewList = (ids, rr, t, m) => `<section class="sheet rev"><div><h2>${t}</h2>${ids.map((id, i) => { const q = K.Q[id], r = rr[id] || {}, k = cls(r), c = 'v:' + id; X[c] = { q, r: Object.assign(r, { done: true }), mode: 'review' }; return `<details data-rev="${c}"><summary><span class="${k}">${I(k === 'ok' ? 'check-circle' : k === 'pt' ? 'circle-half' : k === 'no' ? 'x' : 'circle', k === 'no' ? 'plain' : '')}</span><span class="t">${esc(K.strip(q.stem.replace(/\{\{\d+\}\}/g, '…')))}</span><span class="num">${K.so(q) ? K.no(K.so(q)) : ''}</span></summary><div>${exhibit(q)}<div class="q" data-ctx="${c}" style="margin-top:1rem"></div></div></details>`; }).join('')}</div></section>`;
  document.addEventListener('toggle', e => { const d = e.target; if (d.dataset && 'plan' in d.dataset) { const c = ctxOf(d); if (c) X[c].r.planOpen = d.open; } if (d.matches && d.matches('.page>.restd')) restOpen = d.open; if (d.dataset && d.dataset.rev && d.open) paintQ(d.dataset.rev); }, true);
  function drawDone() {
    body.classList.remove('focus'); const did = RN.ids.filter(id => RN.r[id] && RN.r[id].done && RN.r[id].res != null), ok = did.filter(id => RN.r[id].res === 1 && !RN.r[id].g).length, bad = did.filter(id => RN.r[id].res < 1 || RN.r[id].g), l = bySec(did, id => RN.r[id].res === 1 ? 1 : RN.r[id].res), pc = K.pace();
    main.innerHTML = `<div class="page st">${head(esc(RN.name), { back: '#/practise' })}<div class="sheet res"><div class="pad"><div class="score"><b class="num">${ok}</b><span>right out of ${did.length}${RN.ids.length > did.length ? `, ${RN.ids.length - did.length} skipped` : ''}</span></div><p style="margin-top:.875rem;max-width:44ch" class="quiet-t">${!did.length ? 'You skipped every question in this set.' : bad.length ? `${pl(bad.length, 'question')} went into your mistakes and will come back.` : 'Nothing to fix in this set.'} ${pc.off ? '' : pc.today >= pc.goal ? `Today’s goal of ${pc.goal} is met.` : `${pc.goal - pc.today} more to reach today’s goal.`}</p><div class="acts">${bad.length ? `<button class="btn pri" data-a="redo">Redo the ${bad.length === 1 ? 'one' : bad.length} you missed</button>` : ''}<a class="btn ${bad.length ? '' : 'pri'}" href="#/run/smart/20" data-a="again">Another 20</a><a class="btn bare" href="#/home">Home</a></div></div><div class="pad"><h2 class="hi bsec">${I('stack', 'warm')}By section</h2>${did.length ? breakdown(l) : '<p class="quiet-t">Nothing to show.</p>'}</div></div>${bad.length ? reviewList(bad, RN.r, 'What you missed') : ''}</div>`;
    scrollTo(0, 0);
  }

  /* ───────── mock ───────── */
  let clock; const M = () => { const m = U().mock; return m && Array.isArray(m.ids) && m.ids.some(id => K.Q[id]) ? m : null; };
  const mIds = m => m.ids.filter(id => K.Q[id]), mResp = (m, id) => { const v = m.resp[id], q = K.Q[id]; return K.written(q) ? (v && v.txt) || '' : v; };
  function startMock(o) {
    let ids = o.ids, max = o.n;
    if (!ids) {                                        /* spread over the chapters, and never two questions that give each other away */
      const r = K.rng(Date.now()), by = {}; mockPool().forEach(q => (by[q.ch] = by[q.ch] || []).push(q)); const ls = Object.values(by).map(l => K.shuffle(l, r)); ids = [];
      const clash = q => ids.some(id => (K.Q[id].noPairWith || []).includes(q.id) || (q.noPairWith || []).includes(id));
      for (let i = 0; ids.length < max && ls.some(l => l.length); i++) { const l = ls[i % ls.length], q = l.shift(); if (q && !clash(q)) ids.push(q.id); }
      const groups = {}; ids.forEach(id => { const k = [].concat(K.Q[id].ex || id).join('|'); (groups[k] = groups[k] || []).push(id); }); ids = K.shuffle(Object.values(groups), r).flat();
    }
    if (!ids.length) return toast('There are no questions to sit');
    U().mock = { id: 'm' + core.now().toString(36), ids, resp: {}, flags: {}, start: core.now(), dur: (o.min || 0) * 60, done: false, label: o.name === 'Timed mock' ? '' : o.name, cur: 0, paper: o.paper || null }; K.touch(); go('#/mock');
  }
  VIEWS.mock = () => { const m = M(); if (!m) return go('#/practise'); if (!m.done && m.dur && core.Mock.left() <= 0) return endMock(true); if (m.done) return drawResult(); m.cur = Math.max(0, Math.min(mIds(m).length - 1, m.cur || 0)); drawMock(); clearInterval(clock); clock = setInterval(tick, 500); tick(); };
  function tick() { const m = M(), e = $('#clk'); if (!m || m.done || R.view !== 'mock') return clearInterval(clock); if (!m.dur || m.pauseAt) { if (e && !m.dur) e.textContent = ''; return; } const s = Math.round(core.Mock.left()); if (e) { e.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); e.classList.toggle('low', s <= 300); } if (s <= 300 && s > 290 && m.dur > 600 && !m.warned) { m.warned = 1; toast('Five minutes left'); } if (s <= 0) endMock(true); }
  const answered = (m, id) => { const q = K.Q[id]; return core.answered(q, m.resp[id]); };
  function drawMock() {
    const m = M(), ids = mIds(m), q = K.Q[ids[m.cur]]; X.mock = { q, r: { a: mResp(m, q.id) }, mode: 'mock' }; const ex = exhibit(q), lastQ = m.cur === ids.length - 1;
    main.innerHTML = `<div class="run ${ex ? 'wide' : ''}"><div class="runh"><button class="ic" data-a="mleave" aria-label="Leave the mock">${I('x', 'plain')}</button><h1 tabindex="-1">${esc(mName(m))}</h1><button class="btn bare num" data-a="mnav" style="margin-left:auto" aria-label="All questions">${m.cur + 1} of ${ids.length}<span class="al">All questions</span>${I('caret-down', 'plain')}</button><span class="clk num" id="clk" role="timer"></span></div><div id="track">${mtrack()}</div><div class="qwrap">${ex ? `<div class="exs">${ex}</div>` : ''}<div class="qcard"><div class="q" data-ctx="mock"></div><div class="q" style="display:contents"><div class="acts main"><button class="btn sq" data-a="mgo" data-v="${m.cur - 1}" ${m.cur ? '' : 'disabled'} aria-label="Previous question">${I('arrow-left', 'plain')}</button><button class="guess" data-a="mflag" aria-pressed="${!!m.flags[q.id]}">${I('flag')}<span>${m.flags[q.id] ? 'Flagged' : 'Flag'}</span></button><span class="grow"></span><button class="btn pri" data-a="${lastQ ? 'mfin' : 'mgo'}" data-v="${m.cur + 1}">${lastQ ? 'Finish' : 'Next'}${lastQ ? '' : AR}</button>${lastQ ? '' : '<button class="btn bare" data-a="mfin">Finish</button>'}</div></div></div></div></div>`; paintQ('mock');
  }
  const mtrack = () => { const m = M(); return track(mIds(m), m.cur, id => m.flags[id] ? 'pt' : answered(m, id) ? 'an' : '', 'mgo'); };
  function endMock(auto) { const m = M(); clearInterval(clock); core.Mock.finish(false); m.auto = !!auto; K.touch(); if (R.view === 'mock') { drawResult(); scrollTo(0, 0); } else go('#/mock'); }
  /* what the result page shows for one question; written answers wait for the student's own mark */
  const mR = (m, id) => { const q = K.Q[id], a = answered(m, id), v = m.resp[id]; return { a: mResp(m, id), blank: !a, done: true, res: a ? core.grade(q, v) : 0, self: K.written(q) && v && v.r != null ? v.r : null }; };
  function score(m) { const l = mIds(m).map(id => mR(m, id)), mk = l.filter(r => r.res != null), g = mk.reduce((a, r) => a + r.res, 0); return { g, n: mk.length, pc: mk.length ? pct(g / mk.length) : 0, wait: l.length - mk.length, blank: l.filter(r => r.blank).length }; }
  function drawResult() {
    body.classList.remove('focus'); const m = M(), s = score(m), ids = mIds(m), rr = Object.fromEntries(ids.map(id => [id, mR(m, id)])), v = id => rr[id].res == null ? -1 : rr[id].res, order = ids.slice().sort((a, b) => v(a) - v(b)), used = Math.max(1, Math.round((m.secs || 0) / 60)), l = bySec(ids.filter(id => rr[id].res != null), id => rr[id].res), i = P().mocks.findIndex(x => x.id === m.id), prev = i > 0 && !m.paper ? P().mocks.slice(0, i).reverse().find(x => !x.label) : null, bad = ids.filter(id => rr[id].res != null && rr[id].res < 1);
    main.innerHTML = `<div class="page st">${head(esc(mName(m)), { back: m.paper ? '#/papers' : '#/practise' })}${m.auto ? '<p class="resume">Time ran out, so your answers were handed in as they were.</p>' : ''}<div class="sheet res"><div class="pad"><div class="score"><b class="num">${s.n ? s.pc + '%' : '–'}</b><span>${s.n ? `${+s.g.toFixed(1)} of ${s.n} marked questions` : 'Nothing is marked yet'}</span></div><p style="margin-top:.875rem;max-width:46ch" class="quiet-t">${s.wait ? `<b style="color:var(--ink)">${pl(s.wait, 'written answer')} to mark yourself.</b> Open each one below and compare it with the model. ` : ''}${s.blank ? `${pl(s.blank, 'question')} left blank. ` : ''}${prev && s.n && !s.wait ? (s.pc > prev.pct ? `Up from ${prev.pct}% last time. ` : s.pc < prev.pct ? `It was ${prev.pct}% last time. ` : 'Same as last time. ') : ''}You took ${pl(used, 'minute')}.</p><div class="acts">${bad.length ? `<button class="btn pri" data-a="mredo">Practise the ${bad.length === 1 ? 'one' : bad.length} you missed</button>` : ''}<a class="btn" href="${m.paper ? '#/papers' : '#/practise'}">Done</a></div></div><div class="pad"><h2 class="hi bsec">${I('stack', 'warm')}By section</h2>${l.length ? breakdown(l) : '<p class="quiet-t">Shown once something is marked.</p>'}</div></div>${reviewList(order, rr, 'Every question')}</div>`;
  }

  /* ───────── formulas and reference ───────── */
  const cardsOf = k => K.CARDS.filter(c => (c.kind === 'trap') === (k === 'traps') && c.kind !== 'formula');
  const refTabs = () => [has.formulas && ['formulas', C.formulas.label || 'Formulas'], C.formulas && (C.formulas.symbols || []).length && ['symbols', 'Symbols'], cardsOf('ideas').length && ['ideas', C.cardsLabel || 'Key ideas'], cardsOf('traps').length && ['traps', 'Traps']].filter(Boolean);
  const RF = { q: '', ch: '' }; const secLink = id => (id = id && (K.findSec(id) || {}).id) ? `<a class="sec num" href="#/read/${id}" aria-label="Read section ${K.no(id)}">${K.no(id)}</a>` : '<span></span>';
  VIEWS.formulas = (tab, key) => {
    const T = refTabs(); if (!T.length) { main.innerHTML = `<div class="page">${head('Reference')}<div class="empty"><h2>Nothing here yet</h2><p>This course has no formulas or key ideas.</p></div></div>`; return; } if (!T.some(t => t[0] === tab)) tab = T[0][0]; R.tab = tab;
    if (key) { RF.q = ''; const x = tab === 'formulas' ? C.formulas.items.find(f => f.id === key) : K.CARD[key]; RF.ch = x && x.ch && !K.inScope(x.ch) ? x.ch : ''; } else if (RF.ch && !K.inScope(RF.ch)) RF.ch = '';
    main.innerHTML = `<div class="page">${head('Reference', { right: seg('rtab', 'rtab', T, tab, { tab: 1, label: 'Reference', cls: 'scr' }) })}<div class="bar2"><span class="fil">${I('magnifying-glass')}<input type="search" id="rfq" placeholder="Filter ${esc(T.find(t => t[0] === tab)[1].toLowerCase())}" aria-label="Filter this list" value="${esc(RF.q)}"></span>${tab === 'symbols' ? '' : chSelect(RF.ch, 'rfch')}</div><div id="rfl"></div></div>`; paintRef();
    if (key) { const el = document.getElementById('r-' + key); if (el) { const w = el.closest('.restd'), d = $('details', el); if (w) w.open = true; if (d) d.open = true; requestAnimationFrame(() => { el.scrollIntoView({ block: 'center' }); el.classList.add('flash'); }); return true; } }
  };
  function paintRef() {
    const tab = R.tab, find = RF.q.toLowerCase().trim(), hit = t => !find || find.split(/\s+/).every(w => t.toLowerCase().includes(w)), chOK = x => RF.ch ? x.ch === RF.ch : !x.ch || !K.CH[x.ch] || K.inScope(x.ch); let h = '';
    if (tab === 'formulas') {
      const it = C.formulas.items.filter(f => chOK(f) && hit(K.strip([f.name, f.f, f.say, f.when, f.trap].join(' ')))), gs = C.formulas.groups || [];
      const card = f => `<article class="fcard" id="r-${f.id}"><header><h3>${f.name}</h3>${secLink(f.sec)}</header><div class="plate">${math(f.f)}</div>${f.say ? `<p class="say">${f.say}</p>` : ''}${f.symbols && f.symbols.length ? `<ul class="keyr">${f.symbols.map(s => `<li><span class="gl">${math(s[0])}</span><span>${s[1]}</span></li>`).join('')}</ul>` : ''}${f.when || f.example || f.trap ? `<details class="more"><summary>${f.example ? 'Worked example' : 'When to use it'}${f.trap ? ' and the trap' : ''}</summary><div>${f.when ? `<p><b class="hi">${I('target', 'warm')}Use it for</b>${f.when}</p>` : ''}${f.example ? `<p><b class="hi">${I('pencil-simple', 'warm')}Example</b>${f.example}</p>` : ''}${f.trap ? `<p class="tr"><b class="hi">${I('warning')}Trap</b>${f.trap}</p>` : ''}</div></details>` : ''}</article>`;
      const grp = (t, l) => l.length ? `<section class="grp">${t ? `<h2>${esc(t)}</h2>` : ''}<div class="fgrid">${l.map(card).join('')}</div></section>` : '';
      h = gs.map(g => grp(g.title, it.filter(f => f.group === g.id))).join('') + grp('', it.filter(f => !gs.some(g => g.id === f.group)));
    } else if (tab === 'symbols') {
      const it = C.formulas.symbols.map((s, i) => [s, i]).filter(([s]) => hit(K.strip([s.sym, s.name, s.means, s.note].join(' '))));
      /* symbols carry no chapter, so one counts as on the exam when a formula on the exam uses it */
      const text = C.formulas.items.filter(f => !f.ch || K.inScope(f.ch)).map(f => K.strip(f.f + ' ' + (f.symbols || []).map(x => x[0]).join(' '))).join(' '), used = s => !restN() || K.strip(s.sym).split(/\s*[,/]\s*/).some(w => w && new RegExp('(^|[^A-Za-z])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[^A-Za-z])').test(text));
      const tile = ([s, i]) => `<div class="gly" id="r-sy${i}"><span class="gbig ${/, /.test(K.strip(s.sym)) ? 'many' : ''}" style="--gl:${Math.max(1, ...K.strip(s.sym).split(/, /).map(w => [...w].reduce((a, c) => a + (/[A-ZΣΔ]/.test(c) ? .74 : /[\s,()|]/.test(c) ? .3 : .55), 0))).toFixed(2)}">${math(s.sym)}</span><div>${s.name ? `<b>${esc(s.name)}</b>` : ''}<p>${s.means || ''}</p>${s.note ? `<p class="nt">${/[=÷×]/.test(s.note) && K.strip(s.note).length < 60 ? math(s.note) : s.note}</p>` : ''}</div></div>`, now1 = find ? it : it.filter(([s]) => used(s)), rest1 = find ? [] : it.filter(([s]) => !used(s));
      h = it.length ? `${now1.length ? `<div class="glyphs">${now1.map(tile).join('')}</div>` : ''}${rest1.length ? `<details class="restd"><summary><span><b>From other chapters</b><span class="num">${pl(rest1.length, 'symbol')}</span></span></summary><div class="glyphs" style="margin-top:1rem">${rest1.map(tile).join('')}</div></details>` : ''}` : '';
    } else {
      const it = cardsOf(tab).filter(c => chOK(c) && hit(K.strip(c.front + ' ' + c.back)));
      const idea = (x, w) => `<article id="r-${x.id}"><header><span class="kd">${tab === 'traps' ? '' : `${KIND[x.kind] || 'Idea'}${w ? ', ' : ''}`}${w ? esc((K.CH[x.ch] || {}).short || (K.CH[x.ch] || {}).title || '') : ''}</span>${secLink(x.sec)}</header><h3>${x.front}</h3><p>${x.back}</p></article>`, sets = C.chapters.map(c => it.filter(x => x.ch === c.id).length).filter(Boolean);
      if (it.length && sets.some(n => n < 3) && it.length < 13) h = `<div class="ideas ${tab}">${it.map(x => idea(x, sets.length > 1)).join('')}</div>`; else h = C.chapters.map(c => { const l = it.filter(x => x.ch === c.id); return l.length ? `<section class="grp"><h2>${esc(c.title)}</h2><div class="ideas ${tab}">${l.map(x => idea(x)).join('')}</div></section>` : ''; }).join('');
    }
    $('#rfl').innerHTML = h ? h + (tab !== 'symbols' && !RF.ch ? restLine() : '') : `<div class="empty"><h2>${find ? `Nothing matches “${esc(RF.q)}”` : 'Nothing for this chapter'}</h2><p>${find && RF.ch ? 'Try all chapters, or a shorter word.' : find ? 'Try a shorter word, or search the whole course.' : 'Choose another chapter.'}</p><div class="acts"><button class="btn" data-a="rfclear">Clear the filter</button>${find ? `<button class="btn bare" data-a="search" data-v="${esc(RF.q)}">Search the course</button>` : ''}</div></div>`;
  }

  /* ───────── papers ───────── */
  VIEWS.papers = () => { const p = C.papers; if (!p) return go('#/practise'); const g = [...new Set(p.items.map(x => x.group || ''))]; main.innerHTML = `<div class="page">${head(esc(p.label || 'Past papers'))}${p.intro ? `<p class="quiet-t" style="max-width:66ch;margin:-.5rem 0 1.5rem">${p.intro}</p>` : ''}${g.map(n => `<section class="grp">${n && g.length > 1 ? `<h2>${esc(n)}</h2>` : ''}<div class="sheet">${p.items.map((x, i) => [x, i]).filter(([x]) => (x.group || '') === n).map(([x, i]) => { const qs = x.qs.filter(id => K.Q[id]), d = qs.filter(id => K.rec(id)).length, w = qs.filter(id => K.written(K.Q[id])).length; return `<div class="prow"><div><h3>${esc(x.title)}</h3>${x.note ? `<p>${x.note}</p>` : ''}<div class="fx num"><span>${I('list-bullets')}${pl(qs.length, 'part')}${w ? `, ${w} written` : ''}</span><span>${I('timer')}${x.minutes || core.Mock.autoMinutes(qs.map(id => K.Q[id]))} min</span>${d ? `<span>${I('circle-half')}${d} of ${qs.length} answered before. Your answers are kept.</span>` : ''}</div></div><div class="bt"><button class="btn pri" data-a="paper" data-v="${i}" data-m="1">Sit it timed</button><button class="btn" data-a="paper" data-v="${i}">Without a timer</button></div></div>`; }).join('')}</div></section>`).join('')}</div>`; };

  /* ───────── methods: the steps on one side, the worked numbers for each step beside it ───────── */
  const LBL = [['spot', /^spot it|^when to use/i], ['steps', /^steps|^how to/i], ['eg', /^worked example|^example/i], ['write', /^what to write/i], ['trap', /^trap|^exam trap/i], ['prac', /^practi[sc]e/i]];
  const looksMath = s => { const t = K.strip(s); return /[=≈]/.test(t) && /[÷×−+/=]/.test(t) && (t.match(/[A-Za-z]{4,}/g) || []).length <= 3 && t.length < 130; };
  const mline = s => { s = s.trim().replace(/\.(<\/b>)?$/, '$1'); return looksMath(s) ? math(s) : s; };
  function anatomy(f) {
    const d = document.createElement('div'); d.innerHTML = f.body || ''; const B = { intro: [] }; let cur = 'intro'; const label = t => (LBL.find(l => l[1].test(t.trim())) || [])[0];
    const prac = []; (d.innerHTML.replace(/<svg[\s\S]*?<\/svg>/g, '').match(/\b[a-z][\w]*-[\w-]*\d\w*\b/gi) || []).forEach(x => { if (K.Q[x] && !prac.includes(x)) prac.push(x); });
    [...d.children].forEach(e => {
      if (/^H[3-6]$/.test(e.tagName)) { const k = label(e.textContent); if (k) { cur = k; B[k] = B[k] || []; return; } }
      else if (e.tagName === 'P' && e.firstElementChild && e.firstElementChild.tagName === 'B' && e.textContent.trim().startsWith(e.firstElementChild.textContent.trim())) { const k = label(e.firstElementChild.textContent); if (k) { cur = k; B[k] = B[k] || []; e.firstElementChild.remove(); if (!e.textContent.trim()) return; } }
      else if (e.tagName === 'OL' && (cur === 'spot' || cur === 'intro') && !B.steps) { B.steps = [e]; return; }
      if (e.tagName === 'FOOTER') { B.src = e.innerHTML; return; }
      if (e.tagName === 'FIGURE') { (B.figs = B.figs || []).push(e); return; }
      (B[cur] = B[cur] || []).push(e);
    });
    /* "Step 1: …" lines of the example belong beside step 1 */
    const ol = (B.steps || []).find(e => e.tagName === 'OL'), n = ol ? ol.children.length : 0; B.nums = {}; let from = '';
    if (n) (B.eg || []).slice().forEach(e => { if (e.tagName !== 'P') return; const L = e.innerHTML.split(/<br\s*\/?>/i), hit = L.filter(x => { const m = /^\s*(?:<b>)?Step\s*(\d+)/i.exec(x); return m && +m[1] <= n; }); if (hit.length < 2) return;
      let last = 0; const rest = []; L.forEach(x => { const m = /^\s*(?:<b>)?Step\s*(\d+)\s*[:.]?(?:<\/b>)?\s*[:.]?\s*/i.exec(x); if (m && +m[1] <= n) { last = +m[1]; (B.nums[last] = B.nums[last] || []).push(x.slice(m[0].length)); } else if (last) B.nums[last].push(x); else rest.push(x); }); from = rest.join('<br>').trim(); B.eg.splice(B.eg.indexOf(e), 1); });
    B.from = from; B.ol = ol; B.prac = prac; return B;
  }
  const H = l => (l || []).map(e => e.outerHTML).join('');
  const bullets = l => (l || []).map(e => { if (e.tagName !== 'P' || !/(^|<br\s*\/?>)\s*•/.test(e.innerHTML)) return e.outerHTML; const L = e.innerHTML.split(/<br\s*\/?>/i), o = []; let ul = false; L.forEach(x => { const b = /^\s*•\s*/.exec(x); if (b && !ul) { o.push('<ul>'); ul = true; } if (!b && ul) { o.push('</ul>'); ul = false; } if (x.trim()) o.push(b ? `<li>${x.slice(b[0].length)}</li>` : `<p>${x}</p>`); }); return o.join('') + (ul ? '</ul>' : ''); }).join('');
  const inline = h => h.replace(/<b>((?:(?!<\/?b>).)*)<\/b>/g, (a, x) => looksMath(x) && !/<br/.test(x) ? `<b class="mi">${math(x)}</b>` : a);
  function stepHTML(li, nums) {
    let h = li.innerHTML, m = /^([\s\S]*?):\s*([^:]*=[^:]*)$/.exec(h), f = ''; if (m && looksMath(m[2]) && K.strip(m[1]).length > 8) { h = m[1] + ':'; f = `<div class="plate sm">${mline(m[2])}</div>`; }
    return `<li><div class="sw1"><p>${inline(h)}</p>${f}</div>${nums ? `<div class="sn">${nums.map(x => `<div>${mline(x)}</div>`).join('')}</div>` : ''}</li>`;
  }
  VIEWS.methods = id => {
    const f = C.frameworks; if (!f) return go('#/practise'); const all = f.items, list = onExam(all), it = all.find(x => x.id === id) || list[0], seq = list.includes(it) ? list : all, i = seq.indexOf(it), nx = seq[i + 1], b = anatomy(it), chs = C.chapters.map(c => [c, list.filter(x => x.ch === c.id)]).filter(g => g[1].length), oth = list.filter(x => !K.CH[x.ch]); if (oth.length) chs.push([null, oth]);
    const said = K.strip(it.cue || '').match(/“[^”]+”|"[^"]+"/g), paired = Object.keys(b.nums).length > 0, sec = (k, ic, t, h) => h ? `<section class="mbk ${k}"><h3 class="hi">${I(ic, k === 'trap' ? '' : 'warm')}${t}</h3><div class="notes">${K.clean(h)}</div></section>` : '';
    main.innerHTML = `<div class="page">${head(esc(f.label || 'Methods'))}<select class="pickm" data-s="method" aria-label="Choose a method" style="margin-bottom:1rem">${chs.map(([c, l]) => `<optgroup label="${c ? esc(c.title) : 'Other'}">${l.map(x => `<option value="${x.id}" ${x === it ? 'selected' : ''}>${esc(K.strip(x.title))}</option>`).join('')}</optgroup>`).join('')}</select>
      <div class="split"><nav class="pick" aria-label="Methods">${chs.map(([c, l]) => `<h3>${c ? esc(c.n + '. ' + (c.short || c.title)) : 'Other'}</h3>${l.map(x => `<button data-a="go" data-v="#/methods/${x.id}" ${x === it ? 'aria-current="page"' : ''}>${x.title}</button>`).join('')}`).join('')}</nav>
      <article class="doc meth"><h2>${it.title}</h2>${it.summary ? `<p class="lede">${it.summary}</p>` : ''}
        ${said || it.cue ? `<div class="cues"><span>The question says</span>${said ? said.map(x => `<q>${esc(x.slice(1, -1))}</q>`).join('') : `<span class="c1">${it.cue}</span>`}</div>` : ''}
        ${b.intro.length ? `<div class="notes">${K.clean(H(b.intro))}</div>` : ''}${b.spot && b.spot.length ? `<details class="try spot"><summary>How to spot it</summary><div class="notes">${K.clean(H(b.spot))}</div></details>` : ''}
        ${b.ol ? `<section class="msteps ${paired ? 'two' : ''}">${paired ? `<header><h3 class="hi">${I('list-bullets', 'warm')}Steps</h3><div><h3 class="hi">${I('pencil-simple', 'warm')}With numbers</h3>${b.from ? `<p>${b.from}</p>` : ''}</div></header>` : `<h3 class="hi">${I('list-bullets', 'warm')}Steps</h3>`}<ol>${[...b.ol.children].map((li, n) => stepHTML(li, paired ? b.nums[n + 1] || [''] : null)).join('')}</ol>${K.clean(H((b.steps || []).filter(e => e !== b.ol)))}</section>` : sec('steps', 'list-bullets', 'Steps', H(b.steps))}
        ${b.figs ? `<div class="notes figs">${K.clean(H(b.figs))}</div>` : ''}
        ${sec('eg', 'pencil-simple', paired ? 'More examples' : 'Worked example', bullets(b.eg))}
        <div class="mpair">${sec('write', 'note-pencil', 'What to write', bullets(b.write))}${sec('trap', 'warning', 'Trap', H(b.trap).replace(/<span class="lbl">[^<]*\btraps?\b[^<]*<\/span>/gi, ''))}</div>
        <footer class="mend">${b.prac.length ? `<button class="btn pri" data-a="mprac" data-v="${b.prac.join(' ')}">Practise it, ${pl(b.prac.length, 'question')}${AR}</button>` : ''}${nx ? `<a class="btn" href="#/methods/${nx.id}">Next: ${K.strip(nx.title)}${AR}</a>` : ''}</footer>${b.src ? `<p class="note2">${b.src}</p>` : ''}</article></div></div>`;
    dress(main); zooms(); const a = $('.pick [aria-current]'); if (a) a.parentNode.scrollTop = a.offsetTop - 120;
  };

  /* ───────── written answers: a list of questions, then a desk for one ───────── */
  let WT = null; const wr = id => ((U().wr || {})[id] || {}), words = s => (String(s || '').trim().match(/\S+/g) || []).length;
  const wState = p => { const d = wr(p.id); return d.self != null ? ['done', { 0: 'Missed it', 0.5: 'Partly there', 1: 'Got it' }[d.self]] : d.a && d.a.trim() ? ['draft', 'Draft, ' + pl(words(d.a), 'word')] : ['', '']; };
  VIEWS.written = (tab, id) => {
    const e = C.essay; if (!has.written) return go('#/practise'); clearInterval(WT); const label = esc(e.label || 'Written answers'), list = onExam(e.prompts), it = tab === 'prompts' && id && e.prompts.find(p => p.id === id); if (it) return desk(it, list.includes(it) ? list : e.prompts); tab = tab === 'guide' ? 'guide' : 'prompts'; let h;
    if (tab === 'guide') {
      const steps = (t, ic, l) => l && l.length ? `<section class="gd"><h2 class="hi">${I(ic, 'warm')}${t}</h2><ol class="gsteps">${l.map(x => `<li><div><b>${x.t}</b>${x.d ? `<p>${x.d}</p>` : ''}</div></li>`).join('')}</ol></section>` : '';
      h = `<div class="guide">${steps('Before you write', 'compass', e.blueprint)}${steps('In the exam', 'timer', e.routine)}${e.verbs && e.verbs.length ? `<section class="gd wide"><h2 class="hi">${I('target', 'warm')}What the verb wants</h2><div class="verbs">${e.verbs.map(v => `<div><b>${v.verb}</b><p>${v.means || ''}</p>${v.how ? `<p class="how">${v.how}</p>` : ''}</div>`).join('')}</div></section>` : ''}${e.mistakes && e.mistakes.length ? `<section class="gd wide"><h2 class="hi">${I('warning', 'warm')}Mistakes that cost marks</h2><ul class="miss">${e.mistakes.map(x => `<li>${I('x', 'plain')}<div><b>${x.t}</b>${x.d ? `<p>${x.d}</p>` : ''}</div></li>`).join('')}</ul></section>` : ''}${e.rubric && e.rubric.length ? `<section class="gd wide"><h2 class="hi">${I('check-circle', 'warm')}How it is marked</h2><div class="rubr">${e.rubric.map((x, i) => `<div class="l${i}"><b>${x.level}</b><p>${x.d}</p></div>`).join('')}</div></section>` : ''}</div>`;
    } else {
      const g = C.chapters.map(c => [c, list.filter(p => p.ch === c.id)]).filter(x => x[1].length), o = list.filter(p => !K.CH[p.ch]); if (o.length) g.push([null, o]);
      const few = g.every(x => x[1].length < 3); if (few) g.splice(0, g.length, [0, g.flatMap(x => x[1])]);
      h = `${e.intro ? `<p class="quiet-t" style="max-width:62ch;margin:-.5rem 0 1.5rem">${e.intro}</p>` : ''}${g.map(([c, l]) => `<section class="grp">${c === 0 ? '' : `<h2>${c ? esc(c.title) : 'Across chapters'}</h2>`}<div class="wgrid">${l.map(p => { const s = wState(p); return `<a class="wq ${s[0]}" href="#/written/prompts/${p.id}">${c === 0 ? `<span class="chn">${K.CH[p.ch] ? esc(K.CH[p.ch].short || K.CH[p.ch].title) : 'Across chapters'}</span>` : ''}<p>${K.strip(p.prompt)}</p><footer class="num"><span>${I('timer', 'warm')}${p.minutes || e.minutes || 10} min</span>${s[1] ? `<span class="st1">${I(s[0] === 'done' ? 'check-circle' : 'pencil-simple')}${s[1]}</span>` : AR}</footer></a>`; }).join('')}</div></section>`).join('')}`;
    }
    main.innerHTML = `<div class="page">${head(label, { right: seg('wtab', 'wtab', [['prompts', 'Questions', list.length], ['guide', 'How to write it']], tab, { tab: 1, label: 'Written answers' }) })}${h}</div>`;
  };
  function desk(it, list) {
    const e = C.essay, c = 'p:' + it.id, i = list.indexOf(it), d = wr(it.id), mins = it.minutes || e.minutes || 10, verbs = (e.verbs || []).filter(v => K.strip(v.verb).split(/\s*[\/,]\s*/).some(w => w && new RegExp('\\b' + w.replace(/[^\w ]/g, ''), 'i').test(K.strip(it.prompt)))).slice(0, 3);
    X[c] = { q: { id: it.id, type: 'essay', stem: it.prompt, plan: it.plan, model: it.model, points: it.points, minutes: mins, ref: it.ref, origin: it.origin }, r: d, mode: 'desk' };
    main.innerHTML = `<div class="page dsk"><div class="runh"><a class="ic" href="#/written" aria-label="All questions">${I('arrow-left', 'plain')}</a><h1 tabindex="-1">Question ${i + 1} of ${list.length}</h1><span class="grow"></span><button class="btn bare num" id="wclk" data-a="wtimer">${I('timer', 'warm')}<span>Start ${mins} min</span></button></div>
      <p class="ask1">${it.prompt}</p>${it.ex ? `<div class="askx">${exhibit(it)}</div>` : ''}${verbs.length ? `<ul class="vhint">${verbs.map(v => `<li><b>${v.verb}</b>${v.means || ''}</li>`).join('')}</ul>` : ''}<div id="dskb" data-ctx="${c}"></div>
      <footer class="mend">${list[i - 1] ? `<a class="btn bare" href="#/written/prompts/${list[i - 1].id}">Previous</a>` : ''}${list[i + 1] ? `<a class="btn" href="#/written/prompts/${list[i + 1].id}">Next question${AR}</a>` : `<a class="btn" href="#/written">All questions</a>`}</footer></div>`; paintDesk(c);
  }
  function paintDesk(c) {
    const { q, r } = X[c], box = $('#dskb'); if (!box) return; const plan = K.strip(q.plan || '').split(/\s*(?:→|⇒)\s*/).filter(Boolean), pts = q.points || [], n = (r.pts || []).length;
    if (!r.done) box.innerHTML = `<div class="dskg"><div class="paper"><textarea data-i="w" data-k="w" aria-label="Your answer" placeholder="Write it as you would in the exam. It saves as you type.">${esc(r.a || '')}</textarea><footer><span class="num" id="wcnt">${pl(words(r.a), 'word')}</span><button class="btn ${r.a && r.a.trim() ? 'pri' : 'bare'}" data-a="wdone" data-k="wd">${r.a && r.a.trim() ? 'Mark my answer' : 'Skip to the marks'}</button></footer></div>
        <aside class="aide">${plan.length ? `<details ${r.planOpen ? 'open' : ''} data-plan><summary class="hi">${I('lightbulb', 'warm')}Stuck? Show a plan</summary>${plan.length > 1 ? `<ol class="gsteps">${plan.map(x => `<li><div>${esc(x)}</div></li>`).join('')}</ol>` : `<p>${q.plan}</p>`}</details>` : ''}<div class="lock"><b class="hi">${I('key', 'warm')}${pts.length ? pl(pts.length, 'marking point') : 'Model answer'}</b><p>You see ${pts.length > 1 ? 'them' : 'it'} after you’ve had a go.</p></div></aside></div>`;
    else box.innerHTML = `<div class="dskg two"><section class="mine"><h2 class="hi">${I('pencil-simple', 'warm')}Your answer</h2>${r.a && r.a.trim() ? `<div class="ans">${esc(r.a).replace(/\n/g, '<br>')}</div>` : '<p class="quiet-t">You didn’t write one this time.</p>'}<button class="lnk" data-a="wedit">${r.a && r.a.trim() ? 'Edit it' : 'Write one now'}</button>${q.model ? `<details class="try" style="margin-top:1rem"><summary>Model answer</summary><div class="notes">${K.clean(q.model)}</div></details>` : ''}</section>
        <section class="marks"><h2 class="hi">${I('check-circle', 'warm')}What earns the marks${pts.length ? `<span class="n num">${n} of ${pts.length}</span>` : ''}</h2>${pts.length ? `<p class="quiet-t">Tick what your answer covers.</p><div class="rub">${pts.map((p, i) => `<label class="${(r.pts || []).includes(i) ? 'on' : ''}"><input type="checkbox" data-pt="${i}" data-k="p${i}" ${(r.pts || []).includes(i) ? 'checked' : ''}><span>${looksMath(p) ? math(p) : tight(p)}</span></label>`).join('')}</div>` : ''}<p class="q1">So, how did it go?</p><div class="acts" style="margin-top:.5rem">${[[0, 'Missed it'], [.5, 'Partly there'], [1, 'Got it']].map(([v, t]) => `<button class="btn pk" data-a="self" data-v="${v}" data-k="s${v}" aria-pressed="${r.self === v}">${t}</button>`).join('')}</div><p class="note2">${srcLine(q)}</p></section></div>`;
  }

  /* ───────── dialogs ───────── */
  function open(id, html, from) { const d = $('#' + id); clearTimeout(d._t); d.classList.remove('bye'); d.innerHTML = html; d._from = from || document.activeElement; if (!d.open) d.showModal(); glides(d); return d; }
  function close(d) { if (!d || !d.open || d.classList.contains('bye')) return; const end = () => { d.classList.remove('bye'); d.close(); if (d._from && d._from.isConnected) d._from.focus({ preventScroll: true }); }; if (calm()) return end(); d.classList.add('bye'); d._t = setTimeout(end, 200); }
  const closeAll = () => $$('#app dialog[open]').forEach(d => { clearTimeout(d._t); d.classList.remove('bye'); d.close(); });
  const dialogs = () => $$('#app dialog').forEach(d => { d.addEventListener('cancel', e => { e.preventDefault(); close(d); }); d.addEventListener('mousedown', e => { if (e.target === d) close(d); }); });
  const dh = t => `<header><h2>${t}</h2><button class="ic" data-a="close" aria-label="Close">${I('x', 'plain')}</button></header>`;
  const ask = (t, p, b) => open('dlg', `${dh(t)}<div class="bd"><p>${p}</p></div><footer><button class="btn bare" data-a="close">${b[2] || 'Cancel'}</button><button class="btn ${b[3] || 'pri'}" data-a="${b[0]}">${b[1]}</button></footer>`);

  /* build a set */
  const B = { ch: [], type: [], src: [], skill: [], diff: [], st: 'all', n: 20 };
  const bList = () => K.QS.filter(q => (B.ch.length ? B.ch.includes(q.ch) : K.inScope(q.ch)) && (!B.type.length || B.type.includes(q.type)) && (!B.src.length || B.src.includes(q.origin)) && (!B.skill.length || B.skill.includes(q.skill)) && (!B.diff.length || B.diff.includes(String(q.diff))) && K.SETS[B.st][1](q));
  function drawBuild(fresh) {
    const keep = $('#dlg .bd'), y = keep ? keep.scrollTop : 0, tl = Object.keys(K.TYPE).filter(t => K.QS.some(q => q.type === t)), kl = [...new Set(K.QS.map(q => q.skill).filter(Boolean))].sort(), dl = ['1', '2', '3'].filter(d => K.QS.some(q => String(q.diff) === d)), sl = (C.sources || []).filter(s => K.QS.some(q => (q.origin) === s.id)), n = bList().length;
    const ch = (k, items) => `<div class="chips">${items.map(([v, t]) => `<button type="button" data-a="bt" data-g="${k}" data-v="${v}" data-k="${k + v}" aria-pressed="${Array.isArray(B[k]) ? v === '' ? !B[k].length : B[k].includes(v) : B[k] === v}">${t}</button>`).join('')}</div>`, all = l => [['', 'All']].concat(l), nx = B.type.length + B.src.length + B.skill.length + B.diff.length, fk = document.activeElement && document.activeElement.dataset.k;
    const html = `${dh('Build your own set')}<div class="bd"><fieldset><legend class="hi">${I('book-open-text', 'warm')}From</legend>${ch('ch', all(K.chOn().map(c => [c.id, esc(c.n + '. ' + (c.short || c.title))])))}</fieldset><fieldset><legend class="hi">${I('target', 'warm')}Which questions</legend>${ch('st', [['all', 'Any'], ['new', 'Not seen yet'], ['miss', 'Mistakes and guesses'], ['due', 'Due for review']])}</fieldset><fieldset style="margin:0"><legend class="hi">${I('stack', 'warm')}How many</legend>${seg('bn', 'bn', [[10, 10], [20, 20], [40, 40], [0, 'All']], B.n, { label: 'How many' })}</fieldset><details class="try more1" ${B.open || nx ? 'open' : ''} data-more><summary>Type, source and level${nx ? ', ' + nx + ' chosen' : ''}</summary>${tl.length > 1 ? `<fieldset><legend class="hi">${I('list-bullets', 'warm')}Type</legend>${ch('type', all(tl.map(t => [t, K.TYPE[t]])))}</fieldset>` : ''}${sl.length > 1 ? `<fieldset><legend class="hi">${I('stack', 'warm')}Source</legend>${ch('src', all(sl.map(s => [s.id, esc(s.label)])))}</fieldset>` : ''}${kl.length > 1 ? `<fieldset><legend class="hi">${I('compass', 'warm')}Skill</legend>${ch('skill', all(kl.map(x => [esc(x), esc(x)])))}</fieldset>` : ''}${dl.length > 1 ? `<fieldset><legend class="hi">${I('graduation-cap', 'warm')}Level</legend>${ch('diff', all(dl.map(d => [d, { 1: 'Easy', 2: 'Medium', 3: 'Hard' }[d]])))}</fieldset>` : ''}</details></div><footer><span role="status">${n ? `${B.n && n > B.n ? `${nf(B.n)} of the ${nf(n)} that match` : `${nf(n)} ${n === 1 ? 'question matches' : 'questions match'}`}` : 'Nothing matches. Clear a filter.'}</span><button class="btn pri" data-a="bgo" ${n ? '' : 'disabled'}>Start ${n ? nf(B.n ? Math.min(B.n, n) : n) : ''}</button></footer>`;
    if (fresh) open('dlg', html); else { $('#dlg').innerHTML = html; glides($('#dlg')); } $('#dlg .bd').scrollTop = y; if (fk) { const f = $(`#dlg [data-k="${fk}"]`); if (f) f.focus(); }
  }

  /* settings */
  /* DESIGN.md 5.13 and 12.2: two panes from 720 px, a list that drills in on phones */
  const wideSet = () => innerWidth >= 720; let setG = null, evEdit = null, pend = null, armed = '', net = null, joinErr = '', busyNet = '';
  const seen = () => Object.keys(P().q).filter(id => K.rec(id)).length, S = core.Settings;
  const syncNow = () => { const u = U().sync, s = core.Sync.state(); return !s.ep || !s.can ? 'none' : u && u.code ? (s.gone ? 'gone' : s.last.state === 'err' ? 'err' : 'on') : 'off'; };
  function setGroups() {
    const e = K.exam(), pc = K.pace(), n = C.chapters.filter(c => K.inScope(c.id)).length, pal = S.palette.find(p => p[1] === S.accent()), th = { light: 'Light', dark: 'Dark', auto: 'Device' }[S.theme()], sy = syncNow(), cutQ = (U().offT || []).length + (U().offS || []).length;
    return [['exam', 'calendar-blank', 'Exam and pace', (e ? (e.D < 0 ? 'Passed, ' : fdate(e.date, { day: 'numeric', month: 'short' }) + ', ') : 'No date, ') + (pc.off ? 'no daily goal' : pc.goal + ' a day')], ['scope', 'stack', 'What’s included', (n === C.chapters.length ? 'All ' + pl(n, cw().toLowerCase()) : n + ' of ' + pl(C.chapters.length, cw().toLowerCase())) + (cutQ ? ', filtered' : '')], ['look', 'text-aa', 'Appearance', th + ', ' + (pal ? pal[0] : 'course colour') + ', ' + S.scale() + '%'], ['study', 'target', 'Practice', U().shufO === false ? 'Answers in fixed order' : 'Answers shuffled'], ['data', sy === 'on' ? 'cloud-check' : sy === 'err' || sy === 'gone' ? 'cloud-slash' : 'download-simple', sy === 'none' ? 'Backup' : 'Sync and backup', sy === 'on' ? 'Synced' : sy === 'gone' ? 'Code no longer works' : sy === 'err' ? 'Will retry' : seen() ? pl(seen(), 'answer') + ' on this device' : 'Nothing saved yet'], ['about', 'info', 'About', C.code || '']];
  }
  const bigEnough = () => core.Pace.goal().mode === 'sprint' || K.pool().length > 70;
  const lab = (ic, t) => `<h4 class="hi">${I(ic, 'warm')}${t}</h4>`;
  const sw = (a, on, t, d) => `<div class="swr"><div><b id="sw-${a}">${t}</b><p>${d}</p></div><button type="button" class="swt" role="switch" aria-checked="${!!on}" aria-labelledby="sw-${a}" data-a="${a}" data-k="${a}"></button></div>`;
  const KINDS = Object.entries(core.Events.kinds);
  function evForm(e) {
    return `<form class="evf" data-f="ev" data-id="${e.id || ''}"><label class="f">Date<input type="date" id="evd" required value="${e.date || ''}" data-k="evd"></label><label class="f">Kind<select id="evk" data-k="evk">${KINDS.map(([k, t]) => `<option value="${k}" ${k === (e.kind || 'final') ? 'selected' : ''}>${t}</option>`).join('')}</select></label><label class="f">Name, if you want one<input type="text" id="evl" maxlength="40" value="${esc(e.label || '')}" data-k="evl"></label><label class="f">Time, if you want one<input type="text" id="evt" maxlength="30" placeholder="e.g. 6:30 PM – 8:00 PM" value="${esc(e.time || '')}" data-k="evt"></label>${C.chapters.length > 1 ? `<fieldset><legend>Covers</legend><div class="chips">${C.chapters.map(c => `<button type="button" data-a="evch" data-v="${c.id}" data-k="evc${c.id}" aria-pressed="${!e.chapters || e.chapters.includes(c.id)}">${esc(c.n)}. ${esc(c.short || c.title)}</button>`).join('')}</div></fieldset>` : ''}<div class="row"><button class="btn pri">Save</button><button type="button" class="btn bare" data-a="evx">Cancel</button>${e.id ? `<span class="grow"></span><button type="button" class="btn bare danger" data-a="evdel" data-v="${e.id}">Delete</button>` : ''}</div></form>`;
  }
  function syncPane() {
    const s = syncNow(), u = U().sync, st = core.Sync.state(); if (s === 'none') return `<p class="note2" style="margin:0 0 1.25rem">${st.ep ? 'Sync works when the app is opened from its web address.' : 'This course has no sync.'} Use a backup file to move your progress.</p>`;
    const err = joinErr ? `<p class="m bad" role="alert">${joinErr}</p>` : '';
    if (s === 'on' || s === 'err' || s === 'gone') return `${lab('cloud-check', 'Sync')}${s === 'gone' ? '<p>This code no longer exists on the server. Your progress on this device is safe. Create a new code to carry on.</p>' : `<div class="codeb"><b class="num">${esc(u.code)}</b><button class="btn" data-a="scopy">${I('copy')}Copy</button></div><p class="note2">Enter this code on your other devices. Anyone who has it can see and change this progress.</p><p class="note2" id="syst" role="status">${esc(st.last.msg || 'Synced')}</p>`}${err}<div class="row">${s === 'gone' ? `<button class="btn pri" data-a="snew" ${busyNet ? 'disabled' : ''}>Create a new code</button>` : `<button class="btn" data-a="snow">${I('arrows-clockwise')}Sync now</button>`}<button class="btn bare" data-a="soff">Turn off</button></div>`;
    return `${lab('cloud-check', 'Sync')}<p>Keep phone and laptop in step with a private code. No account needed.</p>${net === false ? `<div class="ask"><b>Sync isn’t answering right now.</b><p>Your answers are safe on this device. Use a backup file below, or try again later.</p><div class="row"><button class="btn" data-a="sprobe">${I('arrows-clockwise')}Try again</button></div></div>` : `<div class="row"><button class="btn" data-a="snew" ${busyNet ? 'disabled' : ''}>${busyNet === 'new' ? 'Creating…' : 'Create a sync code'}</button></div><form class="join" data-f="join"><label class="f" for="jc">Have a code already?</label><div class="row" style="margin-top:.375rem"><input type="text" id="jc" data-k="jc" placeholder="XXXX-XXXX-XXXX" maxlength="16" autocomplete="off" autocapitalize="characters" spellcheck="false" ${joinErr ? 'aria-invalid="true"' : ''}><button class="btn" ${busyNet ? 'disabled' : ''}>${busyNet === 'join' ? 'Checking…' : 'Use code'}</button></div>${err}</form>`}`;
  }
  const PANE = {
    exam: () => { const l = core.Events.list(), pc = K.pace(), g = core.Pace.goal(), offD = core.Events.off(), row = e => { const D = core.Events.days(e); return `<button type="button" class="evr ${D < 0 ? 'past' : ''}" data-a="eved" data-v="${e.id}" data-k="ev${e.id}"><span><b>${esc(core.Events.name(e))}</b><span class="num">${fdate(e.date, { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric' })}${e.time ? ' · ' + esc(e.time) : ''}${e.chapters ? ', ' + pl(e.chapters.length, cw().toLowerCase()) : ''}</span></span><span class="num">${D < 0 ? 'Passed' : D === 0 ? 'Today' : D === 1 ? 'Tomorrow' : D + ' days'}</span>${I('pencil-simple')}</button>`; };
      return `${lab('calendar-blank', 'Exam dates')}${offD ? '<p>Dates are off. There is no countdown, only your daily goal.</p>' : evEdit ? evForm(evEdit) : `${l.length ? `<div class="evs">${l.map(row).join('')}</div>` : '<p>No dates yet. Add one and the daily goal is worked out for you.</p>'}<div class="row"><button class="btn" data-a="evadd">${I('plus')}Add a date</button></div>`}${evEdit ? '' : sw('evoff', !offD, 'Use exam dates', 'Off means you study at your own pace.')}
      ${lab('target', 'Questions a day')}${seg('goal', 'goal', [['auto', 'Automatic'], ['light', '10'], ['sprint', '35'], ['custom', 'My own'], ['off', 'No goal']].filter(x => x[0] !== 'sprint' || bigEnough()), g.mode, { label: 'Questions a day' })}${g.mode === 'custom' ? `<label class="f" style="max-width:9rem">How many<input type="number" id="gn" min="5" max="200" value="${g.n}" data-k="gn" inputmode="numeric"></label>` : ''}<p class="note2">${g.mode === 'off' ? 'No target and no countdown bar. Home still shows what you answer each day.' : g.mode === 'auto' ? (pc.D > 2 ? `Worked out from your exam date: ${pc.goal} a day finishes everything by ${fdate(pc.end < K.addDays(now(), pc.D - 2) ? pc.end : K.addDays(now(), pc.D - 2), { weekday: 'long', day: 'numeric', month: 'long' })}.` : `Set to ${pc.goal} a day.`) : pc.D > 1 && pc.need > pc.goal ? `${pc.goal} a day. ${pc.need} a day would cover everything before the exam.` : `${pc.goal} a day.`}</p>`; },
    scope: () => { const box = (k, l) => `<div class="checkl">${l.map(x => `<label><input type="checkbox" data-in="${k}" value="${esc(x.id)}" data-k="${k}${esc(x.id)}" ${x.on ? 'checked' : ''}><span>${x.t}</span><span class="n num">${nf(x.n)}</span></label>`).join('')}</div>`, so = S.sources(), ty = S.types(); return `<p>What you leave out stays readable, but it isn’t counted or practised. The numbers are questions.</p>${lab('book-open-text', cw() + 's')}${box('off', S.chapters().map(c => ({ id: c.id, on: c.on, n: c.qCount, t: esc(c.n) + '. ' + c.title })))}${so.length > 1 ? lab('stack', 'Question sources') + box('offS', so.map(x => ({ id: x.id, on: x.on, n: x.n, t: esc(x.label) }))) : ''}${ty.length > 1 ? lab('list-bullets', 'Question types') + box('offT', ty.map(x => ({ id: x.id, on: x.on, n: x.n, t: K.TYPE[x.id] || esc(x.label) }))) : ''}`; },
    look: () => { const own = S.courseAccent(), pal = [['Course', own, '']].concat(S.palette.filter(p => p[1].toLowerCase() !== String(own).toLowerCase()).map(p => [p[0], p[1], p[1]])); return `${lab(isDark() ? 'moon' : 'sun', 'Theme')}${seg('theme', 'thset', [['light', 'Light'], ['dark', 'Dark'], ['auto', 'Device']], S.theme(), { label: 'Theme' })}${lab('palette', 'App colour')}<div class="sws" role="group" aria-label="App colour">${pal.map(p => `<button data-a="acc" data-v="${p[2]}" data-k="ac${p[0]}" aria-pressed="${(S.accent() || '') === p[2]}" style="--c:${p[1]}"><i>${I('check', 'plain')}</i>${p[0]}</button>`).join('')}</div>${lab('text-aa', 'Text size')}${seg('scale', 'scale', S.fsSteps.map(n => [n, n + '%']), S.scale(), { label: 'Text size' })}<p class="prev">${esc(K.strip((K.SECS.find(s => s.lede) || {}).lede).split(/(?<=[.!?])\s/)[0] || 'The page changes as you choose.')}</p>`; },
    study: () => sw('shufo', U().shufO !== false, 'Shuffle answers', 'Options change places each visit, so you learn the answer and not its letter.') + (!navigator.vibrate || matchMedia('(hover:hover)').matches ? '' : sw('vib', U().vib !== false, 'Vibrate on answers', 'A short buzz when you check, on phones that support it.')),
    data: () => { const n = seen(); return `${syncPane()}${lab('download-simple', 'Backup file')}<p>Holds your answers and settings, never your sync code.</p>${pend ? `<div class="ask"><b>This file holds ${esc(core.Backup.what(pend))}.</b><p>${pend.stale ? `${pl(pend.stale, 'answer')} in it ${pend.stale === 1 ? 'is' : 'are'} older than your last erase, so merging leaves ${pend.stale === 1 ? 'it' : 'them'} out.` : 'Merge keeps the newest answer to each question.'} Replace swaps everything here for the file${U().sync ? ', on every synced device' : ''}.</p><div class="row"><button class="btn ${pend.stale ? '' : 'pri'}" data-a="bmerge" data-k="bm">Merge</button><button class="btn ${pend.stale ? 'pri' : ''}" data-a="brep">Replace</button><button class="btn bare" data-a="bno">Cancel</button></div></div>` : `<div class="row"><button class="btn" data-a="export">${I('download-simple')}Export a backup</button><button class="btn" data-a="import">${I('upload-simple')}Import a backup</button></div>`}
      <div class="danger-z">${lab('trash', 'Erase your progress')}<p>Questions and notes always stay.</p>${U().sync ? '<p>This also erases it on every synced device.</p>' : ''}<div class="evs">${S.resetScopes().filter(x => x.n).map(x => `<div class="evr"><span><b>${esc(x.t.replace(/^Answers: /, 'Your answers: '))}</b><span class="num">${x.k === 'mocks' ? pl(x.n, 'mock') : x.k === 'cards' ? pl(x.n, 'card') : x.k === 'flags' ? pl(x.n, 'flag') : pl(x.n, 'answer')}</span></span><button class="btn bare danger" data-a="wipe" data-v="${esc(x.k)}" data-k="w${esc(x.k)}">${armed === x.k ? 'Tap again to erase' : 'Erase'}</button></div>`).join('') || '<p>Nothing to erase yet.</p>'}</div>${n ? '<div class="row"><button class="btn danger" data-a="erase">Erase everything</button></div>' : ''}</div>`; },
    about: () => { const cr = C.credits, who = cr ? [cr.lecturer].concat(cr.contributors || []).filter(x => x && x.name) : [], ins = core.Install.state(); return `<p class="ab"><b>${esc(C.title || C.code)}</b>${nf(S.chapters().reduce((a, c) => a + c.qCount, 0))} questions in ${pl(K.SECS.length, 'section')}${C.updated && Date.parse(String(C.updated).replace(' ', 'T')) < now() ? ', updated ' + fdate(String(C.updated).replace(' ', 'T'), { day: 'numeric', month: 'long', year: 'numeric' }) : ''}</p>${ins.web || ins.standalone ? lab('device-mobile', 'Install') + (ins.standalone ? '<p>You’re using the installed app.</p>' : ins.captured ? `<p>Opens full screen, works offline and keeps your progress safer.</p><div class="row"><button class="btn" data-a="install">${I('download-simple')}Install</button></div>` : `<p>${ins.kind === 'ios' ? 'In Safari, tap <b>Share</b>, then <b>Add to Home Screen</b>.' : ins.kind === 'inapp' ? 'Open this page in Safari or Chrome first, then add it to your home screen.' : 'Use your browser’s menu and choose <b>Install app</b> or <b>Add to Home Screen</b>.'} It then opens full screen and works offline.</p>`) : ''}${C.howto ? `<details class="try" style="margin-top:1.25rem"><summary>How to use this course</summary><div>${K.clean(C.howto)}</div></details>` : ''}${who.length ? lab('users-three', 'Credits') + `<dl class="cred">${who.map(x => `<div><dt>${esc(x.name)}</dt><dd>${esc(x.role || '')}</dd></div>`).join('')}</dl>` : ''}${cr && cr.note ? `<p class="note2">${esc(cr.note)}</p>` : ''}<div class="row"><button class="btn" data-a="tour">${I('arrows-clockwise')}Replay the setup tour</button>${C.attribution === false ? '' : `<a class="btn bare" href="https://github.com/ananas-wonders/revision-kit" target="_blank" rel="noopener">${I('github-logo')}About Revision Kit</a>`}</div><p class="note2 num">Engine ${esc(S.version)}${C.build ? ', build ' + esc(C.build) : ''}</p>`; }
  };
  function drawSet(fresh, at) {
    const d = $('#set'), gs = setGroups(), w = wideSet(); if (fresh) { setG = at && gs.some(g => g[0] === at) ? at : w ? gs[0][0] : null; evEdit = null; pend = null; joinErr = ''; if (syncNow() === 'off') core.Sync.probe().then(p => { net = p.ok; if (!p.ok && setG === 'data' && $('#set').open) drawSet(); }); } if (w && !setG) setG = gs[0][0];
    const pane0 = $('.sp', d), y = pane0 ? pane0.scrollTop : 0, fk = document.activeElement && d.contains(document.activeElement) && (document.activeElement.dataset.k || document.activeElement.id), g = gs.find(x => x[0] === setG);
    const list = `<nav class="sl" aria-label="Settings">${w ? '<h2>Settings</h2>' : ''}${gs.map(([k, ic, t, v]) => `<button type="button" data-a="setgo" data-v="${k}" data-k="g${k}" ${k === setG ? 'aria-current="true"' : ''}><span class="si">${I(ic, 'warm')}</span><span class="tx"><b>${t}</b><span class="num">${esc(v)}</span></span>${w ? '' : I('caret-right', 'plain')}</button>`).join('')}</nav>`;
    const x = `<button class="ic" data-a="close" data-k="x" aria-label="Close settings">${I('x', 'plain')}</button>`, pane = g ? `<section class="sd" aria-labelledby="sdT"><header>${w ? '' : `<button class="ic" data-a="setback" aria-label="All settings">${I('arrow-left', 'plain')}</button>`}<h3 id="sdT" tabindex="-1">${g[2]}</h3>${x}</header><div class="sp">${PANE[setG]()}</div></section>` : '';
    const html = w ? list + pane : g ? pane : `<section class="sd"><header><h3>Settings</h3>${x}</header><div class="sp np">${list}</div></section>`;
    if (fresh) { open('set', html); const f = $(`#set [data-k="g${setG}"]`) || $('#sdT'); if (f) f.focus(); } else { d.innerHTML = html; glides(d); const p = $('.sp', d); if (p) p.scrollTop = y; const f = fk && ($(`#set [data-k="${fk}"]`) || document.getElementById(fk)); if (f) f.focus({ preventScroll: true }); }
  }
  function setGo(k) { evEdit = null; pend = null; joinErr = ''; armed = ''; const fwd = k && !wideSet(); setG = k; drawSet(); const p = $('#set .sp'); if (p) { p.scrollTop = 0; if (!calm()) p.animate([{ opacity: 0, transform: wideSet() ? 'translateY(6px)' : `translateX(${fwd ? 24 : -24}px)` }, { opacity: 1, transform: 'none' }], { duration: 240, easing: 'cubic-bezier(.22,1,.36,1)' }); } if (!wideSet()) { const f = k ? $('#sdT') : $('#set nav button'); f && f.focus(); } }
  const after = m => { K.touch(); if ($('#set').open) drawSet(); redraw(); if (m) toast(m); };

  /* search */
  let hits = [], sel = 0, fixed = '';
  function openFind(from, v) {
    const d = $('#find'), r = from && from.getBoundingClientRect && from.offsetWidth ? from.getBoundingClientRect() : null;
    open('find', `<div class="fh">${I('magnifying-glass')}<input type="search" id="fq" role="combobox" aria-expanded="true" aria-controls="hits" aria-autocomplete="list" placeholder="Search ${esc(C.shortTitle || C.title)}" aria-label="Search the course" autocomplete="off" spellcheck="false" enterkeyhint="go"><button class="ic" data-a="close" aria-label="Close search">${I('x', 'plain')}</button></div><div class="hits" id="hits" role="listbox" aria-label="Results"></div>`, from); $('#fq').value = v || ''; drawHits(); $('#fq').focus();
    if (r && !calm()) { const t = d.getBoundingClientRect(); d.style.setProperty('--ox', '0px'); d.animate([{ transform: `translate(${r.left - t.left}px,${r.top - t.top}px) scale(${r.width / t.width},${r.height / t.height})`, opacity: .2 }, { opacity: 1, offset: .4 }, { transform: 'none' }], { duration: 360, easing: 'cubic-bezier(.22,1,.36,1)' }); $$(':scope>*', d).forEach(x => x.animate([{ opacity: 0 }, { opacity: 0, offset: .35 }, { opacity: 1 }], { duration: 360 })); }
  }
  /* the engine's own search (spelling, abbreviations, word forms), sorted into where each hit opens */
  /* a formula card has no page of its own: it opens the formula, or the section that teaches it */
  const looksLike = (f, c) => { const a = K.strip(f.name).toLowerCase(), b = K.strip(c.front).toLowerCase().replace(/\s*\(.*\)/, ''); return a.includes(b) || b.includes(a) || K.strip(f.f).toLowerCase().startsWith(b); };
  function lookup(v) {
    const sec = v.toLowerCase().replace(/^§\s*/, '').replace('-', '.'), out = [], res = core.Search.run(v), put = (k, h) => { if (!out.some(o => o.go === h.go && o.k === k)) out.push(Object.assign({ k, w: '', x: '' }, h)); };
    fixed = (res.fixed || []).join(', '); K.SECS.forEach(s => { if (K.no(s) === sec) put('Sections', { t: K.strip(s.title), x: K.strip(s.lede), go: '#/read/' + s.id, w: K.no(s) }); });
    const byT = (l, k, t) => (l || []).find(x => K.strip(x[k]) === t);
    res.hits.slice(0, 160).forEach(({ it }) => {
      const tx = core.Search.textOf(it);
      if (it.k === 'note') { const s = it.anchor ? K.findSec(it.anchor.replace(/^s-/, '')) : K.SECS.find(z => z.ch === it.ch); if (!s) return; const sub = (it.title.split(' › ')[1] || '').trim(), b = sub && s.beats.find(z => K.strip(z.title) === sub); put(b ? 'In the notes' : 'Sections', { t: b ? sub : K.strip(s.title), x: b ? tx || K.strip(s.title) : [tx, K.strip(s.lede), chWord(K.CH[s.ch])].find(x => x && x !== K.strip(s.title)), go: '#/read/' + s.id + (b ? '/' + b.id : ''), w: K.no(s) }); }
      else if (it.k === 'card') { const c = K.CARD[it.id]; if (c && c.kind === 'formula') { const f = ((C.formulas || {}).items || []).find(x => x.sec === c.sec && looksLike(x, c)); if (f) put('Formulas', { t: K.strip(f.name), x: K.strip(f.f), go: '#/formulas/formulas/' + f.id, w: f.sec ? K.no(f.sec) : '' }); else if (c.sec) put('In the notes', { t: it.title, x: K.strip(c.back), go: '#/read/' + c.sec, w: K.no(c.sec) }); } else if (c) put(c.kind === 'trap' ? 'Traps' : C.cardsLabel || 'Key ideas', { t: it.title, x: K.strip(c.back), go: '#/formulas/' + (c.kind === 'trap' ? 'traps' : 'ideas') + '/' + c.id, w: c.sec ? K.no(c.sec) : '', ic: c.kind === 'trap' ? 'warning' : 'lightbulb' }); }
      else if (it.k === 'q') { const q = K.Q[it.id]; if (q) put('Questions', { t: it.title, x: K.TYPE[q.type], go: '#/one/' + q.id, w: K.so(q) ? K.no(K.so(q)) : '' }); }
      else if (it.kind === 'Formula') { const f = byT((C.formulas || {}).items, 'name', it.title); if (f) put('Formulas', { t: it.title, x: K.strip(f.f), go: '#/formulas/formulas/' + f.id, w: f.sec ? K.no(f.sec) : '' }); }
      else if (it.kind === 'Symbol') { const i = ((C.formulas || {}).symbols || []).findIndex(z => K.strip(z.sym) + ' · ' + K.strip(z.name || z.means) === it.title); if (i >= 0) put('Symbols', { t: it.title.replace(' · ', ', '), x: tx, go: '#/formulas/symbols/sy' + i }); }
      else if (it.kind === 'Framework') { const f = byT((C.frameworks || {}).items, 'title', it.title); if (f) put(C.frameworks.label || 'Methods', { t: it.title, x: K.strip(f.summary), go: '#/methods/' + f.id, ic: 'compass' }); }
      else if (it.kind === 'Past paper') put(C.papers.label || 'Past papers', { t: it.title, x: tx, go: '#/papers', ic: 'exam' });
      else if (it.kind === 'Essay verb') put(C.essay.label || 'Written answers', { t: it.title, x: tx, go: '#/written/guide', ic: 'note-pencil' });
      else { const p = has.written && C.essay.prompts.find(z => K.strip(z.prompt).slice(0, 60) === it.title.slice(0, 60)); if (p) put(C.essay.label || 'Written answers', { t: it.title, x: K.strip(p.plan), go: '#/written/prompts/' + p.id, ic: 'note-pencil' }); }
    });
    return out;
  }
  const HI = { Sections: 'book-open-text', 'In the notes': 'list-bullets', Formulas: 'function', Symbols: 'sigma', Methods: 'compass', 'Key ideas': 'lightbulb', Traps: 'warning', Papers: 'exam', Questions: 'question', Recent: 'clock' };
  function mark(t, find) { let h = esc(t); const w = find.split(/\s+/).filter(x => x.length > 1).map(x => esc(x).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')); return w.length ? h.replace(new RegExp('(' + w.join('|') + ')', 'gi'), '<mark>$1</mark>') : h; }
  function drawHits() {
    const v = $('#fq').value.trim(), box = $('#hits'); sel = 0; let groups;
    if (!v) { const c = K.current(); const rec = (U().recent || []).slice(0, 5); groups = [rec.length ? ['Recent', rec] : null, ['Go to', [c && { t: K.strip(c.title), x: 'The section you’re reading', go: '#/read/' + c.id, w: K.no(c), k: 'Sections' }, K.QS.length && { t: 'Mixed practice', x: '20 questions', go: '#/run/smart/20', w: '', k: 'Questions' }].concat((refTabs().length ? [['#/formulas', 'notebook', 'Reference', refTabs().map(t => t[1]).join(', ')]] : []).concat(tools()).map(t => ({ t: t[2], x: t[3], go: t[0], w: '', ic: t[1] }))).filter(Boolean)]].filter(Boolean); }
    else { const res = lookup(v), m = new Map(); res.forEach(h => { if (!m.has(h.k)) m.set(h.k, []); m.get(h.k).push(h); }); groups = [...m].map(([k, l]) => [k, l.slice(0, k === 'Questions' ? 6 : 4), l.length]); }
    hits = groups.flatMap(g => g[1]); let i = 0;
    if (!v) fixed = ''; const mv = fixed || v; box.innerHTML = groups.length ? (fixed ? `<h3>No exact match. Showing “${esc(fixed)}”.</h3>` : '') + groups.map(([k, l, n]) => `<div role="group" aria-label="${k}"><h3>${k}${n > l.length ? ` <span class="num" style="font-weight:400">${l.length} of ${nf(n)}</span>` : ''}</h3>${l.map(h => `<button type="button" class="hit" role="option" id="h${i}" data-a="hit" data-v="${i}" aria-selected="${i++ === 0}">${I(h.ic || HI[h.k] || 'circle')}<span style="min-width:0"><span class="a">${mark(h.t, mv)}</span>${h.x ? `<span class="b">${mark(h.x, mv)}</span>` : ''}</span><span class="w num">${h.w || ''}</span></button>`).join('')}</div>`).join('') : `<p class="none"><b>Nothing for “${esc(v)}”</b>Try one word, a formula name, or a section number such as ${K.no(K.SECS[0])}.<span class="trys">${K.mine().slice(0, 4).map(s => `<button type="button" class="btn" data-a="go" data-v="#/read/${s.id}">${K.strip(s.title)}</button>`).join('')}</span></p>`;
    $('#fq').setAttribute('aria-activedescendant', hits.length ? 'h0' : '');
  }
  function selHit(n) { if (!hits.length) return; sel = (n + hits.length) % hits.length; $$('.hit').forEach((h, i) => h.setAttribute('aria-selected', i === sel)); const e = $('#h' + sel); e.scrollIntoView({ block: 'nearest' }); $('#fq').setAttribute('aria-activedescendant', 'h' + sel); }
  function goHit(i) { const h = hits[i]; if (!h) return; U().recent = [{ t: h.t, x: h.x && h.x.slice(0, 90), go: h.go, w: h.w, k: h.k, ic: h.ic }].concat((U().recent || []).filter(r => r.go !== h.go)).slice(0, 8); save(); const d = $('#find'); d._from = null; closeAll(); go(h.go); }

  /* ───────── actions ───────── */
  /* move the selection inside one control and leave the rest of the page alone */
  const press = b => { const g = b.closest('.seg'); $$('button', g).forEach(x => x.setAttribute('aria-pressed', x === b)); glide(g, g.dataset.gid); };
  const A = {
    nav: b => go('#/' + b.dataset.v), go: b => { const v = b.dataset.v; if (b.getAttribute('aria-disabled') === 'true') return; if (v === 'back') return history.length > 1 ? history.back() : go('#/practise'); if (innerWidth < 1080 && $('#toc').contains(b)) setToc(false); go(v); },
    setgo: b => setGo(b.dataset.v), setback: () => setGo(null),
    theme: () => { look(true, () => S.setTheme(isDark() ? 'light' : 'dark')); paintRail(); }, search: b => openFind(b, b.dataset.v), settings: b => { drawSet(true, b.dataset.v); $('#set')._from = b; }, close: b => close(b.closest('dialog')), skip: () => main.focus(),
    noexam: () => { core.Events.setOff(true); after(); toast('Exam dates are off', ['Undo', () => { core.Events.setOff(false); after(); }]); }, goal: b => { core.Pace.setGoal(b.dataset.v, K.pace().goal); after(); },
    evadd: () => { evEdit = { kind: 'final' }; drawSet(); const f = $('#evd'); f && f.focus(); }, eved: b => { evEdit = Object.assign({}, core.Events.list().find(e => e.id === b.dataset.v)); drawSet(); const f = $('#evd'); f && f.focus(); }, evx: () => { evEdit = null; drawSet(); }, evdel: b => { const o = core.Events.list().find(e => e.id === b.dataset.v); core.Events.remove(b.dataset.v); evEdit = null; after(); toast('Date deleted', ['Undo', () => { core.Events.add(o); after(); }]); },
    evch: b => { b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true'); if (!$('#set [data-a=evch][aria-pressed=true]')) { b.setAttribute('aria-pressed', true); toast('An exam covers at least one ' + cw().toLowerCase()); } }, evoff: () => { evEdit = null; core.Events.setOff(!core.Events.off()); after(); },
    thset: b => { look(true, () => S.setTheme(b.dataset.v)); drawSet(); paintRail(); }, acc: b => { S.setAccent(b.dataset.v || null); drawSet(); }, scale: b => { S.setScale(b.dataset.v); look(); Object.keys(last).forEach(k => k !== 'scale' && delete last[k]); drawSet(); glides(document); },
    shufo: () => { U().shufO = U().shufO === false; after(); }, vib: () => { U().vib = U().vib === false; save(); drawSet(); core.buzz(true); }, install: () => core.Install.go(), nok: () => { U().inappOk = 1; save(); $('#note').remove(); }, nlater: () => { core.Install.later(); $('#note').remove(); }, nlink: () => { const u = location.href.split('#')[0]; (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => toast('Link copied'), () => toast(u)); }, tour: () => { closeAll(); Setup.open({ step: 0 }); },
    export: () => { S.exportFile(); toast('Backup saved to your downloads'); }, import: () => core.Backup.pick(b => { if (b.error) return toast(b.error); pend = b; if (!seen()) return takeB(false); if ($('#set').open) { drawSet(); const f = $('#set [data-k=bm]'); f && f.focus(); } }), bmerge: () => takeB(false), brep: () => takeB(true), bno: () => { pend = null; drawSet(); },
    snew: () => net1('new'), snow: () => core.Sync.run(), soff: () => { const o = U().sync; core.Sync.off(); K.touch(); drawSet(); toast('Sync is off on this device', ['Undo', () => { U().sync = o; core.save(); core.Sync.run(); drawSet(); }]); }, scopy: () => { const c = U().sync.code; (navigator.clipboard ? navigator.clipboard.writeText(c) : Promise.reject()).then(() => toast('Code copied'), () => toast(c)); },
    wipe: b => { const k = b.dataset.v; if (armed !== k) { armed = k; drawSet(); clearTimeout(A._a); A._a = setTimeout(() => { armed = ''; if ($('#set').open) drawSet(); }, 4000); return; } armed = ''; const x = S.resetScopes().find(z => z.k === k); if (x) x.run(); after('Erased'); },
    erase: () => ask('Erase everything?', `${pl(seen(), 'answered question')}, your cards and your mock scores will be removed${U().sync ? ' from every synced device' : ''}. Your settings stay.`, ['erase2', 'Erase', 'Keep it', 'danger']), erase2: () => { const o = core.Backup.parse(JSON.stringify(core.Backup.data())), p = P(), u = U(), keep = { beats: u.beats, pos: u.pos, wr: u.wr, lastSec: u.lastSec }; p.q = {}; p.cards = {}; p.mocks = []; p.seen = {}; p.resetAt = core.now(); Object.assign(u, { mock: null, run: null, rv: null, tgt: null, beats: {}, pos: {}, wr: {}, lastSec: null }); RN = null; Object.keys(X).forEach(k => delete X[k]); K.touch(true); closeAll(); go('#/home'); toast('Progress erased', ['Undo', () => { core.Backup.apply(o, true); Object.assign(U(), keep); K.touch(true); go('#/home'); }]); },
    secf: b => { secF = b.dataset.v; redraw(); }, toc: () => setToc(!$('#toc').classList.contains('on')), beat: b => { const el = document.getElementById(b.dataset.v); scrollTo({ top: el.getBoundingClientRect().top + scrollY - 88, behavior: calm() ? 'auto' : 'smooth' }); history.replaceState(null, '', '#/read/' + RD.s.id + '/' + b.dataset.v); R.key = location.hash; },
    nextcheck: () => { const id = K.checksOf(RD.s).find(id => !K.rec(id)), e = id && $(`[data-ctx="c:${id}"]`); if (e) { e.scrollIntoView({ block: 'center', behavior: calm() ? 'auto' : 'smooth' }); const f = $('button,input', e); f && f.focus({ preventScroll: true }); } else if (id) go('#/one/' + id); },
    zoom: b => { const f = b.closest('figure'); open('box', `<button class="ic" data-a="close" aria-label="Close">${I('x', 'plain')}</button>` + (() => { const c = f.cloneNode(true); $$('.zoom', c).forEach(x => x.remove()); const w = $('.fig-w', c), n = $('.fig-n', c); if (w && n) (innerWidth < 720 && innerHeight > innerWidth ? w : n).remove(); return c.innerHTML; })()); },
    flip: b => { b.classList.remove('lean'); b.style.removeProperty('--rx'); b.style.removeProperty('--ry'); const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', on); const f = $$('.face', b); f[0].setAttribute('aria-hidden', on); f[1].setAttribute('aria-hidden', !on); },
    step: b => { const c = ctxOf(b), x = X[c].r; x.st = (x.st || 0) + 1; persistDraft(c); paintQ(c, 'stp'); }, sprobe: () => core.Sync.probe().then(p => { net = p.ok; if ($('#set').open) drawSet(); if (!p.ok) toast('Still no answer. Your progress is safe here.'); }), turn: b => { const w = b.closest('[data-deck]'); A.flip($('.flip', w)); const f = $('[data-a=rate][data-v="1"]', w); f && f.focus({ preventScroll: true }); }, rate: b => { const w0 = b.closest('[data-deck]'), f0 = $('.flip', w0); if (f0.getAttribute('aria-pressed') !== 'true') return A.turn(b); const d = DK[b.dataset.k]; P().cards[d.ids[d.i]] = { k: +b.dataset.v, t: core.now() }; K.touch(true); d.i++; const v = b.dataset.v, w = b.closest('[data-deck]'); paintDeck(b.dataset.k, 1); const f = $('.turn', w) || $('button', w); f && f.focus({ preventScroll: true }); }, dstep: b => { DK[b.dataset.k].i += +b.dataset.v; const w = b.closest('[data-deck]'); paintDeck(b.dataset.k, +b.dataset.v); const f = $(`[data-a=dstep][data-v="${b.dataset.v}"]`, w); f && f.focus({ preventScroll: true }); }, dagain: b => { const d = DK[b.dataset.k], left = d.ids.filter(id => !K.cardOK(id)); if (b.dataset.k === 'cards' && left.length) d.ids = left; d.i = 0; d.all = false; if (b.dataset.k === 'keep' && left.length) d.ids = left.concat(d.ids.filter(x => !left.includes(x))); paintDeck(b.dataset.k, 1); }, cardf: b => { cardF = b.dataset.v; redraw(); },
    opt: b => { const c = ctxOf(b), { q, r } = X[c], i = +b.dataset.v; if (r.done) return; if (q.type === 'multi') { r.a = r.a || []; r.a = r.a.includes(i) ? r.a.filter(x => x !== i) : r.a.concat(i); } else r.a = i; persistDraft(c); $$(`[data-ctx="${c}"] .opt`).forEach(o => { const j = +o.dataset.v; o.setAttribute('aria-checked', q.type === 'multi' ? r.a.includes(j) : j === i); }); syncCheck(c); },
    guess: b => { const c = ctxOf(b), r = X[c].r; r.g = !r.g; persistDraft(c); b.setAttribute('aria-pressed', r.g); }, check: b => checkQ(ctxOf(b)), retry: b => { const c = ctxOf(b); X[c].r = {}; paintQ(c, 'o0'); }, self: b => {
      const c = ctxOf(b), x = X[c], v = +b.dataset.v, had = x.r.self != null, m = M(); x.r.self = x.r.res = v;
      const rq = c.startsWith('p:') ? { id: 'es:' + x.q.id } : x.q;
      if (had) { const p = P().q[rq.id]; if (p) { core.record(rq, { txt: x.r.a || '', r: v }, v, false); p.n--; K.touch(true); } } else K.record(rq, { txt: x.r.a || '', r: v }, v, false);
      if (c.startsWith('p:')) persistDraft(c); paintQ(c, 's' + v); if (x.mode === 'run') { trackRun(); saveRun(); }
      if (x.mode === 'review' && R.view === 'mock' && m && m.done) { m.resp[x.q.id] = { txt: x.r.a || '', r: v }; core.Mock.log(); K.touch(true); const o = $$('.rev details[open]').map(d => d.dataset.rev), y = scrollY; drawResult(); o.forEach(k => { const d = $(`[data-rev="${k}"]`); if (d) d.open = true; }); scrollTo(0, y); }
    },
    mv: b => { if (b.getAttribute('aria-disabled')) return; const c = ctxOf(b), li = b.closest('li'), id = +li.dataset.id, i = $$('li', li.parentNode).indexOf(li), f = moveRow(c, id, i + +b.dataset.v), k = b.dataset.k; if (f) { paintQ(c, k); f(); } },
    rnext: () => nextQ(), rgo: b => step(+b.dataset.v), redo: () => { const ids = RN.ids.filter(id => RN.r[id] && RN.r[id].done && (RN.r[id].res < 1 || RN.r[id].g)); custom = ids; RN = null; go('#/run/custom/' + Date.now() % 1e5); }, again: () => { RN = null; if (location.hash === '#/run/smart/20') setTimeout(route); },
    build: () => drawBuild(true), bt: b => { const k = b.dataset.g, v = b.dataset.v, m = $('#dlg [data-more]'); B.open = !!(m && m.open); if (Array.isArray(B[k])) B[k] = v === '' ? [] : B[k].includes(v) ? B[k].filter(x => x !== v) : B[k].concat(v); else B[k] = v; drawBuild(); }, bn: b => { B.n = +b.dataset.v; drawBuild(); }, bgo: () => { custom = K.draw(bList(), B.n); RN = null; closeAll(); go('#/run/custom/' + Date.now() % 1e5); },
    mkn: b => { MK.n = +b.dataset.v; press(b); const m = mockMins(MK.n); $('[data-a=mkt][data-v=auto]').textContent = m + ' min'; $('[data-a=mkt][data-v=tight]').textContent = Math.round(m * .75) + ' min'; glides($('.mockt')); }, mkt: b => { MK.t = b.dataset.v; press(b); },
    mock: () => { const go1 = () => { const m = mockMins(MK.n); startMock({ n: MK.n, name: 'Timed mock', min: MK.t === 'off' ? 0 : MK.t === 'tight' ? Math.round(m * .75) : m }); }; if (M() && !M().done) { A._new = go1; ask('Start a new mock?', `${esc(mName(M()))} is still open. Starting another one drops it.`, ['mnew', 'Start new', 'Keep the open one']); } else go1(); }, mnew: () => { closeAll(); A._new(); },
    paper: b => { const p = C.papers.items[+b.dataset.v], ids = p.qs.filter(id => K.Q[id]); if (b.dataset.m) { const go1 = () => startMock({ ids, name: p.title, min: p.minutes || core.Mock.autoMinutes(ids.map(id => K.Q[id])), paper: p.id || 1 }); if (M() && !M().done) { A._new = go1; ask('Start this paper?', `${esc(mName(M()))} is still open. Starting another one drops it.`, ['mnew', 'Start the paper', 'Keep the open one']); } else go1(); } else { custom = ids; RN = null; go('#/run/custom/' + Date.now() % 1e5); setTimeout(() => { if (RN) { RN.name = p.title; saveRun(); const h = $('.runh h1'); if (h) h.textContent = p.title; } }, 60); } },
    mgo: b => { const m = M(), i = +b.dataset.v; if (i < 0 || i >= mIds(m).length) return; m.cur = i; save(); closeAll(); drawMock(); tick(); scrollTo(0, 0); $('#main h1').focus({ preventScroll: true }); if (!calm()) $('.qwrap').animate([{ opacity: 0, transform: 'translateX(18px)' }, { opacity: 1, transform: 'none' }], { duration: 300, easing: 'cubic-bezier(.22,1,.36,1)' }); }, mflag: b => { const m = M(), id = mIds(m)[m.cur]; m.flags[id] = m.flags[id] ? 0 : 1; save(); b.setAttribute('aria-pressed', !!m.flags[id]); $('span', b).textContent = m.flags[id] ? 'Flagged' : 'Flag'; $('#track').innerHTML = mtrack(); },
    mnav: () => { const m = M(), ids = mIds(m), n = ids.filter(id => answered(m, id)).length; open('dlg', `${dh('All questions')}<div class="bd"><p class="quiet-t" style="margin-bottom:1rem">${n} of ${ids.length} answered.</p><div class="chips">${ids.map((id, i) => `<button data-a="mgo" data-v="${i}" style="min-width:3rem;justify-content:center" aria-pressed="${i === m.cur}" aria-label="Question ${i + 1}${m.flags[id] ? ', flagged' : answered(m, id) ? ', answered' : ''}" class="num">${i + 1}${m.flags[id] ? I('flag', 'warm') : answered(m, id) ? I('check', 'plain') : ''}</button>`).join('')}</div></div><footer><span></span><button class="btn" data-a="mfin">Finish the mock</button></footer>`); },
    mfin: () => { const m = M(), n = mIds(m).filter(id => !answered(m, id)).length, f = mIds(m).filter(id => m.flags[id]).length; ask('Hand it in?', n || f ? [n ? pl(n, 'question') + ' not answered' : '', f ? f + ' flagged' : ''].filter(Boolean).join(', ') + '.' : 'Every question has an answer.', ['mend', 'Hand it in', 'Keep going']); }, mend: () => endMock(false),
    mleave: () => { const m = M(); ask('Leave the mock?', m.dur ? 'Your answers are saved, but the clock keeps running.' : 'Your answers are saved. You can come back at any time.', ['mout', 'Leave', 'Stay']); }, mout: () => { closeAll(); go('#/practise'); }, mredo: () => { const m = M(); custom = mIds(m).filter(id => { const x = mR(m, id).res; return x != null && x < 1; }); RN = null; go('#/run/custom/' + Date.now() % 1e5); },
    mprac: b => { custom = b.dataset.v.split(' '); RN = null; go('#/run/custom/' + Date.now() % 1e5); }, wdone: b => { const c = ctxOf(b); X[c].r.done = true; persistDraft(c); clearInterval(WT); paintDesk(c); const h = $('.marks'); if (h && innerWidth < 860) h.scrollIntoView({ block: 'start' }); }, wedit: b => { const c = ctxOf(b); X[c].r.done = false; persistDraft(c); paintDesk(c); $('#dskb textarea').focus(); },
    wtimer: b => { const id = R.a[1], t = $('span', b); if (b.dataset.on) { clearInterval(WT); delete b.dataset.on; b.classList.remove('on'); return; } let s = b.dataset.s ? +b.dataset.s : (X['p:' + id].q.minutes || 10) * 60; b.dataset.on = 1; b.classList.add('on'); clearInterval(WT); WT = setInterval(() => { s--; b.dataset.s = s; const a = Math.abs(s); t.textContent = (s < 0 ? '+' : '') + Math.floor(a / 60) + ':' + String(a % 60).padStart(2, '0'); if (s === 0) toast('That’s the time. Finish your sentence.'); }, 1000); },
    rtab: b => go('#/formulas/' + b.dataset.v), wtab: b => go('#/written/' + b.dataset.v), rfclear: () => { RF.q = ''; RF.ch = ''; redraw(); }, hit: b => goHit(+b.dataset.v)
  };
  function syncCheck(c) { const { q, r } = X[c]; $$(`[data-ctx="${c}"] [data-a=check]`).forEach(b => { const ok = K.ready(q, r); b.classList.toggle('pri', ok); b.setAttribute('aria-disabled', !ok && !K.written(q)); if (K.written(q)) b.textContent = ok ? 'Compare with the model' : 'Show the model answer'; }); if (c === 'mock') $('#track').innerHTML = mtrack(); }
  document.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b || b.disabled) return; const f = A[b.dataset.a]; if (f) { if (b.tagName === 'A' && b.dataset.a !== 'again') e.preventDefault(); f(b); } });
  document.addEventListener('input', e => { const t = e.target; if (t.id === 'fq') return drawHits(); if (t.id === 'rfq') { RF.q = t.value; return paintRef(); } if (t.dataset.i != null) { const c = ctxOf(t), r = X[c].r, q = X[c].q, i = t.dataset.i; if (i === 'w') { r.a = t.value; const w = $('#wcnt'), b = $('#dskb [data-a=wdone]'); if (w) w.textContent = pl(words(r.a), 'word'); if (b) b.textContent = r.a.trim() ? 'Mark my answer' : 'Show what earns the marks'; } else { r.a = Array.isArray(r.a) ? r.a : blankA(q); r.a[i] = q.type !== 'match' ? t.value : t.value === '' ? null : q.pairs[+t.value][1] === q.pairs[i][1] ? +i : +t.value; } if (r.bad) { r.bad = null; const f = t.closest('.fld'); f && f.classList.remove('no', 'damp'); const m = f && f.nextElementSibling; m && m.remove(); } persistDraft(c); syncCheck(c); } });
  document.addEventListener('change', e => { const t = e.target, v = t.value; if (t.id === 'gn') { core.Pace.setGoal('custom', v); return after(); }
    if (t.dataset.in) { const k = t.dataset.in, u = U(), all = $$(`#set [data-in=${k}]`), o = all.filter(x => !x.checked).map(x => x.value); if (o.length === all.length) { t.checked = true; return toast('Keep at least one'); } u[k] = o; u.tgt = null; return after(); }
    if (t.dataset.pt) { const c = ctxOf(t), r = X[c].r, i = +t.dataset.pt; r.pts = (r.pts || []).filter(x => x !== i).concat(t.checked ? i : []); persistDraft(c); if (X[c].mode === 'desk') paintQ(c, 'p' + i); return; }
    const s = t.dataset.s; if (s === 'rfch') { RF.ch = v; paintRef(); } if (s === 'cardch') { cardCh = v; redraw(); } if (s === 'method') go('#/methods/' + v); if (s === 'prompt') go('#/written/prompts/' + v); });
  function takeB(replace) { const b = pend; pend = null; if (!b) return; const r1 = core.Backup.apply(b, replace); if (replace) Object.assign(U(), { beats: {}, pos: {}, run: null }); RN = null; Object.keys(X).forEach(k => delete X[k]); look(); after(r1.msg); }
  async function net1(kind, code) { if (busyNet) return; busyNet = kind; joinErr = ''; drawSet(); const x = kind === 'new' ? await core.Sync.create() : await core.Sync.join(code); busyNet = ''; K.fresh(); if (!x.ok) joinErr = x.msg; if ($('#set').open) drawSet(); if (kind === 'join' && !x.ok) { const i = $('#jc'); if (i) { i.value = code; i.focus(); } } if (x.ok) { redraw(); toast(kind === 'new' ? 'Sync code created' : 'Your devices are connected'); } }
  document.addEventListener('submit', e => { const f = e.target.dataset.f; if (!f) return; e.preventDefault();
    if (f === 'exam') { const v = $('#exd').value, kind = 'final'; core.Events.setOff(false); core.Events.add({ kind, label: '', date: v, chapters: null }); after('Exam set for ' + fdate(v, { day: 'numeric', month: 'long' })); }
    if (f === 'join') net1('join', $('#jc').value);
    if (f === 'ev') { const id = e.target.dataset.id, on = $$('#set [data-a=evch]').filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.v), o = { date: $('#evd').value, kind: $('#evk').value, label: $('#evl').value, time: ($('#evt') || {}).value || '', chapters: on.length && on.length < C.chapters.length ? on : null }; if (id) core.Events.update(id, o); else core.Events.add(o); evEdit = null; after('Date saved'); } });
  /* first in line, so the Classic shortcuts in app.js never see a key meant for this layout */
  window.addEventListener('keydown', e => {
    if (main && !body.classList.contains('in-setup') && !(e.target.closest && e.target.closest('#updBar'))) e.stopPropagation(); else return;
    const t = e.target, typing = /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) && t.type !== 'checkbox', dlg = $('#app dialog[open]');
    if (!main || body.classList.contains('in-setup')) return;
        if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); if (!dlg) openFind($('#rail [data-a=search]')); return; }
    if (t.id === 'fq') { if (e.key === 'Escape') { e.preventDefault(); return close($('#find')); } if (e.key === 'ArrowDown') { e.preventDefault(); selHit(sel + 1); } if (e.key === 'ArrowUp') { e.preventDefault(); selHit(sel - 1); } if (e.key === 'Enter') { e.preventDefault(); goHit(sel); } return; }
    if (dlg || e.metaKey || e.ctrlKey || e.altKey) return; const run = R.view === 'run' || R.view === 'one', ctx = run ? 'run' : R.view === 'mock' && M() && !M().done ? 'mock' : null;
    if (e.key === 'Enter' && typing && t.tagName === 'INPUT') { const c = ctxOf(t); if (c && c !== 'mock') { e.preventDefault(); return checkQ(c); } }
    if (typing || /^(BUTTON|A|SUMMARY)$/.test(t.tagName) && (e.key === 'Enter' || e.key === ' ') && !t.classList.contains('opt')) return; const k = e.key.toLowerCase();
    if (e.key === '/') { e.preventDefault(); return openFind($('#rail [data-a=search]')); } if (k === '[' && R.view === 'read') return A.toc(); if ((k === 'j' || k === 'k') && R.view === 'read' && RD) { const l = K.inScope(RD.s.ch) ? K.mine() : K.SECS, n = l[l.indexOf(RD.s) + (k === 'j' ? 1 : -1)]; return n && go('#/read/' + n.id); }
    if (e.key === 'Escape' && $('#toc').classList.contains('on') && innerWidth < 1080) return setToc(false);
    if (R.view === 'cards' && DK.cards) { const f = $('[data-deck=cards] .flip'); if (f && k === ' ' && t !== f) { e.preventDefault(); return A.flip(f); } const b = $(`[data-deck=cards] [data-a=rate][data-v="${{ 1: 0, 2: 1 }[k]}"]`); if (b) return b.click(); if (k === '1' || k === '2') return; }
    if (ctx && X[ctx] && !$('#track .none')) { const x = X[ctx], i = 'abcdefghij'.indexOf(k), n = /^[1-9]$/.test(k) ? k - 1 : -1, o = $$(`[data-ctx="${ctx}"] .opt`), j = x.q.type === 'tf' && k === 't' ? 0 : x.q.type === 'tf' && k === 'f' ? 1 : i >= 0 && i < o.length ? i : n; if (['ArrowDown', 'ArrowUp'].includes(e.key) && t.classList.contains('opt')) { e.preventDefault(); const w = o[(o.indexOf(t) + (e.key === 'ArrowDown' ? 1 : -1) + o.length) % o.length]; return w.focus(); } if (o[j] && !x.r.done) return o[j].click(); if (k === 'g' && ctx === 'run' && !x.r.done) { const g = $('[data-a=guess]'); return g && g.click(); } if (e.key === 'Enter' && (t === body || t.tagName === 'H1' || t.classList.contains('opt'))) { e.preventDefault(); if (ctx === 'mock') return $('.acts.main .pri').click(); return x.r.done ? nextQ() : checkQ('run'); } if (e.key === 'ArrowRight' && ctx === 'run' && x.r.done) return nextQ(); return; }
    if (/^[1-9]$/.test(k) && NAV[k - 1]) go('#/' + NAV[k - 1][0]);
  }, true);
  addEventListener('resize', () => { clearTimeout(route.r); route.r = setTimeout(() => { if ($('#set').open) drawSet(); if (R.view === 'read') setToc(innerWidth >= 1080 && U().toc !== false, true); }, 120); });

  /* ───────── 9. Cover and setup (DESIGN.md §10), first visit or replayed from Settings ─────────
     Its own root above the app, so a sync, an update or a redraw can never move the student out of it. */
  const Setup = (function () {
    const C = () => core.C, hasSections = () => true, sectionsList = () => K.SECS, findSection = K.findSec, reducedMotion = calm;
    const flipHTML = k => `<button type="button" class="flip" data-act="labs-krev" aria-pressed="false"><span class="fi"><span class="face"><span class="k"><span>${KIND[k.kind] || 'Card'}</span></span><span class="x1">${k.front}</span><span class="k tp">Tap to turn over</span></span><span class="face bk"><span class="x1">${k.back}</span></span></span></button>`;
  function inAppActive() {
    const u = core.U();
    if (u.labsNoticeDismissed) return false;
    try {
      const qs = location.search || '';
      if (/[?&]inapp=1(?:&|$)/.test(qs)) return true;
      if (/[?&]inapp=0(?:&|$)/.test(qs)) return false;
    } catch (e) {}
    const ua = (typeof navigator !== 'undefined' && navigator.userAgent) || '';
    return /FBAN|FBAV|Instagram|WhatsApp|Line\//i.test(ua);
  }
  function hasAnyProgress() {
    const p = core.P();
    const qn = Object.keys(p.q || {}).filter(id => { const r = p.q[id]; return r && (r.r != null || r.k != null || r.f); }).length;
    const cn = Object.keys(p.cards || {}).length;
    const sn = Object.keys(p.seen || {}).length;
    const mn = Array.isArray(p.mocks) ? p.mocks.length : 0;
    return (qn + cn + sn + mn) > 0;
  }
  function announce(msg) {
    if (!msg) return;
    let live = document.getElementById('labs-live');
    if (!live) {
      live = document.createElement('div');
      live.id = 'labs-live';
      live.className = 'labs-sr';
      live.setAttribute('aria-live', 'polite');
      live.setAttribute('aria-atomic', 'true');
      document.body.appendChild(live);
    }
    live.textContent = '';
    requestAnimationFrame(() => {
      live.textContent = msg;
    });
  }
  function brandLetter() {
    const code = courseCode().trim();
    const ch = (code || C().title || 'C').replace(/[^A-Za-z0-9]/g, '').charAt(0);
    return (ch || 'C').toUpperCase();
  }
  function courseCode() {
    const c = C();
    if (c.code) return String(c.code);
    if (c.shortTitle) return String(c.shortTitle);
    const t = String(c.title || 'Course').trim();
    const m = t.match(/^[A-Z]{2,6}\d{2,4}/);
    return m ? m[0] : t.slice(0, 10);
  }
  function evWhen(days) { return days === 0 ? 'today' : (days === 1 ? 'tomorrow' : 'in ' + days + ' days'); }
  function chPl(n) { return n === 1 ? core.chSg() : core.chPl(); }
  function chAb() { return chW() || 'Ch'; }
  function chW() { return C().chapterWord || ''; }
  function scopeTotals() {
    const u = core.U();
    const chs = (C().chapters || []).filter(c => (u.off || []).indexOf(c.id) < 0);
    const ids = new Set(chs.map(c => c.id));
    const secs = sectionsList().filter(s => ids.has(s.ch));
    return { n: chs.length, all: (C().chapters || []).length, q: scopedQuestions('').length, min: secs.reduce((a, s) => a + (+s.minutes || 0), 0), secs: secs.length };
  }
  function scopedQuestions(filter) {
    const u = core.U();
    return (C().questions || []).filter(q => isQInScope(q, u) && questionMatchesFilter(q, filter));
  }
  function questionMatchesFilter(q, filter) {
    if (!filter) return true;
    if (filter.startsWith('sec:')) {
      const sid = filter.slice(4);
      const sec = findSection(sid);
      return secCanon(q.sec) === sid || !!(sec && sec._virtual && q.ch === sec.ch);
    }
    if (filter.startsWith('ch:')) {
      return q.ch === filter.slice(3);
    }
    return secCanon(q.sec) === secCanon(filter);
  }
  function isQInScope(q, u) {
    if (!q) return false;
    const offCh = u.off || [];
    const offT = u.offT || [];
    const offS = u.offS || [];
    if (offCh.includes(q.ch)) return false;
    if (q.type && offT.includes(q.type)) return false;
    if (q.origin && offS.includes(q.origin)) return false;
    return true;
  }
  function secCanon(id) {
    const c = C();
    const s = String(id || '').replace(/^s-/, '');
    return (c.secAlias && c.secAlias[s]) || s;
  }
  const LOOK = {
    colour: cue => {
      const cur = core.Settings.accent() || '';
      return '<h3>' + ic('palette', 'f-warm') + 'App colour</h3><div class="f-sws" role="group" aria-label="App colour">' +
        colourChoices().map(([n, v, hex], i) => '<button type="button" class="f-sw1" data-act="set-accent" data-v="' + v + '"' + pressed(cur === v) + ' style="--c:' + core.esc(hex) + '"><span>' + ic('check') + '</span><span>' + n + '</span></button>').join('') + '</div>';
    },
    theme: () => {
      const cur = core.Settings.theme();
      return '<h3>' + ic('sun', 'f-warm') + 'Theme</h3><div class="f-themes" role="group" aria-label="Theme">' +
        THEMES.map(([v, n, icon, k]) => '<button type="button" class="f-th" data-act="set-theme" data-v="' + v + '"' + pressed(cur === v) + '><span class="f-pg' + k + '" aria-hidden="true">Aa</span><span class="f-lb">' + ic(icon) + '<span>' + n + '</span></span><span class="f-mark">' + ic('check') + '</span></button>').join('') + '</div>';
    },
    size: () => {
      const cur = core.Settings.scale();
      return '<h3>' + ic('text-aa', 'f-warm') + 'Text size<span class="f-end">' + cur + '%</span></h3><div class="f-seg f-sizes" role="group" aria-label="Text size">' +
        core.Settings.fsSteps.map(n => '<button type="button" data-act="set-fs" data-v="' + n + '"' + pressed(cur === n) + ' aria-label="Text size ' + n + ' percent"><span aria-hidden="true" style="font-size:' + n + '%">Aa</span><span>' + n + '%</span></button>').join('') + '</div>';
    }
  };
  const pressed = on => ' aria-pressed="' + (on ? 'true' : 'false') + '"';
  const colourName = () => colourChoices().find(c => c[1] === (core.Settings.accent() || ''))[0];
  /* a named colour that is almost the course's own would look like a button that does nothing */
  const rgb = h => [1, 3, 5].map(i => parseInt(String(h).slice(i, i + 2), 16)), same = (a, b) => rgb(a).every((x, i) => Math.abs(x - rgb(b)[i]) < 12);
  const colourChoices = () => [['Course colour', '', core.Settings.courseAccent()]].concat(core.Settings.palette.filter(p => core.Settings.accent() === p[1] || !same(p[1], core.Settings.courseAccent())).map(p => [p[0], p[1], p[1]]));
  const THEMES = [['light', 'Warm Paper', 'sun', ''], ['dark', 'Warm Espresso', 'moon', ' f-dk'], ['auto', 'Match Device', 'monitor', ' f-au']];
  function ic(name, cls) {
    return core.ICO[name].replace('class="ph', 'class="f-i' + (cls ? ' ' + cls : '') + ' ph');
  }
  const themeLabel = () => THEMES.find(t => t[0] === core.Settings.theme())[1];
  function fpopClose(silent) {
    const pop = document.querySelector('.fpop');
    document.querySelectorAll('.fpop-layer').forEach(n => n.remove());
    document.querySelectorAll('.fbtn[aria-expanded="true"]').forEach(b => b.setAttribute('aria-expanded', 'false'));
    document.body.classList.remove('fpop-open');
    const kind = fpop && fpop.kind;
    fpop = null;
    if (silent) { core.modal.clear(); return; }
    if (kind) {
      const b = document.querySelector('.fdd[data-kind="' + kind + '"] .fbtn');
      if (b && pop) b.focus({ preventScroll: true });
    }
    core.modal.clear();
  }
  let fpop = null; /* { kind, draft:Set } while a popover is open */
  function drawPace(el, p) {
    if (!el) return;
    const plot = el.querySelector('.f-plot');
    el.classList.toggle('f-nogoal', p.mode === 'off'); el.classList.toggle('f-nodate', p.D == null); el.classList.toggle('f-short', p.D == null && p.need < 5); el.style.setProperty('--nb', p.D == null ? Math.max(1, p.need) : 0);
    const span = Math.max(1, p.D == null ? p.need : p.D);
    const u = span > 365 ? 30 : (span > 45 ? 7 : 1);
    const unit = u === 30 ? 'month' : (u === 7 ? 'week' : 'day');
    const N = Math.min(60, Math.ceil(span / u));
    const cut = p.D == null ? -1 : Math.min(N, Math.max(1, Math.ceil(p.D / u)));
    const top = Math.max(1, p.per * 1.18 * u);
    const sig = N + '|' + cut;
    if (plot.dataset.sig !== sig) {
      plot.dataset.sig = sig;
      const flag = '<span class="f-ex">' + ic('graduation-cap') + '</span>';
      let h = '<span class="f-gl"></span>';
      for (let i = 0; i < N; i++) h += (i === cut ? flag : '') + '<span class="f-b" style="--k:' + i + ';--h:0%"></span>';
      plot.innerHTML = h + (cut === N ? flag : '');
      void plot.offsetHeight;
    }
    const gl = plot.querySelector('.f-gl');
    gl.style.bottom = (p.per * u / top * 100) + '%';
    gl.dataset.l = p.per * u + ' a ' + unit;
    const quiz = core.Events.list().filter(e => !core.Events.off() && core.Events.days(e) > 0 && (!p.ev || e.id !== p.ev.id))[0];
    plot.querySelectorAll('.f-b').forEach((b, i) => {
      const n = Math.max(0, Math.min(p.per * u, p.left - i * p.per * u));
      const free = n <= 0;
      b.className = 'f-b' + (free ? ' f-free' : '') + '' + (quiz && Math.floor(core.Events.days(quiz) / u) === i ? ' f-flagq' : '');
      b.style.setProperty('--h', free ? '3px' : Math.max(2, n / top * 100) + '%');
    });
    const say = paceSay(p);
    el.querySelector('.f-say').textContent = say;
    const end = dayFrom(Math.max(0, p.need - 1));
    plot.setAttribute('aria-label', 'Bar chart. ' + say + (p.left ? ' Questions finish ' + niceDate(end) + '.' : ''));
    el.querySelector('.f-ends').innerHTML = '<span>Today</span><span>' + (p.D == null ? 'Done, ' + niceDate(end) : core.esc(core.Events.name(p.ev)) + ', ' + niceDate(dayFrom(p.D))) + '</span>';
    el.querySelector('.f-keyl').innerHTML = '<span><i></i>Study ' + unit + '</span>' +
      (p.spare > 0 ? '<span><i class="f-fr"></i>Free for review</span>' : '') +
      (p.late ? '<span><i class="f-ov"></i>After the exam</span>' : '') +
      (quiz && Math.floor(core.Events.days(quiz) / u) < N ? '<span><i class="f-qz"></i>' + core.esc(core.Events.name(quiz)) + ', ' + niceDate(dayFrom(core.Events.days(quiz))) + '</span>' : '');
  }
  function paceSay(p) {
    if (p.mode === 'off') return 'No daily goal. Study at your own pace.';
    if (!p.left) return 'You’ve answered everything in your plan.';
    if (p.D == null) return 'At ' + p.per + ' a day, ' + pl(p.left, 'question') + ' take ' + pl(p.need, 'day') + '.';
    if (p.late) return p.per + ' a day covers ' + (p.per * p.D).toLocaleString('en-GB') + ' of ' + p.left.toLocaleString('en-GB') + ' before the exam.';
    return p.per + ' a day, done ' + (p.spare > 1 ? pl(p.spare, 'day') + ' early.' : p.spare ? 'with the day before free.' : 'by the exam.');
  }
  const pl = (n, w, ws) => n.toLocaleString('en-GB') + ' ' + (n === 1 ? w : (ws || w + 's'));
  function dayFrom(n) { const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + n); return d; }
  const niceDate = d => d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
  const paceShell = '<p class="f-say"></p><div class="f-chart"><div class="f-plot" role="img"></div><div class="f-ends"></div><div class="f-keyl"></div></div>';
  const kitLink = cls => '<a class="' + cls + '" href="' + KIT_URL + '" target="_blank" rel="noopener">';
  const KIT_URL = 'https://github.com/ananas-wonders/revision-kit';
  const showKit = () => C().attribution !== false;
  function creditsListHTML() {
    const c = creditsInfo();
    const rows = (c.lecturer ? [c.lecturer] : []).concat(c.people);
    return (rows.length
      ? '<dl class="f-creds">' + rows.map(p => '<div><dt>' + core.esc(p.name) + '</dt>' + (p.role ? '<dd>' + core.esc(p.role) + '</dd>' : '') + '</div>').join('') + '</dl>'
      : '') + (c.note ? '<p class="f-fine">' + core.esc(c.note) + '</p>' : '');
  }
  function creditsInfo() {
    const cr = C().credits && typeof C().credits === 'object' ? C().credits : {};
    const person = p => {
      const name = p && typeof p === 'object' ? String(p.name || '').trim() : '';
      return name ? { name, role: String(p.role || '').trim() } : null;
    };
    const lecturer = person(cr.lecturer);
    const people = (Array.isArray(cr.contributors) ? cr.contributors : []).map(person).filter(Boolean);
    const note = typeof cr.note === 'string' ? cr.note.trim() : '';
    return { lecturer, people, note, any: !!(lecturer || people.length || note) };
  }
  function byline() {
    const c = creditsInfo();
    const names = c.people.map(p => p.name);
    const shown = names.length > 4 ? names.slice(0, 3).concat((names.length - 3) + ' others') : names;
    const list = shown.length > 1 ? shown.slice(0, -1).join(', ') + ' & ' + shown[shown.length - 1] : (shown[0] || '');
    if (c.lecturer) return c.lecturer.name + (list ? ' · notes with ' + list : '');
    return list ? 'Notes by ' + list : '';
  }
  const Flow = (function () {
    const NAMES = ['Scope', 'Appearance', 'Exam and pace', 'Backup', 'Rhythm'];
    const HINTS = ['Chapters and question sources', 'Theme, colour and text size', 'Dates and daily goal', 'Keep your progress safe', 'How to study, and who made this'];
    const HEAD = [
      ['Choose what’s in.', (C().chapters || []).some(c => c && c.defaultOff === true) ? 'Only the current exam chapters start switched on. Turn others on or off as you like.' : 'Everything starts switched on. Turn off anything your exam leaves out.'],
      ['Make it yours to read.', 'Pick a theme, a colour and a size. The page changes as you go.'],
      ['Set the date. See the days.', 'Add your exam date and your questions are spread over the days before it. You can also leave it open.'],
      ['Keep a copy.', 'Your answers are saved in this browser. A copy lets you carry on with another device.'],
      ['How to study a section.', 'Read, check, keep. Try each one here, then begin.']
    ];
    const GLYPHS = ['compass', 'function', 'target', 'eye', 'lightbulb', 'stack', 'notebook', 'exam'];
    const KINDS = [['quiz', 'Quiz'], ['midterm', 'Midterm'], ['final', 'Final'], ['other', 'Other']];
    const esc = core.esc;
    const $ = s => root && root.querySelector(s);
    const $$ = s => (root ? Array.from(root.querySelectorAll(s)) : []);
    const calm = reducedMotion;
    const mark = shape => '<span class="f-mark f-' + shape + '">' + (shape === 'sq' ? ic('check') : '') + '</span>';

    let root = null;
    let step = 0;            /* 0 = the Cover */
    let edit = '';           /* '' | 'settings' | 'home': one step opened on its own, and where Done goes */
    let seen = new Set();
    let QN = null;           /* question counts: chapter -> source -> n */
    let draftEv = null;      /* a new date row being filled in: { kind, date } */
    let net = 'checking';    /* 'checking' | 'ok' | 'none' | 'file' | 'offline' | 'server' */
    let busyNet = '';
    let saved = '';
    let imported = '';
    let pend = null;
    let os = 'ios';
    let demo = {};
    let glideF = 0;

    /* ---- when it opens ---- */
    function needed() {
      if (!enabled() || !hasSections()) return false;
      const u = core.U();
      let welcome = false;
      try { welcome = /[?&]welcome=1(?:&|$)/.test(location.search); } catch (e) {}
      if (welcome) return true;
      if (C().tour === false) return false;
      if (u.setup) return !u.setup.done;
      if (!u.labsStarted) return true;
      u.setup = { v: 1, done: true, step: 0 };      /* came in through a link to a section or question */
      core.save();
      return false;
    }
    function maybeOpen() {
      if (root || !needed()) return;
      const s = core.U().setup;
      open({ step: s && !s.done ? s.step : 0 });
    }
    function remember(done) { core.U().setup = { v: 1, done, step }; core.save(); }

    /* everything behind setup is inert, including parts the app adds while setup is open */
    function lock() {
      if (!root) return;
      Array.from(document.body.children).forEach(el => {
        if (el === root || el.inert || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(el.tagName) || el.id === 'toast') return;
        el.inert = true;
        el.dataset.suInert = '1';
      });
    }
    function unlock() {
      document.querySelectorAll('[data-su-inert]').forEach(el => { el.inert = false; delete el.dataset.suInert; });
      document.body.classList.remove('in-setup');
      core.Settings.cover(false);
    }

    function open(o) {
      if (root) return;
      o = o || {};
      if (fpop) fpopClose(true);
      edit = o.edit ? (o.from === 'home' ? 'home' : 'settings') : '';
      step = Math.max(0, Math.min(5, o.edit || o.step || 0));
      seen = new Set(Array.from({ length: edit ? 5 : step }, (_, i) => i + 1));
      draftEv = null; saved = ''; imported = ''; pend = null; demo = {}; busyNet = ''; net = 'checking';
      os = /android/i.test(navigator.userAgent) ? 'android' : 'ios';
      root = document.createElement('div');
      root.id = 'setupOv';
      root.className = 'f-scope' + (edit ? ' f-edit' : '');
      root.setAttribute('role', 'dialog');
      root.setAttribute('aria-modal', 'true');
      root.setAttribute('aria-label', edit ? 'Change ' + NAMES[step - 1].toLowerCase() : 'Set up your study plan');
      build();
      document.body.appendChild(root);
      document.body.classList.add('in-setup');
      root.addEventListener('click', onClick);
      root.addEventListener('input', onInput);
      root.addEventListener('change', onChange);
      root.addEventListener('submit', onSubmit);
      root.addEventListener('keydown', e => { if (e.key === 'Escape' && edit) { e.stopPropagation(); finish(); } });
      ['wheel', 'touchstart', 'pointerdown'].forEach(t => root.addEventListener(t, () => cancelAnimationFrame(glideF), { passive: true }));
      lock();
      if (!edit) remember(false);
      paint();
      if (step) showStep(step, true); else showCover();
      centreLetter();
    }

    function close() {
      if (!root) return;
      const r = root;
      cancelAnimationFrame(glideF);
      root = null;
      unlock();
      if (step === 0 && !calm()) {        /* leaving from the Cover: the jacket lifts straight off the app */
        r.classList.add('f-bye');
        r.inert = true;
        r.querySelector('#cover').classList.add('f-up');
        setTimeout(() => r.remove(), 900);
      } else r.remove();
    }

    function finish() {
      const from = edit;
      if (!from) { core.U().labsStarted = true; remember(true); }
      close();
      if (from) { K.fresh(); redraw(); }
      if (from === 'settings') { drawSet(true); return; }
      if (!from) {
        go('#/home');
      }
      const h = document.querySelector('#main h1');
      if (h) h.focus({ preventScroll: true });
      announce('Home');
      if (core.Upd && core.Upd.show) core.Upd.show();
    }

    /* the browser's Back button: one step back, then the Cover; a single edited step just closes */
    function back() {
      if (!root) return;
      if (edit) { finish(); return; }
      if (step > 1) showStep(step - 1); else if (step === 1) showCover(); else finish();
    }

    /* ---- Markup ---- */
    function letterSVG() { return '<span class="f-dtile" aria-hidden="true"><svg viewBox="0 0 100 100"><text x="50" y="72" text-anchor="middle">' + esc(brandLetter()) + '</text></svg></span>'; }
    /* centre the letter by its ink, not by its advance width, once the display face has loaded */
    function centreLetter() {
      const go = () => {
        try {
          const x = document.createElement('canvas').getContext('2d');
          x.font = '600 66px Literata, Georgia, serif';
          const m = x.measureText(brandLetter());
          $$('.f-dtile text').forEach(t => {
            t.setAttribute('text-anchor', 'start');
            t.setAttribute('x', (50 - (m.actualBoundingBoxRight - m.actualBoundingBoxLeft) / 2).toFixed(2));
            t.setAttribute('y', (50 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2).toFixed(2));
          });
        } catch (e) {}
      };
      go();
      if (document.fonts && document.fonts.load) document.fonts.load('600 66px Literata', brandLetter()).then(go, () => {});
    }

    function build() {
      const c = C();
      const title = esc(c.title || c.shortTitle || courseCode());
      const code = c.code && c.code !== c.title ? esc(c.code) : '';
      const by = byline();
      root.innerHTML =
        '<section class="f-cover" id="cover" aria-label="Cover"' + (edit ? ' hidden' : '') + '><div class="f-cv">' +
        '<div class="f-cv-id">' + letterSVG() + '<span><b>' + title + '</b>' + (code ? '<span>' + code + (c.term ? ' · ' + esc(String(c.term).split(' · ')[0]) : '') + '</span>' : '') + '</span></div>' +
        '<h1 class="f-cv-lines" tabindex="-1">' + [['Read clearly.', 'book-open-text'], ['Practise what counts.', 'check-circle'], ['Walk in ready.', 'graduation-cap']].map(([t, i], n) => '<span style="--i:' + n + '"><b>' + t + '</b> ' + ic(i) + '</span>').join('') + '</h1>' +
        '<p class="f-tele"></p>' +
        '<div class="f-cv-foot">' + (by ? '<p class="f-cv-by">' + esc(by) + '</p>' : '<span></span>') +
        '<div class="f-cv-act"><button type="button" class="f-btn f-pri" data-act="next">Personalise my study plan' + ic('arrow-right', 'f-arr') + '</button><button type="button" class="f-btn f-quiet" data-act="skip">Skip setup</button></div></div>' +
        '</div></section>' +
        '<div class="f-setup" id="setup">' +
        '<header class="f-top"><div class="f-who">' + letterSVG() + '<span>' + esc(courseCode()) + '</span></div>' +
        (edit ? '<span class="f-prog"></span>' : '<div class="f-prog"><ol aria-hidden="true">' + '<li></li>'.repeat(5) + '</ol><span class="f-progt"></span></div><button type="button" class="f-btn f-quiet" data-act="skip">Skip</button>') +
        '</header>' +
        '<div class="f-ledger" id="f-ledger">' +
        '<div class="f-fold" id="f-strip"><div><div class="f-stripin" role="group" aria-label="Finished steps"></div></div></div>' +
        HEAD.map((h, i) => '<section class="f-step" data-i="' + (i + 1) + '" aria-label="' + NAMES[i] + '">' +
          '<div class="f-fold f-fr"><div><button type="button" class="f-rec" data-act="goto" data-v="' + (i + 1) + '">' + ic('check-circle', 'f-warm') + '<span class="f-nm">' + NAMES[i] + '</span><span class="f-val"></span><span class="f-ed">' + ic('pencil-simple') + '<span>Edit</span></span></button></div></div>' +
          '<div class="f-fold f-fs"><div><div class="f-sheet"><header class="f-sh"><h2 tabindex="-1">' + h[0] + '</h2><p>' + h[1] + '</p></header><div class="f-body"></div></div></div></div>' +
          '<div class="f-fold f-ft"><div><button type="button" class="f-rec f-todo" data-act="goto" data-v="' + (i + 1) + '"><span class="f-ring"></span><span class="f-nm">' + NAMES[i] + '</span><span class="f-val">' + HINTS[i] + '</span></button></div></div>' +
          '</section>').join('') +
        '</div>' +
        '<div class="f-bot">' + (edit ? '' : '<button type="button" class="f-btn f-quiet" data-act="back">' + ic('arrow-left', 'f-arr f-bk') + 'Back</button>') +
        '<p class="f-say2"></p><button type="button" class="f-btn f-pri" data-act="next"></button></div>' +
        '</div><div class="sr" id="f-live" aria-live="polite"></div>';
      const body = $$('.f-body');
      body[0].innerHTML = scopeHTML();
      body[1].innerHTML = '<div class="f-bento f-b2"><div class="f-tile" data-look="theme"></div><div class="f-tile" data-look="colour" style="--i:1"></div><div class="f-tile" data-look="size" style="--i:2"></div><div class="f-tile f-paper f-spec" style="--i:3">' + previewHTML() + '</div></div>';
      body[2].innerHTML = paceHTML();
      body[3].innerHTML = '<div class="f-bento f-b4" id="f-net"></div>';
      body[4].innerHTML = rhythmHTML();
    }

    /* step 1 */
    function counts() {
      if (QN) return QN;
      QN = Object.create(null);
      const offT = core.U().offT || [];
      (C().questions || []).forEach(q => {
        if (!q || offT.indexOf(q.type || 'mcq') >= 0) return;
        const m = QN[q.ch] || (QN[q.ch] = Object.create(null));
        m[q.origin] = (m[q.origin] || 0) + 1;
      });
      return QN;
    }
    const srcs = () => core.Settings.sources();
    const chN = (ch, off) => { const m = counts()[ch] || {}; return Object.keys(m).reduce((a, s) => a + (off.indexOf(s) < 0 ? m[s] : 0), 0); };
    function scopeHTML() {
      const chs = C().chapters || [];
      const list = srcs();
      const n = chs.length;
      const cols = n === 4 ? 2 : Math.min(3, n);
      const real = Array.isArray(C().sections) && C().sections.length > 0;
      return '<div class="f-bento f-b1' + (n > 6 ? ' f-many' : n < 4 ? ' f-few' : '') + '"><div class="f-chs" style="--cols:' + cols + '">' +
        chs.map((c, i) => {
          const secs = sectionsList().filter(s => s.ch === c.id);
          const last = i === n - 1;
          return '<button type="button" class="f-tile f-cht" style="--i:' + i + (last ? ';--s2:' + (n % 2 ? 2 : 1) + ';--s3:' + (n % cols ? cols - (n % cols) + 1 : 1) : '') + '" data-act="ch" data-v="' + esc(c.id) + '">' +
            '<span class="f-hd">' + ic(GLYPHS[i % GLYPHS.length], 'f-warm') + '<span class="f-mark f-sq' + (i ? '' : ' f-cue') + '">' + ic('check') + '</span></span>' +
            '<span class="f-t"><span class="f-n">' + esc(c.n == null ? i + 1 : c.n) + '</span>' + esc(c.title || c.short || c.id) + '</span>' +
            (real && n <= 6 ? '<span class="f-ss">' + secs.slice(0, 3).map(s => '<span>' + esc(s.title) + '</span>').join('') + (secs.length > 3 ? '<span>+ ' + (secs.length - 3) + ' more</span>' : '') + '</span>' : '') +
            '<span class="f-bar">' + list.map((s, k) => '<i class="f-s' + (k % 6) + '" data-s="' + esc(s.id) + '"></i>').join('') + '</span>' +
            '<span class="f-m"><span class="f-mq"></span>' + (secs.some(s => s.minutes) ? '<span>' + secs.reduce((a, s) => a + (+s.minutes || 0), 0) + ' min</span>' : '') + '</span></button>';
        }).join('') + '</div><div class="f-side">' +
        '<div class="f-tile f-paper f-tally" role="status"><span class="f-big"></span><div><h3>questions in your plan</h3><p class="f-fine"></p></div></div>' +
        (list.length > 1
          ? '<div class="f-tile f-srcs"><h3>' + ic('stack', 'f-warm') + 'Question sources</h3><div class="f-chips" role="group" aria-label="Question sources">' +
            list.map((s, k) => '<button type="button" class="f-chip" data-act="src" data-v="' + esc(s.id) + '">' + ic('check') + '<u class="f-s' + (k % 6) + '"></u><span class="f-cl">' + esc(s.label) + '</span><span class="f-c"></span></button>').join('') + '</div></div>'
          : '') +
        '<p class="f-guard" role="alert" hidden></p></div></div>';
    }
    function flip(key, id) {
      const u = core.U();
      const off = u[key].indexOf(id) >= 0 ? u[key].filter(x => x !== id) : u[key].concat(id);
      const offCh = key === 'off' ? off : u.off;
      const offS = key === 'offS' ? off : u.offS;
      const chs = (C().chapters || []).filter(c => offCh.indexOf(c.id) < 0);
      const g = $('.f-guard');
      const why = !chs.length ? 'Keep at least one chapter, so there is something to study.'
        : !chs.some(c => chN(c.id, offS) > 0) ? (key === 'off' ? 'Your sources have no questions for that choice. Switch another source on first.' : 'Without this source your chapters have no questions. Switch another one on first.') : '';
      if (g) { g.hidden = !why; g.textContent = why; }
      if (why) return;
      u[key] = off;
      u.tgt = null;
      core.save();
      paint();
    }

    /* step 2: the preview is the course's own first section and formula */
    function previewHTML() {
      const s = K.mine()[0] || sectionsList()[0] || {};
      const fl = C().formulas && C().formulas.items || [], f = fl.find(x => x.sec === s.id) || fl.find(x => K.SEC[x.sec] ? K.inScope(K.SEC[x.sec].ch) : K.inScope(x.ch)) || fl[0];
      const lede = core.strip(s.lede || '') || 'Read a section, answer its checks, then keep the ideas you want to remember.';
      return '<article class="f-read"><h3>' + esc(s.title || C().title || 'Reading') + '</h3><p>' + esc(lede) + '</p>' +
        (f && f.f ? '<div class="f-formula">' + math(f.f) + '</div>' : '') +
        (f && f.trap ? '<div class="f-trap">' + ic('warning') + '<span><b>Exam trap.</b> ' + f.trap.replace(/(\S+) × (\S+)/g, '<span style="white-space:nowrap">$1 × $2</span>') + '</span></div>' : '') + '</article>';
    }

    /* step 3 */
    /* 35 a day makes no sense in a course of 27 questions */
    function paceHTML() {
      return '<div class="f-bento f-b3"><div class="f-tile"><h3>' + ic('calendar-blank', 'f-warm') + 'Dates</h3><div id="f-dates"></div><p class="f-err" id="f-dateerr" role="alert"></p>' +
        '<button type="button" class="f-tgl" role="switch" data-act="noexam">' + ic('calendar-x') + '<span>No exam date</span><span class="f-trk"></span></button></div>' +
        '<div class="f-tile" style="--i:1"><h3>' + ic('target', 'f-warm') + 'Questions a day</h3><div class="f-goals" role="group" aria-label="Daily goal">' +
        [['light', 'Light'], ['auto', 'Auto-paced'], ['sprint', 'Medium']].filter(x => x[0] !== 'sprint' || bigEnough()).map(([v, l]) => '<button type="button" class="f-opt' + (v === 'auto' ? ' f-cue' : '') + '" data-act="goal" data-v="' + v + '">' + mark('rd') + '<b></b><span>' + l + '</span></button>').join('') + '</div>' +
        '<div class="f-opt f-cust"><button type="button" data-act="goal" data-v="custom">' + mark('rd') + '<span>Custom</span></button><button type="button" class="f-stp" data-act="dec" aria-label="Fewer questions a day">' + ic('minus') + '</button><output aria-live="polite"></output><button type="button" class="f-stp" data-act="inc" aria-label="More questions a day">' + ic('plus') + '</button></div><button type="button" class="f-opt f-nog" data-act="goal" data-v="off">' + mark('rd') + '<span>No daily goal</span></button></div>' +
        '<div class="f-tile f-paper f-pace" style="--i:2" id="f-pace">' + paceShell + '<p class="f-hint">' + ic('calendar-blank', 'f-warm') + '<span>Add your exam date to see the days up to it.</span></p></div></div>';
    }
    const upcoming = () => core.Events.list().filter(e => core.Events.days(e) >= 0);
    function drawDates() {
      const box = $('#f-dates');
      if (!box) return;
      const E = core.Events;
      box.hidden = E.off();
      const evs = upcoming();
      const min = dayFrom(0).toLocaleDateString('en-CA');
      if (!evs.length && !draftEv) draftEv = { kind: 'final', date: '' };
      const row = e => '<div class="f-exam">' + ic('graduation-cap', 'f-warm') + '<b>' + esc(E.name(e)) + '<span>' + evWhen(E.days(e)) + (e.time ? ' · ' + esc(e.time) : '') + '</span></b>' +
        '<input class="f-inp" type="date" data-ev="' + esc(e.id) + '" min="' + min + '" value="' + esc(e.date) + '" aria-label="' + esc(E.name(e)) + ' date">' +
        '<button type="button" class="f-x" data-act="rmev" data-v="' + esc(e.id) + '" aria-label="Remove ' + esc(E.name(e)) + '" title="Remove">' + ic('x') + '</button></div>';
      box.innerHTML = evs.slice(0, 2).map(row).join('') +
        (evs.length > 2 ? '<p class="f-fine">+ ' + (evs.length - 2) + ' more in Settings, under Exam dates.</p>' : '') +
        (draftEv
          ? '<div class="f-exam f-new"><div class="f-seg" role="group" aria-label="Kind of exam">' + KINDS.map(([k, l]) => '<button type="button" data-act="kind" data-v="' + k + '"' + pressed(draftEv.kind === k) + '>' + l + '</button>').join('') + '</div>' +
            '<input class="f-inp" type="date" id="f-newdate" min="' + min + '" value="' + esc(draftEv.date) + '" aria-label="Exam date">' +
            (evs.length ? '<button type="button" class="f-x" data-act="rmdraft" aria-label="Cancel" title="Cancel">' + ic('x') + '</button>' : '') + '</div>'
          : '<button type="button" class="f-btn" data-act="addev">' + ic('plus') + 'Add a quiz or exam</button>');
    }
    function setDate(input) {
      const v = input.value;
      const err = $('#f-dateerr');
      const ok = /^\d{4}-\d{2}-\d{2}$/.test(v) && v >= dayFrom(0).toLocaleDateString('en-CA');
      err.textContent = ok || !v ? '' : 'Pick today or a later date.';
      if (!ok) return;
      if (input.dataset.ev) core.Events.update(input.dataset.ev, { date: v });
      else { core.Events.add({ kind: draftEv.kind, date: v }); draftEv = null; }
      drawDates();
      paint();
      const back = $('#f-dates .f-inp');
      if (back) back.focus({ preventScroll: true });
    }

    /* step 4 */
    async function check() {
      net = 'checking';
      drawNet();
      const mine = root;
      const r = await core.Sync.probe();
      if (root !== mine) return;
      net = r.ok ? 'ok' : r.why;
      drawNet();
      paint();
    }
    window.addEventListener('online', () => { if (root && net !== 'ok') check(); });
    window.addEventListener('offline', () => { if (root && net === 'ok') { net = 'offline'; drawNet(); } });
    window.addEventListener('beforeinstallprompt', () => setTimeout(() => { if (root) drawInstall(); }, 0));
    window.addEventListener('appinstalled', () => setTimeout(() => { if (root) drawInstall(); }, 0));

    const codeNow = () => (core.U().sync && core.U().sync.code) || '';
    function drawNet(msg) {
      const box = $('#f-net');
      if (!box) return;
      const code = codeNow();
      const WHY = {
        checking: ['Checking for sync…', 'One moment.'],
        ok: code ? ['This device is synced.', 'Your answers follow the code to every device that uses it.'] : ['Sync is available here.', 'One code links your devices. No account to make.'],
        none: ['This course has no sync.', 'A backup file does the same job by hand.'],
        file: ['You opened the app as a file.', 'Sync needs the web address. A backup file works from here.'],
        offline: ['You’re offline.', 'Save a backup file now. Sync shows up here once you’re back online.'],
        server: ['Your answers stay on this device.', 'To move them to another one, save a backup file. You can do that at any time, from Settings.']
      }[net];
      const nd = (icon, label, on) => '<div class="f-nd' + (on ? '' : ' f-idle') + '">' + ic(icon, on ? 'f-warm' : '') + '<span>' + label + '</span></div>';
      const bar = on => '<hr' + (on ? ' class="f-go"' : '') + '>';
      const linked = !!code;
      const path = net === 'ok' || linked
        ? nd('device-mobile', 'This device', true) + bar(linked) + nd(linked ? 'cloud-check' : 'cloud-slash', linked ? 'Synced' : 'No code yet', linked) + bar(linked) + nd('monitor', 'Other devices', linked)
        : nd('device-mobile', 'This device', true) + bar(!!saved) + nd('file-arrow-down', saved ? 'Saved ' + saved : 'Backup file', !!saved) + bar(false) + nd('monitor', 'Other device', false);
      const backup =
        '<div class="f-tile f-act2">' + ic('file-arrow-down', 'f-warm') + '<h3>Save a backup</h3><p class="f-fine">One <span class="mono">.json</span> file with your answers, cards and these choices. Keep it anywhere you trust.</p><div class="f-push">' + (saved ? '<p class="f-ok">' + ic('check-circle') + 'Saved to your downloads</p>' : '') +
        '<div class="f-row"><button type="button" class="f-btn' + (net === 'ok' || linked ? '' : '') + '" data-act="export">' + ic('download-simple') + 'Save backup</button></div></div></div>' +
        '<div class="f-tile f-act2">' + ic('file-arrow-up', 'f-warm') + '<h3>Bring one back</h3>' + (pend ? askHTML() : '<p class="f-fine">Open a backup you saved before, on this device or another.</p><div class="f-push">' + (imported ? '<p class="f-ok" role="status">' + ic('check-circle') + esc(imported) + '</p>' : '') + '<div class="f-row"><button type="button" class="f-btn" data-act="import">' + ic('upload-simple') + 'Choose a file</button></div></div>') + '</div>';
      const sync = linked
        ? '<div class="f-tile f-act2 f-wide">' + ic('cloud-check', 'f-warm') + '<h3>Your sync code</h3><p class="f-fine">Type it on your other device. Keep it private: anyone with it can open your progress.</p><div class="f-push"><span class="f-code">' + esc(code) + '</span><div class="f-row"><button type="button" class="f-btn f-pri" data-act="copy">' + ic('copy') + 'Copy code</button></div></div></div>'
        : net !== 'ok' ? '' :
          '<div class="f-tile f-act2">' + ic('cloud-check', 'f-warm') + '<h3>Start a sync code</h3><p class="f-fine">Makes a private code for this course. You type it on your other device.</p><div class="f-push"><div class="f-row"><button type="button" class="f-btn f-pri f-cue" data-act="code"' + (busyNet ? ' disabled' : '') + '>' + ic('key') + (busyNet === 'new' ? 'Creating…' : 'Create my code') + '</button></div></div></div>' +
          '<div class="f-tile f-act2">' + ic('key', 'f-warm') + '<h3>Already have a code?</h3><p class="f-fine">Type the one shown on your other device.</p><div class="f-push"><form class="f-join" novalidate><label class="sr" for="f-join">Sync code</label><input class="f-inp" id="f-join" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="20" placeholder="ABCD-EFGH-JKMN"' + (busyNet ? ' disabled' : '') + '><button type="submit" class="f-btn"' + (busyNet ? ' disabled' : '') + '>' + (busyNet === 'join' ? 'Checking…' : 'Connect') + '</button></form></div></div>';
      box.className = 'f-bento f-b4';
      box.innerHTML =
        '<div class="f-tile f-paper f-net"><div><h3 class="f-neth" role="status">' + (net === 'checking' ? '' : ic(net === 'ok' || linked ? 'cloud-check' : 'device-mobile', 'f-warm')) + '<span>' + WHY[0] + '</span></h3><p class="f-fine">' + WHY[1] + '</p>' +
        (inAppActive() ? '<p class="f-fine"><b>This in-app browser may forget your progress.</b> Open the page in Safari or Chrome to keep it.</p>' : '') +
        '<p class="f-err" id="f-neterr" role="alert">' + (msg || '') + '</p></div><div class="f-path" aria-hidden="true">' + path + '</div></div>' + sync + (net === 'checking' ? '' : backup);
    }
    function askHTML() {
      const rp = pend.stale > 0;
      return '<p class="f-fine"><b>This file holds ' + esc(core.Backup.what(pend)) + '.</b> ' + (rp
        ? 'Some answers are older than your last erase, so only Replace brings them back.'
        : 'Merge adds it to what is here. Replace swaps what is here for the file.') + '</p>' +
        '<div class="f-push"><div class="f-row"><button type="button" class="f-btn' + (rp ? '' : ' f-pri') + '" data-act="merge">Merge</button><button type="button" class="f-btn' + (rp ? ' f-pri' : '') + '" data-act="replace">Replace</button><button type="button" class="f-btn f-quiet" data-act="noimp">Cancel</button></div></div>';
    }
    function takeBackup(replace) {
      if (!pend) return;
      const at = step;
      const r = core.Backup.apply(pend, replace);
      pend = null;
      imported = r.msg;
      QN = null; draftEv = null;
      core.U().setup = { v: 1, done: !!edit, step: at };       /* importing never moves the student */
      core.save();
      core.toast(r.msg);
      { K.fresh(); redraw(); }
      drawDates(); drawNet(); paint();
    }
    async function link(kind, raw) {
      if (busyNet) return;
      busyNet = kind;
      drawNet();
      const mine = root;
      const r = kind === 'new' ? await core.Sync.create() : await core.Sync.join(raw);
      busyNet = '';
      if (root !== mine) return;
      if (!r.ok && (r.error === 'net' || r.error === 'server')) { const p = await core.Sync.probe(); if (root !== mine) return; net = p.ok ? 'ok' : p.why; }
      drawNet(r.ok ? '' : r.msg);
      paint();
      if (r.ok) {
        core.toast(kind === 'new' ? 'Sync code created' : 'Devices connected');
        const c = $('[data-act="copy"]');
        if (c) c.focus({ preventScroll: true });
      } else {
        const i = $('#f-join');
        if (kind === 'join' && i) { i.value = raw; i.setAttribute('aria-invalid', 'true'); i.focus({ preventScroll: true }); }
      }
    }

    /* step 5 */
    const sampleCard = () => (C().cards || []).find(k => k && k.front && k.back) || { kind: 'rule', front: 'What does “Solid” mean?', back: 'You got it right in two separate sessions, without guessing.' };
    function rhythmHTML() {
      const s = K.mine()[0] || sectionsList()[0] || {};
      const cr = creditsInfo();
      const lede = core.strip(s.lede || '');
      const read = lede ? (lede.length > 150 ? lede.slice(0, 147).replace(/\s+\S*$/, '') + '…' : lede) : 'A section takes a few minutes. Read it in one go.';
      const k = sampleCard();
      return '<div class="f-bento f-b5">' +
        '<div class="f-tile f-beatt"><h3>' + ic('book-open-text', 'f-warm') + 'Read<span class="f-pill" data-tp="r"></span></h3><p class="f-q">' + esc(read) + '</p><div class="f-push"><button type="button" class="f-btn f-cue" data-act="tread">' + ic('eye') + '<span></span></button></div></div>' +
        '<div class="f-tile f-beatt" style="--i:1"><h3>' + ic('check-circle', 'f-warm') + 'Check<span class="f-pill" data-tp="c"></span></h3><p class="f-q">You guess an answer and it turns out right. Do you know it?</p><div class="f-duo" role="group" aria-label="Answer"><button type="button" class="f-opt" data-act="tpick" data-v="y">' + '<span class="f-mark f-rd"></span>Yes</button><button type="button" class="f-opt" data-act="tpick" data-v="n"><span class="f-mark f-rd"></span>Not yet</button></div>' +
        '<div class="f-row f-push"><button type="button" class="f-guess" data-act="tguess">' + ic('flag') + 'I guessed</button><p class="f-fine" id="f-tout" role="status"></p></div></div>' +
        '<div class="f-tile f-beatt f-keept" style="--i:2"><h3>' + ic('cards', 'f-warm') + 'Keep<span class="f-pill" data-tp="k"></span></h3>' + flipHTML(k) + '</div>' +
        '<div class="f-tile f-paper" style="--i:3" id="f-inst"></div>' +
        (cr.any ? '<div class="f-tile f-paper" style="--i:4"><h3>' + ic('users-three', 'f-warm') + 'Course credits</h3>' + creditsListHTML() + '</div>' : '') +
        (showKit() ? '<div class="f-tile f-kit" style="--i:5"><h3>' + ic('squares-four', 'f-warm') + 'Built with Revision Kit</h3><p class="f-fine">Give your AI agent your slides and notes with this link, and it builds one for another subject.</p>' + kitLink('f-btn') + ic('github-logo') + 'Revision Kit on GitHub</a></div>' : '') +
        '</div>';
    }
    function drawInstall() {
      const box = $('#f-inst');
      if (!box) return;
      const st = core.Install.state();
      const list = os === 'ios'
        ? [['Tap <b>Share</b> in Safari', 'export'], ['Choose <b>Add to Home Screen</b>', 'plus-square'], ['Open it from the new icon', 'house']]
        : [['Open the Chrome <b>menu</b>', 'dots-three'], ['Tap <b>Add to Home screen</b>', 'plus-square'], ['Choose <b>Install</b>, then open it', 'download-simple']];
      box.innerHTML = '<h3>' + ic('device-mobile', 'f-warm') + 'Install to Home Screen</h3>' + (st.standalone
        ? '<p class="f-ok">' + ic('check-circle') + 'You’re using the installed app.</p>'
        : !st.web ? '<p class="f-fine">Open the app from its web address on your phone, then add it to your Home Screen.</p>'
        : st.captured ? '<p class="f-fine">It opens full screen, works offline and keeps your progress safer.</p><div class="f-push"><button type="button" class="f-btn f-pri" data-act="install">' + ic('download-simple') + 'Install</button></div>'
        : '<div class="f-seg" role="group" aria-label="Your phone"><button type="button" data-act="os" data-v="ios"' + pressed(os === 'ios') + '>iPhone Safari</button><button type="button" data-act="os" data-v="android"' + pressed(os === 'android') + '>Android Chrome</button></div>' +
          '<ol class="f-isteps">' + list.map((s, i) => '<li><span class="f-n">' + (i + 1) + '</span><span>' + s[0] + '</span>' + ic(s[1]) + '</li>').join('') + '</ol>');
    }

    /* ---- Paint: bring what is on the page in line with the app's state ---- */
    const press = (sel, on) => $$(sel).forEach(b => b.setAttribute('aria-pressed', String(!!on(b.dataset.v))));
    function receipts() {
      const t = scopeTotals();
      const u = core.U();
      const ev = core.Events.next();
      const per = core.dailyTarget().t;
      const code = codeNow();
      const src = srcs().filter(s => (u.offS || []).indexOf(s.id) < 0).length;
      const days = ev ? core.Events.days(ev) : null;
      const cw = pl(t.n, chPl(1), chPl(2));
      return [
        { long: [cw, pl(t.q, 'question'), src < srcs().length && pl(src, 'source')], short: [chAb() + ' ' + t.n + '/' + t.all, t.q + ' Qs'], say: cw + ', ' + pl(t.q, 'question') },
        { long: [colourName(), themeLabel(), core.Settings.scale() + '%'], short: [colourName(), core.Settings.scale() + '%'], say: colourName() + ', ' + themeLabel() },
        { long: [ev ? core.Events.name(ev) + ' ' + evWhen(days) : 'No exam date yet', per + ' a day'], short: [ev ? core.Events.name(ev) : 'No date yet', per + ' a day'], say: per + ' a day' },
        { long: code ? ['Synced', code] : ['On this device', saved ? 'backup saved ' + saved : 'no backup yet'], short: [code ? 'Synced' : 'This device', saved && !code ? 'saved' : ''], say: code ? 'Synced with a code' : 'On this device' },
        { long: ['Read, check, keep'], short: ['Rhythm', ''], say: ev ? core.Events.name(ev) + ' ' + evWhen(days) : 'Ready when you are' }
      ];
    }
    function paint() {
      if (!root) return;
      const u = core.U();
      const t = scopeTotals();
      const p = core.Pace.plan();
      const ev = p.ev;
      const real = Array.isArray(C().sections) && C().sections.length > 0;
      $('.f-tele').innerHTML = [[t.n, t.n === 1 ? chPl(1) : chPl(2)], real && [t.secs, t.secs === 1 ? 'section' : 'sections'], t.q && [t.q, t.q === 1 ? 'question' : 'questions']].filter(Boolean)
        .map(([n, w]) => '<span><b>' + n.toLocaleString('en-GB') + '</b> ' + esc(w) + '</span>').join('') + '<span>' + (ev ? esc(core.Events.name(ev)) + ' <b>' + evWhen(p.D) + '</b>' : 'No exam date') + '</span>';

      press('[data-act="ch"]', v => u.off.indexOf(v) < 0);
      press('[data-act="src"]', v => u.offS.indexOf(v) < 0);
      $$('.f-cht').forEach(el => {
        const id = el.dataset.v;
        const m = counts()[id] || {};
        const all = chN(id, []);
        const n = chN(id, u.offS);
        const on = u.off.indexOf(id) < 0;
        el.classList.toggle('f-off', !on || !n);
        el.querySelector('.f-mq').textContent = !on ? 'Not in plan' : (n ? (n === all ? n + ' Qs' : n + ' of ' + all + ' Qs') : 'No questions');
        el.querySelectorAll('.f-bar i').forEach(b => { b.style.flexBasis = (on && all && u.offS.indexOf(b.dataset.s) < 0 ? (m[b.dataset.s] || 0) / all * 100 : 0) + '%'; });
      });
      $$('.f-srcs .f-chip').forEach(b => { b.querySelector('.f-c').textContent = Object.keys(counts()).reduce((a, ch) => a + (counts()[ch][b.dataset.v] || 0), 0); });
      $('.f-big').textContent = t.q.toLocaleString('en-GB');
      $('.f-tally .f-fine').textContent = (t.min ? t.min + ' minutes of reading in ' : 'in ') + pl(t.n, chPl(1), chPl(2));

      $$('[data-look]').forEach(el => {
        const html = LOOK[el.dataset.look](true);
        if (el.dataset.h === html) return;
        const a = document.activeElement;
        const v = el.contains(a) ? a.dataset.v : null;
        el.dataset.h = html;
        el.innerHTML = html;
        if (v !== null) { const b = Array.from(el.querySelectorAll('button')).find(x => x.dataset.v === v); if (b) b.focus({ preventScroll: true }); }
      });

      const g = core.Pace.goal();
      $('[data-act="noexam"]').setAttribute('aria-checked', String(core.Events.off()));
      if (!$('#f-dates').firstChild || $('#f-dates').hidden !== core.Events.off()) drawDates();
      press('[data-act="goal"]', v => v === g.mode);
      const b = $$('.f-goals b');
      b[0].textContent = 10; b[1].textContent = p.auto; if (b[2]) b[2].textContent = 35;
      $('.f-cust').classList.toggle('f-on', g.mode === 'custom');
      $('.f-cust output').textContent = g.mode === 'custom' ? g.n : 20;
      drawPace($('#f-pace'), p);

      const pill = (k, on, txt, cls) => { const e = $('[data-tp="' + k + '"]'); e.className = 'f-pill' + (cls || (on ? ' f-on' : '')); e.textContent = txt; };
      $('[data-act="tread"] span').textContent = demo.read ? 'Mark unread' : 'Mark as read';
      pill('r', demo.read, demo.read ? 'Read' : 'Not read');
      pill('k', demo.flip, demo.flip ? 'Turned' : 'Not turned');
      const right = demo.pick === 'n';
      pill('c', false, !demo.pick ? 'Not checked' : demo.guess ? 'Guessed' : right ? 'Known' : 'Missed', !demo.pick ? '' : right && !demo.guess ? ' f-on' : ' f-gs');
      $$('[data-act="tpick"]').forEach(o => {
        const me = demo.pick === o.dataset.v;
        o.setAttribute('aria-pressed', String(me));
        o.className = 'f-opt' + (me ? (right ? ' f-ok' : ' f-no') : '');
        o.querySelector('.f-mark').innerHTML = me ? ic(right ? 'check' : 'x') : '';
      });
      $('[data-act="tguess"]').setAttribute('aria-pressed', String(!!demo.guess));
      $('#f-tout').textContent = !demo.pick ? 'Lucky guesses still need work.' : demo.guess ? (right ? 'Right, but unsure, so it comes back in Weak spots.' : 'Wrong and unsure, so it comes back in Weak spots.') : right ? 'Right. Tap “I guessed” and it comes back until you’re sure.' : 'A lucky guess isn’t knowing. It would come back in Mistakes.';
      if (!$('#f-inst').firstChild) drawInstall();
      rows();
    }
    const strips = n => !edit && n > 3 && Array.from(seen).filter(x => x < n).length >= 3;
    function rows() {
      const r = receipts();
      $$('.f-step').forEach((el, i) => { el.querySelector('.f-fr .f-val').innerHTML = (i === 1 ? '<i class="f-dot"></i>' : '') + r[i].long.filter(Boolean).map(esc).join('<i></i>'); });
      $('.f-stripin').innerHTML = NAMES.map((nm, i) => (i < step - 1 && seen.has(i + 1)
        ? '<button type="button" class="f-done1" data-act="goto" data-v="' + (i + 1) + '" aria-label="Edit ' + nm.toLowerCase() + ': ' + esc(r[i].short.filter(Boolean).join(', ')) + '" title="Edit ' + nm.toLowerCase() + '">' + (i === 1 ? '<i class="f-dot"></i>' : ic('check-circle', 'f-warm')) + '<span>' + esc(r[i].short[0]) + '</span>' + (r[i].short[1] ? '<span class="mono">' + esc(r[i].short[1]) + '</span>' : '') + '</button>' : '')).join('');
      $$('.f-prog li').forEach((l, i) => { l.className = i === step - 1 ? 'f-half' : (seen.has(i + 1) ? 'f-on' : ''); });
      const pt = $('.f-progt');
      if (pt) pt.textContent = step ? step + ' of 5' : '';
      const nx = $('.f-bot [data-act="next"]');
      const lab = edit ? 'Done' : (step === 5 ? 'Start studying' : 'Continue');
      if (nx.dataset.l !== lab) { nx.dataset.l = lab; nx.innerHTML = lab + (edit ? '' : ic('arrow-right', 'f-arr')); }
      $('.f-say2').textContent = step ? r[step - 1].say : '';
    }
    function folds() {
      const st = strips(step);
      $('#f-strip').classList.toggle('f-open', st);
      $$('.f-step').forEach((el, i) => {
        const cur = i === step - 1;
        const did = seen.has(i + 1);
        el.querySelector('.f-fs').classList.toggle('f-open', cur);
        el.querySelector('.f-fr').classList.toggle('f-open', !edit && !cur && did && !(st && i < step - 1));
        el.querySelector('.f-ft').classList.toggle('f-open', !edit && !cur && !did);
      });
    }
    function glide(to) {
      cancelAnimationFrame(glideF);
      const box = root;
      const from = box.scrollTop;
      const t0 = performance.now();
      if (calm() || Math.abs(to - from) < 2) { box.scrollTop = to; return; }
      const f = t => { const k = Math.min(1, Math.max(0, (t - t0) / 640)); box.scrollTop = from + (to - from) * (1 - Math.pow(1 - k, 4)); if (k < 1) glideF = requestAnimationFrame(f); };
      f(t0);
    }
    function say(t) { const l = $('#f-live'); if (l) l.textContent = t; }

    function showStep(n, instant) {
      const was = step;
      step = n;
      seen.add(n);
      if (!edit) remember(false);
      core.navSlot();
      if (n === 4 && net !== 'ok') check();
      const cov = $('#cover');
      const set = $('#setup');
      if (!cov.hidden && !cov.classList.contains('f-up')) {
        cov.classList.add('f-up');
        cov.inert = true;
        const c = cov;
        setTimeout(() => { if (c.classList.contains('f-up')) c.hidden = true; }, calm() ? 0 : 900);
      }
      set.inert = false;
      core.Settings.cover(false);
      rows();
      const el = $$('.f-step')[n - 1];
      const L = $('#f-ledger');
      /* measure the resting layout first, then play towards it: stay put when the step fits, else bring its heading up */
      L.classList.add('f-still');
      folds();
      const y = root.scrollTop;
      const r = el.getBoundingClientRect();
      const topY = r.top + y;
      const to = topY + r.height <= root.clientHeight - $('.f-bot').offsetHeight + 1 ? 0 : Math.max(0, topY - $('.f-top').offsetHeight);
      if (!instant && !calm() && was && was !== n) {
        step = was;
        folds();
        void L.offsetHeight;
        root.scrollTop = y;
        L.classList.remove('f-still');
        void L.offsetHeight;
        step = n;
        folds();
        glide(to);
      } else {
        void L.offsetHeight;
        L.classList.remove('f-still');
        root.scrollTop = to;
      }
      if (!calm()) { $$('.f-step').forEach(s => s.classList.remove('f-unfold')); void el.offsetWidth; el.classList.add('f-unfold'); }
      el.querySelector('h2').focus({ preventScroll: true });
      say(edit ? 'Change ' + NAMES[n - 1].toLowerCase() : 'Step ' + n + ' of 5. ' + NAMES[n - 1] + '.');
      
    }
    function showCover() {
      step = 0;
      remember(false);
      const cov = $('#cover');
      cov.hidden = false;
      cov.inert = false;
      void cov.offsetHeight;
      cov.classList.remove('f-up');
      cov.classList.add('f-enter');
      $('#setup').inert = true;
      core.Settings.cover(true);
      cov.querySelector('h1').focus({ preventScroll: true });
      say('Cover');
    }

    /* ---- Events. Nothing in setup reaches the app's own click handlers. ---- */
    function retire(e) {
      const s = e.target.closest && e.target.closest('.f-step');
      if (s && e.target.closest('.f-body') && e.target.closest('button,input,a')) s.classList.add('f-touched');
    }
    const ACT = {
      next: () => { if (edit || step === 5) finish(); else showStep(step + 1); },
      back: () => { if (step <= 1) showCover(); else showStep(step - 1); },
      skip: finish,
      goto: v => showStep(+v),
      ch: v => flip('off', v),
      src: v => flip('offS', v),
      'set-theme': v => { core.Settings.setTheme(v); fade(); paint(); },
      'set-accent': v => { core.Settings.setAccent(v); fade(); paint(); },
      'set-fs': v => {      /* everything changes size: hold the control under the finger */
        const tile = $('[data-look="size"]');
        const y = tile.getBoundingClientRect().top;
        core.Settings.setScale(v);
        paint();
        root.scrollTop += tile.getBoundingClientRect().top - y;
      },
      noexam: () => { core.Events.setOff(!core.Events.off()); $('#f-dateerr').textContent = ''; drawDates(); paint(); },
      addev: () => { draftEv = { kind: 'quiz', date: '' }; drawDates(); $('#f-dates [data-act="kind"]').focus({ preventScroll: true }); },
      rmdraft: () => { draftEv = null; drawDates(); $('[data-act="addev"]').focus({ preventScroll: true }); },
      rmev: v => { core.Events.remove(v); drawDates(); paint(); const f = $('#f-dates button'); if (f) f.focus({ preventScroll: true }); },
      kind: v => { draftEv.kind = v; drawDates(); $('#f-dates [data-act="kind"][data-v="' + v + '"]').focus({ preventScroll: true }); },
      goal: v => { core.Pace.setGoal(v, core.Pace.goal().n || 20); paint(); },
      dec: () => bump(-5),
      inc: () => bump(5),
      probe: check,
      code: () => link('new'),
      copy: () => { const c = codeNow(); try { navigator.clipboard.writeText(c).then(() => core.toast('Code copied'), () => core.toast(c)); } catch (e) { core.toast(c); } },
      export: () => { core.Settings.exportFile(); saved = new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }); drawNet(); paint(); core.toast('Backup saved to your downloads'); },
      import: () => core.Backup.pick(b => { if (!root) return; if (b.error) { core.toast(b.error); return; } pend = b; if (!hasAnyProgress()) takeBackup(b.stale > 0); else { drawNet(); const m = $('#f-net [data-act="merge"]'); if (m) m.focus({ preventScroll: true }); } }),
      merge: () => takeBackup(false),
      replace: () => takeBackup(true),
      noimp: () => { pend = null; drawNet(); },
      install: () => { core.Install.go(); setTimeout(() => { if (root) drawInstall(); }, 400); },
      os: v => { os = v; drawInstall(); const b = $('[data-act="os"][data-v="' + v + '"]'); if (b) b.focus({ preventScroll: true }); },
      tread: () => { demo.read = !demo.read; paint(); },
      tpick: v => { demo.pick = v; paint(); },
      tguess: () => { demo.guess = !demo.guess; paint(); },
      'labs-krev': () => { demo.flip = !demo.flip; $('.flip').setAttribute('aria-pressed', String(demo.flip)); paint(); }
    };
    function bump(d) { const g = core.Pace.goal(); core.Pace.setGoal('custom', (g.mode === 'custom' ? g.n : 20) + (g.mode === 'custom' ? d : 0)); paint(); }
    let fadeT = 0;
    function fade() { if (calm()) return; root.classList.add('f-theming'); clearTimeout(fadeT); fadeT = setTimeout(() => { if (root) root.classList.remove('f-theming'); }, 420); }
    function onClick(e) {
      e.stopPropagation();
      if (!root) return;
      retire(e);
      let b = e.target.closest('[data-act]');
      if (b && !b.disabled && ACT[b.dataset.act]) ACT[b.dataset.act](b.dataset.v || '');
    }
    function onInput(e) {
      e.stopPropagation();
      retire(e);
      if (e.target.id !== 'f-join') return;
      const v = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 12);
      e.target.value = v.replace(/(.{4})(?=.)/g, '$1-');
      e.target.removeAttribute('aria-invalid');
      $('#f-neterr').textContent = '';
    }
    function onChange(e) {
      e.stopPropagation();
      if (e.target.type === 'date') setDate(e.target);
    }
    function onSubmit(e) {
      e.preventDefault();
      e.stopPropagation();
      link('join', $('#f-join').value);
    }

    return { maybeOpen, open, back, lock, isOpen: () => !!root };
  })();

    return Flow;
  })();

  /* ───────── 10. What app.js asks of the layout ───────── */
  let booted = false;
  function render() {
    K.fresh();
    if (!booted) {
      booted = true; const st = core.stash && core.stash.labs || {};
      Object.keys(st).forEach(k => { const q = K.Q[k.slice(2)]; if (/^c:/.test(k) && q) X[k] = { q, r: { a: st[k] }, mode: 'check' }; });
      mount(); route(true); Setup.maybeOpen();
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { Object.keys(last).forEach(k => delete last[k]); glides(document); });
      const u = U(); if (!u.v5) { u.v5 = 1; save(); if (K.any()) setTimeout(() => { if (!$('#toast.on') && !$('#app dialog[open]')) toast('A new look. Your progress is all here.'); }, 900); }
      return true;
    }
    if (R.key !== location.hash) route(); else soft();
    Setup.lock();
    return true;
  }
  /* something changed that the student didn't do here (sync, another tab): refresh what shows it, never what they are typing in */
  function soft() {
    K.fresh(); if (!booted) return true;
    look();
    if ($('#set').open && !$('#set').contains(document.activeElement && /^(INPUT|SELECT)$/.test(document.activeElement.tagName) ? document.activeElement : null)) drawSet();
    if (['home', 'sections', 'practise', 'papers'].includes(R.view)) redraw(); else if (R.view === 'read') { tocSync(); endPanel(); readScroll(true); }
    return true;
  }
  function onSync() {
    if (!main) return; const s = syncNow(), bad = s === 'err' || s === 'gone';
    $$('.pip').forEach(p => { p.hidden = !bad; });
    if ($('#set').open && !evEdit && !busyNet && !pend) { const l = $('#syst'); if (setG === 'data' && l && !bad) l.textContent = core.Sync.state().last.msg || 'Synced'; else if (!/^(INPUT|SELECT)$/.test((document.activeElement || {}).tagName)) drawSet(); }
  }
  /* unfinished answers cross an update's reload */
  const drafts = () => { const o = {}; Object.keys(X).forEach(k => { const x = X[k]; if (/^c:/.test(k) && !x.r.done && x.r.a != null && (typeof x.r.a !== 'object' || x.r.a.some(v => v !== '' && v != null))) o[k] = x.r.a; }); return o; };
  const typingNow = () => { const a = document.activeElement; return !!a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && a.type !== 'checkbox'; };

  window.REVISION_LABS = {
    enabled: () => true, render, softRefresh: soft, onSync,
    drawSettings: () => { K.fresh(); if (main && $('#set').open) drawSet(); return true; },
    applyHash: () => true, onHash() {}, searchGo: () => false, fabObstacles: () => [],
    startTour: () => Setup.open({ step: 0 }), setupBack: Setup.back,
    drafts, busy: () => typingNow() || !!(main && $('#app dialog[open]')) || Object.keys(drafts()).length > 0,
    _k: K
  };
})();
