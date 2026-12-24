/* ==========================================================================
   Revision engine v4.3.0 — the 4.x layout (Setup, Home, Sections, Practise,
   Exam, Settings, Search, deep links). The default unless ?classic=1,
   U.classic === true, or C.layout === 'classic'.
   ========================================================================== */
(function () {
  'use strict';
  const core = window.REVISION && window.REVISION._core;
  if (!core) return;

  /* stroked micro-marks: the Seen/Checked/Solid dots and the tick that draws itself need a stroke, not a duotone */
  const TICK = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M2.5 7.5L5.5 10.5L11.5 3.5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" pathLength="1"/></svg>';
  const CROSS = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M3.5 3.5L10.5 10.5M10.5 3.5L3.5 10.5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  /* Icons come from the one Phosphor registry in app.js; these are this file's names for them */
  const ICON = {};
  Object.entries({
    home: 'house', list: 'list-bullets', target: 'target', exam: 'timer', search: 'magnifying-glass', arrowR: 'arrow-right', arrowL: 'arrow-left', chev: 'caret-down',
    book: 'book-open-text', info: 'info', close: 'x', tick: 'check', cross: 'x', flag: 'flag', flip: 'arrows-clockwise', warn: 'warning', calendar: 'calendar-blank',
    filter: 'funnel', sliders: 'shuffle', moon: 'moon', sun: 'sun', spark: 'sparkle', play: 'play', next: 'arrow-right', prev: 'arrow-left', more: 'caret-right',
    up: 'arrow-up', down: 'arrow-down', drawer: 'sidebar-simple', checkcircle: 'check-circle', dup: 'copy-simple', del: 'trash', gear: 'sliders-horizontal', cog: 'sliders-horizontal',
    sync: 'arrows-clockwise', download: 'download-simple', upload: 'upload-simple', sigma: 'sigma', stack: 'stack', grid: 'squares-four', retry: 'arrows-clockwise',
    plus: 'plus', edit: 'pencil-simple', eye: 'eye', expand: 'arrows-out-simple', note: 'note-pencil', papers: 'exam'
  }).forEach(([k, n]) => { ICON[k] = core.ICO[n]; });

  const DRAFT = Object.assign({}, core.stash && core.stash.labs); /* unsaved inline responses keyed by q.id (they survive an update's reload) */
  const REVEALED = {};     /* Keep card reveal flags keyed by card.id */
  const WRITTEN_REV = {};  /* written question model-answer reveal flags keyed by q.id */
  const PEEK_OPEN = {};    /* manual toggle overrides for .peek keyed by q.id */
  const RETRY_Q = {};      /* local re-attempt lock release keyed by q.id */
  const UNSURE_Q = {};     /* pre-answer "I guessed" toggle keyed by q.id */
  const STEPS_OPEN = {};   /* how many q.steps are revealed, keyed by q.id (UI only, never saved) */
  const GUESS_UNDO = {};   /* snapshot for undoing post-answer "I guessed" keyed by q.id */
  const OPEN_MISTAKE = {}; /* expanded mistake <details> in desktop drawer keyed by q.id */
  const NUM_ERR = {};      /* inline numeric parse errors keyed by q.id */

  const TYPES_LABEL = {
    mcq: 'Multiple choice',
    tf: 'True / false',
    multi: 'Multi-select',
    num: 'Numeric',
    cloze: 'Fill the blanks',
    match: 'Matching',
    order: 'Ordering',
    short: 'Short answer',
    essay: 'Essay'
  };
  const DIFF_LABEL = ['', 'Core', 'Standard', 'Challenge'];
  const LTR = 'ABCDEFGHJK';

  let activeSec = null;
  let activeModel = null;
  let activeView = null; /* 'home' | 'sections' | 'section' | 'practice' | 'exam' | 'mock' | null */
  let sectionsMode = false;
  let pendingSecId = null;
  let pendingBeatId = null;
  let pendingCardId = null;
  let pendingFlashSel = null;
  let skipRestoreScroll = false;
  let scrollHandler = null;
  let resizeHandler = null;
  let resumeTimer = null;
  let swipeBoundEl = null;
  let curBeatId = null;
  let drawerOverlay = false; /* 1024-1439: the drawer is an overlay, closed until asked */
  let listenersBound = false;
  let classicTopHTML = null;
  let classicBnavHTML = null;

  /* C5 Exam / Mock / Cram / Subviews state */
  let examSub = null;      /* null | 'cram' | 'papers' | 'frameworks' | 'essay' */
  let mockIdx = 0;
  let mockTimer = null;
  let mockShowAll = false;
  let mockResFilter = 'all'; /* 'all' | 'wrong' | 'skipped' | 'flagged' */
  let mockReviewOpen = {};
  let mockCustN = false;
  let mockOptsOpen = false;
  let mockGuessUndo = {};
  let cramCh = 'all';
  let cramWeak = false;
  let cramTab = 'formulas'; /* 'formulas' | 'symbols' | 'ideas' | 'traps' */
  let cramQ = '';
  let cramHideMean = false;          /* Symbols drill: meanings hidden until asked (memory only) */
  const SYM_SHOWN = Object.create(null);
  let ppResetArm = false;
  let trapsCache = null;
  let setupChecked = false;

  /* C6 Settings state */
  let setGroup = 'sync';
  let setSub = '';
  let setSlideDir = '';
  let lastResetAt = 0;

  const quick5 = {
    open: false,
    qids: [],
    idx: 0
  };

  const pract = {
    door: 'continue',   /* 'continue' | 'weak' | 'mistakes' */
    filter: '',         /* legacy single filter from deep links ('sec:<id>' | 'ch:<id>'); adopted into pract.f */
    f: null,            /* inline filter bar selections: { secs, types, srcs, st } each null (= all) or a Set of keys; mirrored to U.prf */
    queues: { continue: [], weak: [], mistakes: [] },
    reasons: {},        /* qid -> label ('Shaky' | 'Likely' | 'Due' | 'Weakest new' | 'Wrong last time' | 'Missed recently') */
    idx: { continue: 0, weak: 0, mistakes: 0 },
    knownSig: null,
    swipeDir: 0
  };

  const hasText = v => v != null && (typeof v === 'object' ? Object.values(v).some(hasText) : typeof v === 'number' ? v >= 0 : String(v).trim() !== '');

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

  function enabled() {
    try {
      const s = location.search;
      if (/(?:^|[?&])labs=1(?:&|$)/.test(s)) return true;
      if (/(?:^|[?&])classic=1(?:&|$)/.test(s)) return false;
    } catch (e) {}
    const u = core.U();
    if (typeof u.classic === 'boolean') return !u.classic;
    return C().layout !== 'classic';
  }

  function reducedMotion() {
    try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; }
  }

  function C() { return core.C || {}; }
  // Course's own word for a chapter (e.g. 'Lecture'); 'Ch' / 'chapter' when unset.
  function chW() { return C().chapterWord || ''; }
  function chAb() { return chW() || 'Ch'; }
  /* the course's word in running text; a short label like 'Ch' reads as 'chapter' */
  function chPl(n) { return n === 1 ? core.chSg() : core.chPl(); }

  function secCanon(id) {
    const c = C();
    const s = String(id || '').replace(/^s-/, '');
    return (c.secAlias && c.secAlias[s]) || s;
  }

  let cachedSecSrc = null;
  let cachedSecList = null;

  /* Virtual chapter-sections let no-sections courses run in the new layout (Plan 09 D2). */
  function sectionsList() {
    const c = C();
    if (Array.isArray(c.sections) && c.sections.length > 0) return c.sections;
    if (cachedSecSrc === c && cachedSecList) return cachedSecList;
    const chs = Array.isArray(c.chapters) ? c.chapters : [];
    const qs = Array.isArray(c.questions) ? c.questions : [];
    cachedSecSrc = c;
    cachedSecList = chs.map(ch => ({
      id: ch.id,
      ch: ch.id,
      title: ch.title || ch.short || ('Chapter ' + (ch.n != null ? ch.n : ch.id)),
      lede: ch.intro || '',
      beats: [],
      checks: qs.filter(q => q && q.ch === ch.id).map(q => q.id),
      _virtual: true
    }));
    return cachedSecList;
  }

  function hasSections() {
    return sectionsList().length > 0;
  }

  function findSection(id) {
    const want = secCanon(id);
    if (!want) return null;
    const secs = sectionsList();
    return secs.find(s => s.id === want || secCanon(s.id) === want) || null;
  }

  function byId(arr, key) {
    const m = Object.create(null);
    (arr || []).forEach(x => { if (x && x[key] != null) m[x[key]] = x; });
    return m;
  }

  function qMap() { return byId(C().questions, 'id'); }
  function chMap() { return byId(C().chapters, 'id'); }
  function chapterIntro(chId, chObj) {
    if (chObj && chObj.intro) return String(chObj.intro);
    const notes = String(((C().notes || {})[chId]) || '');
    const i = notes.search(/<h3\b/i);
    const head = i < 0 ? '' : notes.slice(0, i);
    const txt = head.replace(/<[^>]*>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();
    const m = txt.match(/^.*?[.!?](?:\s|$)/);
    return (m ? m[0] : txt).trim();
  }

  function parseSectionHash(raw) {
    const clean = String(raw || '').replace(/^#\/?/, '');
    if (!clean) return null;
    const parts = clean.split('/').map(s => { try { return decodeURIComponent(s); } catch (e) { return s; } });
    if (parts[0] === 's' && parts[1]) {
      return findSection(parts[1]);
    }
    if (parts[0] === 'notes' && parts[2]) {
      const s = findSection(parts[2]);
      if (s && (!parts[1] || s.ch === parts[1])) return s;
      return s;
    }
    return null;
  }

  function resolveTargetSection() {
    const u = core.U();
    const secs = sectionsList();
    if (!secs.length) return null;

    if (pendingSecId) {
      const s = findSection(pendingSecId);
      pendingSecId = null;
      if (s) return s;
    }

    const fromLoc = parseSectionHash(location.hash);
    if (fromLoc && (!u.notes || fromLoc.ch === u.notes || /^#\/?s\//.test(location.hash))) {
      return fromLoc;
    }

    if (core.hashFor) {
      const fromCore = parseSectionHash(core.hashFor());
      if (fromCore && fromCore.ch === u.notes) return fromCore;
    }

    if (u.resume && u.resume.sec) {
      const s = findSection(u.resume.sec);
      if (s && (!u.notes || s.ch === u.notes)) return s;
    }

    if (u.notes) {
      const inCh = secs.find(s => s.ch === u.notes);
      if (inCh) return inCh;
    }

    return secs[0] || null;
  }

  function sectionUrlHash(sec) {
    return '#notes/' + encodeURIComponent(sec.ch) + '/s-' + encodeURIComponent(sec.id);
  }

  const EXAM_TABS = { mock: 1, papers: 1, frameworks: 1, essay: 1, formulas: 1, keys: 1 };

  function dispSec(id) {
    return String(id || '').replace(/-/g, '.');
  }

  function courseCode() {
    const c = C();
    if (c.code) return String(c.code);
    if (c.shortTitle) return String(c.shortTitle);
    const t = String(c.title || 'Course').trim();
    const m = t.match(/^[A-Z]{2,6}\d{2,4}/);
    return m ? m[0] : t.slice(0, 10);
  }

  function brandLetter() {
    const code = courseCode().trim();
    const ch = (code || C().title || 'C').replace(/[^A-Za-z0-9]/g, '').charAt(0);
    return (ch || 'C').toUpperCase();
  }

  function secPrefix(sec) {
    if (!sec) return '';
    return sec._virtual ? chAb() + ' ' + (sec.sn || sec.id) : '§' + dispSec(sec.id);
  }

  function secLabel(sec) {
    if (!sec) return '';
    return sec._virtual ? ('Chapter ' + (sec.sn || sec.id)) : ('§' + dispSec(sec.id));
  }

  /* ---- Exam events (U.events, via core.Events) ---- */
  function evWhen(days) { return days === 0 ? 'today' : (days === 1 ? 'tomorrow' : 'in ' + days + ' days'); }

  /* 'off' (No exam dates) | 'empty' (nothing added) | 'past' (all behind us) | 'next' */
  function datesMode() {
    const E = core.Events;
    if (E.off()) return 'off';
    if (!E.list().length) return 'empty';
    return E.next() ? 'next' : 'past';
  }

  function daysUntilExam() {
    const info = examInfo();
    return info ? info.days : null;
  }

  /* "Final · in 23 days"; empty when there is no upcoming event or dates are off */
  function examShort() {
    const info = examInfo();
    return info ? info.label + ' · ' + evWhen(info.days) : '';
  }

  function examDateShort() {
    const info = examInfo();
    if (!info || !info.date) return '';
    return info.date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
  }

  function examChipHTML() {
    const mode = datesMode();
    if (mode === 'off' || mode === 'past') return '';
    if (mode === 'empty') {
      return '<button type="button" class="dayschip" data-act="settings" data-sub="exam">' + ICON.calendar + '<span>Add exam date</span></button>';
    }
    const info = examInfo();
    const n = info.days;
    const t = n === 0 ? 'Today' : (n === 1 ? '1 day' : n + ' days');
    return '<button type="button" class="dayschip" data-act="settings" data-sub="exam" aria-label="' + core.esc(examShort()) + '. Exam dates" title="Exam dates">' +
      ICON.calendar + '<span class="dc-k">' + core.esc(info.label) + ' · </span><span>' + t + '</span></button>';
  }

  function topbarHTML() {
    const c = C();
    const code = courseCode();
    const name = c.shortTitle || c.title || 'Revision';
    return '<div class="top-in">' +
      '<button type="button" class="brand" data-tab="home" aria-label="Home">' +
        '<span class="brand-badge">' + core.esc(brandLetter()) + '</span>' +
        '<span class="brand-txt"><span class="brand-code">' + core.esc(code) + '</span><span class="brand-name">' + core.esc(name) + '</span></span>' +
      '</button>' +
      '<div class="top-actions">' + examChipHTML() +
        '<button type="button" class="iconbtn" data-act="settings" aria-label="Settings" title="Settings">' + ICON.gear + '</button>' +
      '</div></div>';
  }

  function labsBnavDest() {
    const u = core.U();
    if (sectionsMode || activeView === 'sections' || activeView === 'section' || u.tab === 'notes') return 'sections';
    if (u.tab === 'practice' || EXAM_TABS[u.tab] || activeView === 'exam' || activeView === 'mock') return 'mock';
    if (u.tab === 'home' || activeView === 'home') return 'home';
    return '';
  }

  function bnavHTML() {
    const dest = labsBnavDest();
    const items = [
      ['home', 'Home', ICON.home, 'data-tab="home"'],
      ['sections', 'Sections', ICON.list, 'data-act="labs-sections"'],
      ['mock', 'Practise', ICON.target, 'data-tab="mock"'],
      ['search', 'Search', ICON.search, 'data-act="search"']
    ];
    return '<i class="bnind" aria-hidden="true"></i>' + items.map(([id, label, ic, attr]) => {
      const cur = dest === id ? ' aria-current="page"' : '';
      return '<button type="button" ' + attr + cur + ' aria-label="' + core.esc(label) + '">' + ic + '<span>' + core.esc(label) + '</span></button>';
    }).join('');
  }

  function ensureLabsTop(viewName) {
    const top = document.querySelector('.top');
    if (!top) return;
    if (classicTopHTML === null) classicTopHTML = top.innerHTML;
    const m = core.U().mock;
    const mockActive = !!(m && !m.done && Array.isArray(m.ids) && m.ids.length);
    const hideTop = viewName === 'section' || (viewName === 'mock' && mockActive);
    top.hidden = hideTop;
    top.innerHTML = hideTop ? '' : topbarHTML();
  }

  function ensureLabsBnav(viewName) {
    const bn = document.querySelector('.bnav');
    if (!bn) return;
    if (classicBnavHTML === null) classicBnavHTML = bn.innerHTML;
    if (!bn.querySelector('[data-act="labs-sections"]') || !bn.querySelector('.bnind')) {
      bn.innerHTML = bnavHTML();
    } else {
      const dest = labsBnavDest();
      const ids = ['home', 'sections', 'mock', 'search'];
      Array.from(bn.querySelectorAll('button')).forEach((b, i) => {
        if (ids[i] && ids[i] === dest) b.setAttribute('aria-current', 'page');
        else b.removeAttribute('aria-current');
      });
    }
    const bnIds = ['home', 'sections', 'mock'];
    const bi = bnIds.indexOf(labsBnavDest());
    bn.style.setProperty('--n', '4');
    bn.style.setProperty('--i', Math.max(0, bi));
    bn.classList.toggle('noind', bi < 0);
  }

  function restoreClassicChrome() {
    const top = document.querySelector('.top');
    if (top) {
      top.hidden = false;
      if (classicTopHTML !== null) {
        top.innerHTML = classicTopHTML;
        classicTopHTML = null;
      }
    }
    const bn = document.querySelector('.bnav');
    if (bn) {
      bn.classList.remove('noind');
      bn.style.removeProperty('--n');
      bn.style.removeProperty('--i');
      if (classicBnavHTML !== null) {
        bn.innerHTML = classicBnavHTML;
        classicBnavHTML = null;
      }
    }
  }

  function syncNavChrome(viewName) {
    const u = core.U();
    const dest = labsBnavDest();
    const on = !!(enabled() && hasSections());
    document.body.classList.toggle('labs-on', on);
    document.body.classList.toggle('labs-home', viewName === 'home');
    document.body.classList.toggle('labs-sections', viewName === 'sections');
    document.body.classList.toggle('labs-section', viewName === 'section');
    document.body.classList.toggle('labs-practice', viewName === 'practice');
    document.body.classList.toggle('labs-exam', viewName === 'exam');
    document.body.classList.toggle('labs-mock', viewName === 'mock');
    document.body.dataset.view = viewName === 'sections' ? 'sections' : u.tab;
    document.querySelectorAll('.rail [data-tab]').forEach(b => {
      b.setAttribute('aria-current', b.dataset.tab === u.tab ? 'page' : 'false');
    });
    const mb = document.querySelector('[data-act="more"]');
    if (mb) mb.setAttribute('aria-current', 'false');
    if (on) {
      ensureLabsTop(viewName);
      ensureLabsBnav(viewName);
    } else {
      restoreClassicChrome();
    }
    const spNav = document.querySelector('#spine .spine-nav');
    if (spNav) {
      spNav.querySelectorAll('button').forEach(b => {
        const onF = u.tab === 'formulas' || examSub === 'cram';
        const bDest = b.dataset.sub === 'cram' ? 'formulas' : (b.dataset.tab || (b.dataset.act === 'labs-sections' ? 'sections' : ''));
        const cur = bDest === 'formulas' ? onF : (bDest && bDest === dest && !(bDest === 'mock' && onF));
        b.setAttribute('aria-current', cur ? 'page' : 'false');
      });
    }
  }

  function clearMockTimer() {
    if (mockTimer) {
      clearInterval(mockTimer);
      mockTimer = null;
    }
  }

  function clearSectionListeners() {
    if (scrollHandler) {
      window.removeEventListener('scroll', scrollHandler);
      scrollHandler = null;
    }
    if (resizeHandler) {
      window.removeEventListener('resize', resizeHandler);
      resizeHandler = null;
    }
    if (resumeTimer) {
      clearTimeout(resumeTimer);
      resumeTimer = null;
    }
  }

  function teardownLabsView(keepBnav) {
    document.body.classList.remove('labs-home', 'labs-sections', 'labs-section', 'labs-practice', 'labs-exam', 'labs-mock', 'drawer-open', 'drawer-rail');
    clearMockTimer();
    fpopClose(true);
    const ovo = mkOptSheet();
    if (ovo) ovo.remove();
    if (!keepBnav) {
      document.body.classList.remove('labs-on');
      restoreClassicChrome();
    } else {
      document.body.classList.add('labs-on');
    }
    clearSectionListeners();
    const sp = document.getElementById('spine');
    if (sp) sp.remove();
    const dr = document.getElementById('drawer');
    if (dr) dr.remove();
    activeSec = null;
    activeModel = null;
    activeView = null;
  }

  /* ---------- Notes slicing & beat construction ---------- */
  function nodesToHtml(nodes) {
    const d = document.createElement('div');
    nodes.forEach(n => d.appendChild(n.cloneNode(true)));
    return d.innerHTML;
  }

  function extractTraps(nodes) {
    const out = [];
    const wrap = document.createElement('div');
    nodes.forEach(n => wrap.appendChild(n.cloneNode(true)));
    wrap.querySelectorAll('.trap, .callout.trap').forEach(el => {
      const html = el.innerHTML.trim();
      if (html) out.push(html);
    });
    return out;
  }

  function firstParagraphHtml(nodes) {
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      if (n.nodeType !== 1) continue;
      if (n.tagName === 'TABLE' || n.tagName === 'FIGURE') continue;
      if (n.tagName === 'P' && n.textContent.trim()) return n.innerHTML;
      if (!n.classList.contains('qcheck') && !n.classList.contains('callout')) {
        const p = n.querySelector && n.querySelector('p');
        if (p && p.textContent.trim()) return p.innerHTML;
      }
    }
    const firstP = nodes.map(n => n.nodeType === 1 && (n.tagName === 'P' ? n : n.querySelector('p'))).find(p => p && p.textContent.trim());
    if (firstP) return firstP.innerHTML;
    const txt = nodes.map(n => n.textContent || '').join(' ').replace(/\s+/g, ' ').trim();
    return txt ? core.esc(txt.slice(0, 220) + (txt.length > 220 ? '…' : '')) : '';
  }

  function cutBeats(secNodes, sec) {
    const declared = Array.isArray(sec.beats) ? sec.beats : [];
    const byBeatId = Object.create(null);
    declared.forEach(b => { if (b && b.id) byBeatId[b.id] = b; });

    const preNodes = [];
    const rawGroups = [];
    let current = null;
    const splitH3 = !!sec._virtual;
    let pendingH3Title = '';

    secNodes.forEach(node => {
      const tag = node.nodeType === 1 ? node.tagName : '';
      if (splitH3 && tag === 'H3') {
        const t = node.textContent.trim();
        if (current && current.nodes.length === 0) {
          current.title = t || current.title;
          if (node.id) current.id = node.id;
        } else {
          current = {
            id: node.id || ('b-' + sec.id + '-' + (rawGroups.length + 1)),
            title: t || ('Part ' + (rawGroups.length + 1)),
            nodes: []
          };
          rawGroups.push(current);
        }
        pendingH3Title = t;
      } else if (tag === 'H4') {
        const rawId = node.id || '';
        const t = node.textContent.trim() || ('Part ' + (rawGroups.length + 1));
        if (splitH3 && current && current.nodes.length === 0 && pendingH3Title) {
          current.id = rawId || current.id;
          current.title = pendingH3Title + ' — ' + t;
          pendingH3Title = '';
        } else {
          pendingH3Title = '';
          current = {
            id: rawId || ('b-' + sec.id + '-' + (rawGroups.length + 1)),
            title: t,
            nodes: []
          };
          rawGroups.push(current);
        }
      } else if (current) {
        pendingH3Title = '';
        current.nodes.push(node);
      } else {
        preNodes.push(node);
      }
    });

    if (!rawGroups.length) {
      return {
        preNodes: [],
        beats: [{
          id: (declared[0] && declared[0].id) || ('b-' + sec.id + '-1'),
          title: (declared[0] && declared[0].title) || sec.title,
          nodes: preNodes
        }]
      };
    }

    const beats = rawGroups.map((g, idx) => {
      const matched = byBeatId[g.id] || (declared.length === rawGroups.length ? declared[idx] : null);
      return {
        id: (matched && matched.id) || g.id,
        title: (matched && matched.title) || g.title,
        nodes: g.nodes
      };
    });

    return { preNodes, beats };
  }

  function sliceSection(sec) {
    const c = C();
    const chHtml = (c.notes && c.notes[sec.ch]) || '';
    const box = document.createElement('div');
    box.innerHTML = chHtml;

    const chFooterEl = box.querySelector('footer.src');
    const chFooterHtml = chFooterEl ? chFooterEl.innerHTML : '';

    let h3 = box.querySelector('h3#s-' + CSS.escape(sec.id)) || box.querySelector('h3#' + CSS.escape(sec.id));
    if (!h3 && c.secAlias) {
      for (const alias in c.secAlias) {
        if (c.secAlias[alias] === sec.id) {
          h3 = box.querySelector('h3#s-' + CSS.escape(alias)) || box.querySelector('h3#' + CSS.escape(alias));
          if (h3) break;
        }
      }
    }

    const secNodes = [];
    let footerHtml = '';
    if (!sec._virtual && h3) {
      let cur = h3.nextElementSibling;
      while (cur && cur.tagName !== 'H3') {
        if (cur.tagName === 'FOOTER' && cur.classList.contains('src')) {
          footerHtml = cur.innerHTML;
        } else {
          secNodes.push(cur);
        }
        cur = cur.nextElementSibling;
      }
    } else if (sec._virtual || sectionsList().filter(s => s.ch === sec.ch).length === 1) {
      Array.from(box.children).forEach(el => {
        if (el.tagName === 'FOOTER' && el.classList.contains('src')) footerHtml = el.innerHTML;
        else secNodes.push(el);
      });
    }

    if (!footerHtml) footerHtml = chFooterHtml;

    let ledeHtml = '';
    if (secNodes.length && secNodes[0].tagName === 'P' && secNodes[0].classList.contains('lede')) {
      ledeHtml = secNodes.shift().innerHTML;
    } else if (sec.lede) {
      ledeHtml = core.esc(sec.lede);
    }

    const traps = extractTraps(secNodes);
    const cut = cutBeats(secNodes, sec);

    const beatMap = Object.create(null);
    cut.beats.forEach((b, idx) => {
      beatMap[b.id] = {
        id: b.id,
        idx: idx,
        title: b.title,
        firstParaHtml: firstParagraphHtml(b.nodes)
      };
    });

    return {
      ledeHtml,
      preNodes: cut.preNodes,
      beats: cut.beats,
      beatMap,
      traps,
      footerHtml
    };
  }

  function buildKeep(sec, sliced) {
    const c = C();
    const matchItem = it => it && (sec._virtual ? (it.ch === sec.ch || (it.sec && secCanon(it.sec) === sec.id)) : (secCanon(it.sec) === sec.id));
    const cards = (c.cards || []).filter(matchItem);
    const fObj = c.formulas && Array.isArray(c.formulas.items) ? c.formulas.items : [];
    const formulas = fObj.filter(f => matchItem(f));
    return {
      cards,
      formulas,
      traps: sliced.traps
    };
  }

  /* ---------- Marks & Progress ---------- */
  function marksObj() {
    return window.REVISION && window.REVISION.marks
      ? window.REVISION.marks
      : { seen: () => false, checked: () => false, solid: () => false };
  }

  function checkStats(sec) {
    const pq = core.P().q || {};
    const ids = Array.isArray(sec.checks) ? sec.checks : [];
    const total = ids.length;
    let done = 0;
    let right = 0;
    ids.forEach(id => {
      const rec = pq[id];
      if (rec && rec.r != null) {
        done++;
        if (rec.r === 1) right++;
      }
    });
    return { done, right, total };
  }

  function keepStats(model) {
    const pc = core.P().cards || {};
    const cards = model.keep.cards || [];
    const total = cards.length;
    let rated = 0;
    cards.forEach(c => { if (pc[c.id]) rated++; });
    return { rated, total };
  }

  function readPercent() {
    if (marksObj().seen(activeSec.id)) return 100;
    const zone = document.getElementById('read') || document.getElementById('zone-read');
    if (!zone) return 0;
    const rect = zone.getBoundingClientRect();
    const vh = window.innerHeight || 667;
    const totalScrollable = Math.max(1, rect.height - vh * 0.55);
    const progressed = Math.max(0, vh * 0.45 - rect.top);
    return Math.max(5, Math.min(99, Math.round((progressed / totalScrollable) * 100)));
  }

  function marksHTML(sec, changed) {
    const m = marksObj();
    const seen = m.seen(sec.id);
    const checked = m.checked(sec.id);
    const solid = m.solid(sec.id);
    const ch = k => changed && changed.includes(k) ? ' pop' : '';
    return (
      '<span class="marks" data-marksfor="' + core.esc(sec.id) + '" role="img" aria-label="' +
      'Seen ' + (seen ? 'yes' : 'no') + ', checked ' + (checked ? 'yes' : 'no') + ', solid ' + (solid ? 'yes' : 'no') + '">' +
      '<span class="mk seen' + (seen ? ' on' : ' off') + ch('seen') + '" title="Seen' + (seen ? '' : ' (not yet)') + '" aria-hidden="true"></span>' +
      '<span class="mk checked' + (checked ? ' on' : ' off') + ch('checked') + '" title="Checked' + (checked ? '' : ' (not yet)') + '" aria-hidden="true">' + TICK + '</span>' +
      '<span class="mk solid' + (solid ? ' on' : ' off') + ch('solid') + '" title="Solid' + (solid ? '' : ' (not yet)') + '" aria-hidden="true">' + TICK + '</span>' +
      '</span>'
    );
  }

  function p3HTML(target, label, count, pct, valId, barId) {
    const v = Math.max(0, Math.min(100, Math.round(pct || 0)));
    return (
      '<button type="button" class="p3' + (v >= 100 ? ' done' : '') + '" data-act="labs-jump" data-to="' + target + '">' +
      '<span class="p3lab"><b>' + label + '</b><span class="pn" id="' + valId + '">' + core.esc(count) + '</span></span>' +
      '<span class="p3bar"><span class="meter"><i id="' + barId + '" style="width:' + v + '%"></i></span></span>' +
      '</button>'
    );
  }

  let readDepthSec = null;
  let readDepth = 0;
  function readLabel(model, seen) {
    const bs = (model && model.sliced && model.sliced.beats) || [];
    const n = bs.length;
    if (!n) return seen ? 'Seen' : '';
    if (seen) return n + '/' + n;
    const sid = model.sec.id;
    if (readDepthSec !== sid) { readDepthSec = sid; readDepth = 0; }
    const idx = bs.findIndex(b => b.id === curBeatId);
    if (idx >= 0) readDepth = Math.max(readDepth, idx + 1);
    return Math.min(n, Math.max(readDepth, 1)) + '/' + n;
  }

  function progress3HTML(model, readPct) {
    const cs = checkStats(model.sec);
    const ks = keepStats(model);
    const m = marksObj();
    const isSeen = m.seen(model.sec.id);
    const rp = isSeen ? 100 : (readPct != null ? readPct : 0);
    const cp = cs.total ? Math.round((cs.done / cs.total) * 100) : (m.checked(model.sec.id) ? 100 : 0);
    const kp = ks.total ? Math.round((ks.rated / ks.total) * 100) : 100;

    return (
      '<div class="progress3" data-progress role="navigation" aria-label="Section progress">' +
      p3HTML('read', 'Read', readLabel(model, isSeen), rp, 'p3-read-v', 'p3-read-b') +
      p3HTML('check', 'Check', cs.total ? cs.done + '/' + cs.total : '0', cp, 'p3-check-v', 'p3-check-b') +
      p3HTML('keep', 'Keep', ks.total ? ks.rated + '/' + ks.total : 'Ready', kp, 'p3-keep-v', 'p3-keep-b') +
      '</div>'
    );
  }

  function headMarksHTML(sec) {
    /* The legend lives once on the Sections map; here each mark carries a tooltip and the group an aria-label. */
    return marksHTML(sec);
  }

  /* ---------- Inline question rendering & grading ---------- */
  function storedOrDraft(q) {
    if (Object.prototype.hasOwnProperty.call(DRAFT, q.id)) return { draft: DRAFT[q.id], saved: null };
    if (RETRY_Q[q.id]) return { draft: undefined, saved: null };
    const pq = core.P().q && core.P().q[q.id];
    if (pq && pq.r != null) return { draft: pq.v, saved: pq };
    return { draft: undefined, saved: null };
  }

  function defaultOrder(q) {
    const n = (q.items || []).length;
    if (n <= 1) return n === 1 ? [0] : [];
    const arr = Array.from({ length: n }, (_, i) => i);
    arr.push(arr.shift());
    return arr;
  }

  function imgSrcPath(p) {
    if (!p) return '';
    return /^(https?:|data:|\/)/.test(p) ? p : (C().figures || 'course/figures/') + p;
  }

  function labsExhibitHTML(id) {
    const ex = C().exhibits && C().exhibits[id];
    if (!ex) return '';
    const cap = core.esc(ex.label || ex.alt || 'Exhibit');
    let h = '<figure class="ex">';
    if (ex.label || ex.img) {
      h += '<figcaption><span>' + core.esc(ex.label || 'Exhibit') + '</span><span class="grow"></span>' +
        (ex.img ? '<button type="button" class="linkbtn" data-act="zoom" data-src="' + core.esc(imgSrcPath(ex.img)) + '" data-cap="' + cap + '">Enlarge</button>' : '') +
        '</figcaption>';
    }
    if (ex.html) h += '<div class="exb">' + ex.html + '</div>';
    if (ex.img) {
      h += '<div class="ximg" data-act="zoom" data-src="' + core.esc(imgSrcPath(ex.img)) + '" data-cap="' + cap + '">' +
        '<img loading="lazy" src="' + core.esc(imgSrcPath(ex.img)) + '" alt="' + core.esc(ex.alt || ex.label || 'Figure') + '">' +
        '<span class="fig-exp" aria-hidden="true">' + ICON.expand + '</span>' +
        '</div>';
    }
    if (ex.after) h += '<div class="exb">' + ex.after + '</div>';
    return h + '</figure>';
  }

  function rightAnswerText(q) {
    if (q.type === 'mcq') return core.strip((q.o && q.o[q.a]) || '');
    if (q.type === 'tf') return q.a ? 'True' : 'False';
    if (q.type === 'multi') return (q.a || []).map(i => core.strip((q.o && q.o[i]) || '')).filter(Boolean).join('; ');
    if (q.type === 'num') return (q.parts || []).map(p => (p.label ? core.strip(p.label) + ': ' : '') + core.strip(String(p.show != null ? p.show : p.a)) + (p.unit ? ' ' + p.unit : '')).join(' · ');
    if (q.type === 'cloze') return (q.a || []).map(a => Array.isArray(a) ? a[0] : a).join(', ');
    if (q.type === 'match') return (q.pairs || []).map(p => core.strip(p[0]) + ' → ' + core.strip(p[1])).join('; ');
    if (q.type === 'order') return (q.items || []).map(core.strip).join(' → ');
    if (q.model) return core.strip(q.model);
    return '';
  }

  function optionsHTML(q, curResp, saved) {
    const locked = !!saved;
    if (q.type === 'mcq') {
      const ord = core.optOrder(q) || (q.o || []).map((_, i) => i);
      const isRight = saved && saved.r === 1;
      return (
        '<div class="opts" role="radiogroup" aria-label="Choices">' +
        ord.map((oi, pos) => {
          const picked = curResp === oi;
          const ans = q.a === oi;
          let cls = 'opt';
          let ind = '';
          if (locked) {
            if (ans && (picked || !isRight)) {
              cls += picked ? ' right' : ' missed';
              ind = TICK;
            } else if (picked && !ans) {
              cls += ' wrong';
              ind = CROSS;
            } else {
              cls += ' dim';
            }
          } else if (picked) {
            cls += ' sel';
            ind = '<i></i>';
          }
          return (
            '<button type="button" class="' + cls + '" role="radio" aria-checked="' + (picked ? 'true' : 'false') + '"' +
            (locked ? ' disabled' : '') +
            ' data-act="labs-pick" data-qid="' + core.esc(q.id) + '" data-oi="' + oi + '">' +
            '<span class="k">' + (LTR[pos] || String(pos + 1)) + '</span>' +
            '<span class="ind" aria-hidden="true">' + ind + '</span>' +
            '<span class="ot">' + ((q.o && q.o[oi]) || '') + '</span>' +
            '</button>'
          );
        }).join('') +
        '</div>'
      );
    }

    if (q.type === 'tf') {
      const labels = ['True', 'False'];
      const rightIdx = q.a ? 0 : 1;
      return (
        '<div class="opts" role="radiogroup" aria-label="True or False">' +
        [0, 1].map(oi => {
          const picked = curResp === oi;
          const ans = rightIdx === oi;
          let cls = 'opt';
          let ind = '';
          if (locked) {
            if (ans) { cls += picked ? ' right' : ' missed'; ind = TICK; }
            else if (picked) { cls += ' wrong'; ind = CROSS; }
            else { cls += ' dim'; }
          } else if (picked) {
            cls += ' sel';
            ind = '<i></i>';
          }
          return (
            '<button type="button" class="' + cls + '" role="radio" aria-checked="' + (picked ? 'true' : 'false') + '"' +
            (locked ? ' disabled' : '') +
            ' data-act="labs-pick" data-qid="' + core.esc(q.id) + '" data-oi="' + oi + '">' +
            '<span class="k">' + (oi === 0 ? 'T' : 'F') + '</span>' +
            '<span class="ind" aria-hidden="true">' + ind + '</span>' +
            '<span class="ot">' + labels[oi] + '</span>' +
            '</button>'
          );
        }).join('') +
        '</div>'
      );
    }

    if (q.type === 'multi') {
      const ord = core.optOrder(q) || (q.o || []).map((_, i) => i);
      const selSet = new Set(Array.isArray(curResp) ? curResp : []);
      const ansSet = new Set(q.a || []);
      return (
        '<div class="opts multi" role="group" aria-label="Select all that apply">' +
        ord.map((oi, pos) => {
          const picked = selSet.has(oi);
          const ans = ansSet.has(oi);
          let cls = 'opt';
          let ind = picked && !locked ? TICK : '';
          if (locked) {
            if (picked && ans) { cls += ' right'; ind = TICK; }
            else if (picked && !ans) { cls += ' wrong'; ind = CROSS; }
            else if (!picked && ans) { cls += ' missed'; ind = TICK; }
            else { cls += ' dim'; }
          } else if (picked) {
            cls += ' sel';
          }
          return (
            '<button type="button" class="' + cls + '" role="checkbox" aria-checked="' + (picked ? 'true' : 'false') + '"' +
            (locked ? ' disabled' : '') +
            ' data-act="labs-tog" data-qid="' + core.esc(q.id) + '" data-oi="' + oi + '">' +
            '<span class="k">' + (LTR[pos] || String(pos + 1)) + '</span>' +
            '<span class="ind" aria-hidden="true">' + ind + '</span>' +
            '<span class="ot">' + ((q.o && q.o[oi]) || '') + '</span>' +
            '</button>'
          );
        }).join('') +
        '</div>'
      );
    }

    if (q.type === 'num') {
      const parts = q.parts || [];
      const vals = Array.isArray(curResp) ? curResp : parts.map(() => '');
      const numErr = !locked ? NUM_ERR[q.id] : null;
      return '<div class="numgrid">' + parts.map((p, idx) => {
        const ok = locked ? core.numOK(p, vals[idx]) : null;
        const badIn = !!(numErr && numErr.bad && numErr.bad[idx]);
        const right = core.strip(String(p.show != null ? p.show : p.a));
        return (
          '<div class="numrow">' +
          (p.label ? '<label for="qn-' + core.esc(q.id) + '-' + idx + '">' + p.label + '</label>' : '') +
          '<input id="qn-' + core.esc(q.id) + '-' + idx + '" class="input' + (locked ? (ok ? ' ok' : ' no') : '') + '" type="text" inputmode="text" spellcheck="false" autocomplete="off"' +
          (badIn ? ' aria-invalid="true"' : '') +
          (locked ? ' disabled' : '') +
          ' value="' + core.esc(vals[idx] != null ? vals[idx] : '') + '"' +
          ' placeholder="' + core.esc(p.ph || 'Your answer') + '"' +
          ' data-act="labs-num" data-qid="' + core.esc(q.id) + '" data-pi="' + idx + '">' +
          (p.unit ? '<span class="unit">' + core.esc(p.unit) + '</span>' : '') +
          (locked ? '<span class="mark ' + (ok ? 'ok' : 'no') + '">' + (ok ? TICK : CROSS + ' ' + core.esc(right)) + '</span>' : '') +
          '</div>'
        );
      }).join('') + '</div>';
    }

    if (q.type === 'cloze') {
      const vals = Array.isArray(curResp) ? curResp : (q.a || []).map(() => '');
      const raw = String(q.stem || q.q || q.text || '');
      if (/\{\{\s*\d+\s*\}\}/.test(raw)) {
        const replaced = raw.replace(/\{\{\s*(\d+)\s*\}\}/g, (_m, n) => {
          const k = parseInt(n, 10) - 1;
          const v = vals[k] != null ? vals[k] : '';
          if (locked) {
            const ans = q.a && q.a[k];
            const accepted = (Array.isArray(ans) ? ans : [ans]).map(x => String(x || '').trim().toLowerCase());
            const ok = accepted.includes(String(v || '').trim().toLowerCase());
            const firstAns = Array.isArray(ans) ? ans[0] : (ans || '');
            return '<span class="bk ' + (ok ? 'ok' : 'no') + '">' + core.esc(v || '___') +
              (ok ? '' : ' <span class="fix">(' + core.esc(firstAns) + ')</span>') + '</span>';
          }
          return '<input class="blank" type="text" autocomplete="off" spellcheck="false" aria-label="Blank ' + core.esc(n) + '"' +
            ' value="' + core.esc(v) + '"' +
            ' data-act="labs-cloze" data-qid="' + core.esc(q.id) + '" data-pi="' + k + '">';
        });
        return '<div class="stem">' + replaced + '</div>';
      }
      const segs = raw.split('___');
      let out = '<div class="stem">';
      segs.forEach((seg, i) => {
        out += seg;
        if (i < segs.length - 1) {
          out += '<input class="blank" type="text" autocomplete="off" aria-label="Blank ' + (i + 1) + '"' +
            (locked ? ' disabled' : '') +
            ' value="' + core.esc(vals[i] != null ? vals[i] : '') + '"' +
            ' data-act="labs-cloze" data-qid="' + core.esc(q.id) + '" data-pi="' + i + '">';
        }
      });
      return out + '</div>';
    }

    if (q.type === 'match') {
      const pairs = q.pairs || [];
      const vals = Array.isArray(curResp) ? curResp : pairs.map(() => -1);
      const rightOpts = pairs.map((p, ri) => ({ ri, label: core.strip(p[1]) })).sort((a, b) => a.label.localeCompare(b.label));
      return '<div class="matchgrid">' + pairs.map((p, i) => (
        '<div class="matchrow">' +
        '<span class="ml">' + (p[0] || '') + '</span>' +
        '<select class="select" aria-label="' + core.esc(core.strip(p[0])) + '"' + (locked ? ' disabled' : '') +
        ' data-act="labs-match" data-qid="' + core.esc(q.id) + '" data-pi="' + i + '">' +
        '<option value="-1">Choose…</option>' +
        rightOpts.map(ro => '<option value="' + ro.ri + '"' + (vals[i] === ro.ri ? ' selected' : '') + '>' + core.esc(ro.label) + '</option>').join('') +
        '</select></div>'
      )).join('') + '</div>';
    }

    if (q.type === 'order') {
      const items = q.items || [];
      const ord = Array.isArray(curResp) && curResp.length === items.length ? curResp : defaultOrder(q);
      return '<ol class="orderlist">' + ord.map((itemIdx, pos) => (
        '<li>' +
        '<span class="ix">' + (pos + 1) + '</span>' +
        '<span class="t">' + (items[itemIdx] || '') + '</span>' +
        (locked ? '' :
          '<span class="mv">' +
          '<button type="button" aria-label="Move up" ' + (pos === 0 ? 'disabled' : '') +
          ' data-act="labs-mv" data-qid="' + core.esc(q.id) + '" data-pos="' + pos + '" data-dir="-1">' + ICON.up + '</button>' +
          '<button type="button" aria-label="Move down" ' + (pos === ord.length - 1 ? 'disabled' : '') +
          ' data-act="labs-mv" data-qid="' + core.esc(q.id) + '" data-pos="' + pos + '" data-dir="1">' + ICON.down + '</button>' +
          '</span>') +
        '</li>'
      )).join('') + '</ol>';
    }

    /* short / essay */
    const txt = (curResp && typeof curResp === 'object' && curResp.txt) || (typeof curResp === 'string' ? curResp : '');
    return (
      '<textarea class="input" placeholder="Write your answer…"' + (locked ? ' disabled' : '') +
      ' data-act="labs-txt" data-qid="' + core.esc(q.id) + '">' + core.esc(txt) + '</textarea>'
    );
  }

  /* q.beat set -> that beat; otherwise the section only (never guess the first beat). */
  function peekTarget(q, model) {
    if (model && model.sliced && model.sliced.beatMap) {
      const b = q.beat ? model.sliced.beatMap[q.beat] : null;
      if (b) return { unit: model.sec, beat: b, same: true };
      return { unit: model.sec, beat: null, same: true };
    }
    const sec = q.sec ? findSection(q.sec) : null;
    if (!sec) return null;
    const sl = sliceSection(sec);
    const beat = (q.beat && sl.beatMap && sl.beatMap[q.beat]) || null;
    return { unit: sec, beat, same: !!(activeSec && activeSec.id === sec.id) };
  }

  function peekHTML(q, saved, model) {
    if (!saved || saved.r === 1) return '';
    const target = peekTarget(q, model);
    if (!target) return '';
    const open = !!PEEK_OPEN[q.id];
    const secTxt = secLabel(target.unit) + ' · ' + (target.beat ? target.beat.title : target.unit.title);
    const para = target.beat ? (target.beat.firstParaHtml || (target.beat.nodes ? firstParagraphHtml(target.beat.nodes) : '')) : '';
    const bodyHtml = para ? '<p>' + para + '</p>' : '';
    const jumpAct = target.same && target.beat
      ? '<button type="button" class="linkbtn" data-act="labs-jump-beat" data-beat="' + core.esc(target.beat.id) + '">Go to beat ↑</button>'
      : '<button type="button" class="linkbtn" data-act="labs-open-sec" data-sec="' + core.esc(target.unit.id) + '"' + (target.beat ? ' data-beat="' + core.esc(target.beat.id) + '"' : '') + '>Open section ' + ICON.arrowR + '</button>';
    return (
      '<div class="peek' + (open ? ' open' : '') + '" data-peekfor="' + core.esc(q.id) + '">' +
      '<button type="button" class="peekbtn" data-act="labs-peek" data-qid="' + core.esc(q.id) + '" aria-expanded="' + (open ? 'true' : 'false') + '">' +
      ICON.book +
      '<span class="pkt"><span class="pkl">Show me in the notes</span><span class="pkm">' + core.esc(secTxt) + '</span></span>' +
      ICON.chev +
      '</button>' +
      '<div class="peekbody"><div class="peekin"><div class="peek-content">' +
      (bodyHtml ? '<div class="prose pk-ex">' + bodyHtml + '</div>' : '') +
      '<div class="pk-h">' + jumpAct + '</div>' +
      '</div></div></div>' +
      '</div>'
    );
  }

  /* q.steps: optional HTML hints, revealed one at a time before checking (UI only). */
  function stepListHTML(steps) {
    if (!Array.isArray(steps) || !steps.length) return '';
    return '<div class="fbstep"><span class="lbl">Step by step</span>' +
      '<ol class="steps">' + steps.map(s => '<li><span>' + s + '</span></li>').join('') + '</ol></div>';
  }

  function feedbackHTML(q, saved, model) {
    if (!saved) return '';
    const isSol = saved.v && typeof saved.v === 'object' && saved.v.sol === 1;
    const isWritten = q.type === 'short' || q.type === 'essay';
    const r = saved.r;
    const verdictCls = isSol ? 'part' : (r === 1 ? 'ok' : (r === 0.5 ? 'part' : 'no'));
    const verdictTxt = isSol ? 'Solution shown' : (r === 1 ? (isWritten ? 'Self-check · correct' : 'Correct') : (r === 0.5 ? 'Partly right' : (isWritten ? 'Self-check · not yet' : 'Not quite')));
    const icon = r === 1 ? ICON.tick : (r === 0.5 || isSol ? ICON.info : ICON.cross);
    const ansText = rightAnswerText(q);
    const ref = q.ref || {};
    const src = (C().sources || []).find(x => x.id === q.origin);
    const srcParts = [];
    if (src && src.label) srcParts.push(src.label);
    if (ref.file) srcParts.push(ref.file + (ref.page ? ' p. ' + ref.page : '') + (ref.item ? ' ' + ref.item : ''));

    return (
      '<div class="fbw"><div class="fbc"><div class="qfb" aria-live="polite">' +
      '<div class="verdict ' + verdictCls + '">' + icon + '<span>' + verdictTxt + '</span></div>' +
      (q.whyBy === 'ai' ? '<div class="whyai"><span class="pill warn ai-note">' + ICON.spark + 'AI explanation from slides and notes</span></div>' : '') +
      (q.why ? '<div class="why">' + q.why + '</div>' : '') +
      (q.ox && (q.type === 'mcq' || q.type === 'multi') && typeof saved.v === 'number' && q.ox[saved.v] ? '<div class="why">' + q.ox[saved.v] + '</div>' : '') +
      stepListHTML(q.steps) +
      (q.work ? '<div class="workbox">' + q.work + '</div>' : '') +
      (r !== 1 && ansText && !isWritten ? '<div class="answerline"><b>Answer:</b> ' + core.esc(ansText) + '</div>' : '') +
      (isWritten && q.model ? '<div class="modelbox"><b>Model answer</b>' + q.model + '</div>' + writtenPointsHTML(q) : '') +
      peekHTML(q, saved, model) +
      (srcParts.length ? '<div class="qsrc">' + core.esc(srcParts.join(' · ')) + '</div>' : '') +
      '</div></div></div>'
    );
  }

  function diffMeterHTML(q) {
    const d = +q.diff || 0;
    if (!d || !DIFF_LABEL[d]) return '';
    const t = 'Difficulty: ' + DIFF_LABEL[d];
    return '<span class="dmeter" role="img" aria-label="' + core.esc(t) + '" title="' + core.esc(t) + '">' +
      [1, 2, 3].map(i => '<i' + (i <= d ? ' class="on"' : '') + '></i>').join('') +
      '</span>';
  }

  function qSourceLabel(q) {
    const srcs = C().sources || [];
    const hit = srcs.find(s => s.id === q.origin);
    return (hit && (hit.short || hit.label)) || q.origin || 'Course';
  }

  function statusPillHTML(q) {
    const st = core.status(q);
    if (st === 'shaky') return '<span class="pill st bad">Shaky</span>';
    if (st === 'solid') return '<span class="pill st good">Solid</span>';
    if (st === 'likely') return '<span class="pill st warn">Likely</span>';
    const rec = core.P().q && core.P().q[q.id];
    if (rec && rec.f) return '<span class="pill st warn">Flagged</span>';
    return '<span class="pill st ghost">New</span>';
  }

  function qMetadataDetailsHTML(q) {
    const sec = q.sec ? findSection(q.sec) : null;
    const ch = chMap()[q.ch] || null;
    const srcLabel = qSourceLabel(q);
    const placeLabel = sec ? secLabel(sec) + ' · ' + sec.title : (ch ? ch.title : 'General');
    const typeLabel = TYPES_LABEL[q.type] || q.type || 'Check';
    const diffLabel = (q.diff && DIFF_LABEL[q.diff]) || 'Standard';
    const refParts = q.ref ? [q.ref.file, q.ref.page ? 'p. ' + q.ref.page : '', q.ref.item].filter(Boolean) : [];

    return (
      '<details class="qdetails"><summary>Question details</summary>' +
      '<dl class="qdetail-grid">' +
      '<dt>Status</dt><dd>' + statusPillHTML(q) + '</dd>' +
      '<dt>Source</dt><dd>' + core.esc(srcLabel) + '</dd>' +
      '<dt>Difficulty</dt><dd>' + core.esc(diffLabel) + '</dd>' +
      '<dt>Type</dt><dd>' + core.esc(typeLabel) + '</dd>' +
      (q.skill ? '<dt>Skill</dt><dd>' + core.esc(q.skill) + '</dd>' : '') +
      (q.whyBy === 'ai' ? '<dt>Explanation</dt><dd>AI-suggested, written from the slides and notes.</dd>' : '') +
      '<dt>Section</dt><dd>' + core.esc(placeLabel) + '</dd>' +
      '</dl>' +
      (refParts.length ? '<p class="qref">' + core.esc(refParts.join(' · ')) + '</p>' : '') +
      '</details>'
    );
  }

  function qStatusTag(q, saved, reasonLabel) {
    if (reasonLabel) return '<span class="pill st ghost">' + core.esc(reasonLabel) + '</span>';
    if (saved) return '';
    return statusPillHTML(q);
  }

  function stepBtnHTML(q) {
    const n = Array.isArray(q.steps) ? q.steps.length : 0;
    const open = STEPS_OPEN[q.id] || 0;
    if (!n || open >= n) return '';
    return '<button type="button" class="linkbtn quiet" data-act="labs-step" data-qid="' + core.esc(q.id) + '">Show a step (' + (open + 1) + ' of ' + n + ')</button>';
  }

  /* Steps already revealed before checking: a plain list, updated in place so focus stays on the button. */
  function liveStepsHTML(q, saved) {
    const n = STEPS_OPEN[q.id] || 0;
    if (saved || !n || !Array.isArray(q.steps)) return '';
    return '<ol class="steps live" data-steps-for="' + core.esc(q.id) + '">' +
      q.steps.slice(0, n).map(s => '<li><span>' + s + '</span></li>').join('') + '</ol>';
  }

  /* Written answers: the marker's checklist (q.points), ticked by the student while self-marking. UI only; nothing is stored. */
  function writtenPointsHTML(q) {
    if (!Array.isArray(q.points) || !q.points.length) return '';
    return '<div class="wpoints"><div class="wpoints-h">Check your answer covers</div><ul>' +
      q.points.map(p => '<li><label><input type="checkbox"> <span>' + p + '</span></label></li>').join('') + '</ul></div>';
  }

  function questionCardHTML(q, model, opts) {
    if (!q) return '';
    opts = opts || {};
    const m = opts.mock || null;
    const isMockActive = !!(m && !m.done);
    const isMockDone = !!(m && m.done);
    const isWritten = q.type === 'short' || q.type === 'essay';

    let saved = null;
    let curResp = undefined;
    if (m) {
      curResp = m.resp ? m.resp[q.id] : undefined;
      if (isMockDone) {
        const mr = core.grade(q, curResp);
        if (mr != null) {
          saved = { v: curResp, r: mr, g: !!(m.guess && m.guess[q.id]) };
        }
      }
    } else {
      const st = storedOrDraft(q);
      saved = st.saved;
      curResp = st.draft;
    }

    const showAns = !isMockActive && !!(saved || WRITTEN_REV[q.id] || isMockDone);

    let stateCls = '';
    if (saved) {
      if (saved.r === 1) stateCls = ' ok';
      else if (saved.r === 0.5) stateCls = ' part';
      else stateCls = ' no';
    }

    const flagged = m
      ? !!(m.flags && m.flags[q.id])
      : !!(core.P().q && core.P().q[q.id] && core.P().q[q.id].f);
    /* One control: "Not sure" = guessed (g) + marked for review (f). Pressed when either is set, so older flagged questions read as marked. */
    const unsure = !!(saved && (saved.g || (!m && flagged)));
    const preUnsure = !!(!saved && !m && (UNSURE_Q[q.id] || flagged));
    const hinted = q.type === 'multi' ? 'Select all that apply.' : q.type === 'num' ? 'Numbers, negatives, fractions, or expressions (e.g. 12000/(25-15)).' : q.type === 'match' ? 'One choice per row.' : q.type === 'order' ? 'Use the arrows to order.' : '';
    const errMsg = !saved && !isMockActive && NUM_ERR[q.id] ? '<div class="qerr" role="alert">' + core.esc(NUM_ERR[q.id].msg) + '</div>' : '';

    let btn = '';
    let extraBtns = '';
    if (isMockActive) {
      btn = '';
    } else if (isMockDone) {
      if (isWritten) {
        const curRate = saved ? saved.r : null;
        extraBtns +=
          '<button type="button" class="btn sm ' + (curRate === 1 ? 'pri' : '') + '" aria-pressed="' + (curRate === 1 ? 'true' : 'false') + '" data-act="labs-mk-wrate" data-qid="' + core.esc(q.id) + '" data-r="1">Got it</button>' +
          '<button type="button" class="btn sm ' + (curRate === 0.5 ? 'pri' : '') + '" aria-pressed="' + (curRate === 0.5 ? 'true' : 'false') + '" data-act="labs-mk-wrate" data-qid="' + core.esc(q.id) + '" data-r="0.5">Partly</button>' +
          '<button type="button" class="btn sm ' + (curRate === 0 ? 'pri' : '') + '" aria-pressed="' + (curRate === 0 ? 'true' : 'false') + '" data-act="labs-mk-wrate" data-qid="' + core.esc(q.id) + '" data-r="0">Missed</button>';
      } else if (saved && saved.r === 1 && (q.type === 'mcq' || q.type === 'tf')) {
        extraBtns += '<button type="button" class="unsure" aria-pressed="' + (unsure ? 'true' : 'false') + '" data-act="labs-mk-guess" data-qid="' + core.esc(q.id) + '">' + ICON.spark + 'I guessed</button>';
      }
    } else if (!saved) {
      if (isWritten) {
        if (!showAns) {
          btn = '<button type="button" class="btn pri sm" data-act="labs-wrev" data-qid="' + core.esc(q.id) + '">Show model answer</button>';
        } else {
          extraBtns +=
            '<button type="button" class="btn pri sm" data-act="labs-wrate" data-qid="' + core.esc(q.id) + '" data-r="1">Got it</button>' +
            '<button type="button" class="btn sm" data-act="labs-wrate" data-qid="' + core.esc(q.id) + '" data-r="0.5">Partly</button>' +
            '<button type="button" class="btn sm" data-act="labs-wrate" data-qid="' + core.esc(q.id) + '" data-r="0">Missed</button>';
        }
      } else {
        if (q.type !== 'mcq' && q.type !== 'tf') {
          const canCheck = q.type === 'order' || core.answered(q, curResp);
          btn = '<button type="button" class="btn pri sm" ' + (canCheck ? '' : 'disabled ') +
            'data-act="labs-check" data-qid="' + core.esc(q.id) + '">Check answer</button>';
        }
        extraBtns += '<button type="button" class="btn sm" data-act="labs-sol" data-qid="' + core.esc(q.id) + '">' + ICON.eye + ' Show solution</button>';
      }
      extraBtns += stepBtnHTML(q);
      extraBtns += '<button type="button" class="unsure" aria-pressed="' + (preUnsure ? 'true' : 'false') + '" title="Marks it for review; a right answer still counts as shaky" data-act="labs-pre-unsure" data-qid="' + core.esc(q.id) + '">' + ICON.spark + 'Not sure</button>';
    } else {
      extraBtns += '<button type="button" class="unsure" aria-pressed="' + (unsure ? 'true' : 'false') + '" title="Marks it for review; a right answer still counts as shaky" data-act="labs-unsure" data-qid="' + core.esc(q.id) + '">' + ICON.spark + 'Not sure</button>';
      extraBtns += '<button type="button" class="btn sm" data-act="labs-retry" data-qid="' + core.esc(q.id) + '">Try again</button>';
    }

    const actions = (btn || extraBtns || hinted)
      ? '<div class="qact">' + btn + extraBtns +
        (hinted && !saved && !isMockActive ? '<span class="qmsg">' + core.esc(hinted) + '</span>' : '') +
        (saved ? '<span class="qmsg">Answer saved</span>' : (isMockActive && curResp != null ? '<span class="qmsg">Answer saved</span>' : '')) +
        '</div>'
      : '';

    const writtenModelBox = (isWritten && !saved && showAns && q.model)
      ? '<div class="modelbox"><b>Model answer</b>' + q.model + writtenPointsHTML(q) +
        (q.why
          ? '<div class="modelwhy">' +
            (q.whyBy === 'ai' ? '<div class="whyai"><span class="pill warn ai-note">' + ICON.spark + 'AI explanation from slides and notes</span></div>' : '') +
            '<div>' + q.why + '</div></div>'
          : '') +
        '</div>'
      : (isWritten && !saved && !showAns && q.plan && !isMockActive ? '<div class="wplan"><b>Plan:</b> ' + q.plan + '</div>' : '');

    /* Students never see internal ids: "Check 2 of 5" (position among the section's checks), never "CH1-SL01". Ids live in Question details. */
    const secChecks = (model && model.sec && Array.isArray(model.sec.checks)) ? model.sec.checks : [];
    const chkIdx = secChecks.indexOf(q.id);
    const numLabel = (opts.pos && opts.total)
      ? ('Question ' + opts.pos + (m ? ' of ' + opts.total : ''))
      : (opts.single ? 'Question' : (chkIdx >= 0 ? 'Check ' + (chkIdx + 1) + ' of ' + secChecks.length : 'Check'));

    const exhibits = [].concat(q.ex || []).map(labsExhibitHTML).join('');
    const stemHtml = q.type === 'cloze' ? '' : '<div class="stem">' + (q.stem || core.esc(q.q || '')) + '</div>';
    const detailsHtml = opts.showDetails ? qMetadataDetailsHTML(q) : '';

    return (
      '<article class="qcard' + stateCls + '" data-qid="' + core.esc(q.id) + '" tabindex="-1">' +
      '<div class="qtop">' +
      '<span class="qno">' + core.esc(numLabel) + '</span>' +
      (isMockActive ? '' : diffMeterHTML(q)) +
      '<span class="qspacer"></span>' +
      (m ? '' : '<span class="qstatus">' + qStatusTag(q, opts.pos ? null : saved, opts.reasonLabel) + '</span>') +
      (m ? '<button type="button" class="flagbtn" aria-pressed="' + (flagged ? 'true' : 'false') + '" aria-label="' + (flagged ? 'Unflag question' : 'Flag question') + '" data-act="labs-flag" data-qid="' + core.esc(q.id) + '">' + ICON.flag + '</button>' : '') +
      '</div>' +
      stemHtml +
      exhibits +
      optionsHTML(q, curResp, saved) +
      errMsg +
      actions +
      (isMockActive ? '' : liveStepsHTML(q, saved)) +
      writtenModelBox +
      feedbackHTML(q, saved, model) +
      detailsHtml +
      '</article>'
    );
  }

  /* ---------- Beat + Keep + Footer HTML ---------- */
  function renderNodesWithChecks(nodes, model, placedQids) {
    const wrap = document.createElement('div');
    nodes.forEach(n => wrap.appendChild(n.cloneNode(true)));
    const qm = model.qById;

    wrap.querySelectorAll('.qcheck[data-q]').forEach(ph => {
      const qid = ph.dataset.q;
      const q = qm[qid];
      const holder = document.createElement('div');
      holder.className = 'checkblock';
      holder.dataset.q = qid;
      if (q) {
        placedQids.add(qid);
        holder.innerHTML = questionCardHTML(q, model);
      } else {
        holder.innerHTML = '<div class="qcard"><p class="qcard-meta">This check could not be loaded.</p></div>';
      }
      ph.replaceWith(holder);
    });

    wrap.querySelectorAll('table').forEach(tb => {
      if (tb.parentElement && tb.parentElement.classList.contains('tscroll')) return;
      const sc = document.createElement('div');
      sc.className = 'tscroll';
      tb.parentNode.insertBefore(sc, tb);
      sc.appendChild(tb);
    });

    return wrap.innerHTML;
  }

  function beatsHTML(model) {
    const sec = model.sec;
    const sliced = model.sliced;
    const placedQids = new Set();
    const qm = model.qById;

    const preHtml = sliced.preNodes.length
      ? '<div class="prose section-pre">' + renderNodesWithChecks(sliced.preNodes, model, placedQids) + '</div>'
      : '';

    const beatContents = sliced.beats.map((b, idx) => ({
      beat: b,
      idx,
      html: renderNodesWithChecks(b.nodes, model, placedQids),
      extra: []
    }));

    const byBeat = Object.create(null);
    beatContents.forEach(bc => { byBeat[bc.beat.id] = bc; });
    (sec.checks || []).forEach(qid => {
      if (placedQids.has(qid)) return;
      const q = qm[qid];
      if (!q) return;
      const target = (q.beat && byBeat[q.beat]) || beatContents[beatContents.length - 1];
      if (target) {
        placedQids.add(qid);
        target.extra.push('<div class="checkblock" data-q="' + core.esc(qid) + '">' + questionCardHTML(q, model) + '</div>');
      }
    });

    const normT = s => String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
    const beatsStr = beatContents.map((bc, idx) => {
      const sameTitle = normT(bc.beat.title) === normT(sec.title);
      return (
        '<article class="beat" id="beat-' + core.esc(bc.beat.id) + '" data-beat="' + core.esc(bc.beat.id) + '" style="--i:' + idx + '">' +
        '<div class="beat-head">' +
        (sameTitle ? '<h2 class="sr">' + core.esc(bc.beat.title) + '</h2>' : '<h2>' + core.esc(bc.beat.title) + '</h2>') +
        '</div>' +
        '<div class="prose">' + bc.html + '</div>' +
        bc.extra.join('') +
        '</article>'
      );
    }).join('');

    return preHtml + beatsStr;
  }

  function doneblockHTML(sec) {
    const m = marksObj();
    const isSeen = m.seen(sec.id);
    const cs = checkStats(sec);
    if (isSeen) {
      const ps = core.P().seen && core.P().seen[sec.id];
      const when = typeof ps === 'number' && ps > 1 ? ' on ' + fmtDate(ps) : '';
      return (
        '<section class="doneblock isseen" id="done-block">' +
        '<div class="dtext"><h2>Seen' + core.esc(when) + '.</h2><p>' +
        (cs.total ? cs.done + ' of ' + cs.total + ' checks answered' + (cs.right === cs.total && cs.done === cs.total ? ' · all correct' : '') + '.' : 'No checks in this section.') +
        ' You can read it again any time.</p></div>' +
        '<div class="dact"><span class="seenbadge">' + ICON.checkcircle + ' Done</span></div>' +
        '</section>'
      );
    }
    return (
      '<section class="doneblock" id="done-block">' +
      '<div class="dtext"><h2>Finished the read?</h2><p>“Done reading” marks ' + core.esc(secLabel(sec)) + ' as seen. Answering every check also counts, so you can skip the tap if you have already checked yourself.</p></div>' +
      '<div class="dact"><button type="button" class="btn pri" data-act="labs-done">' + ICON.tick + ' Done reading</button></div>' +
      '</section>'
    );
  }

  function kindLabel(kind) {
    const map = { term: 'Term', rule: 'Rule', trap: 'Trap', example: 'Example', compare: 'Compare', formula: 'Formula' };
    return map[kind] || kind || 'Idea';
  }

  /* One flip card. Faces are stacked in one grid cell and flipped with a real 3D rotation: the back face is pre-rotated 180deg,
     both faces hide their backs (backface-visibility), so text is never mirrored. In the Stack the rate buttons live outside the card. */
  function kcardHTML(card, o) {
    if (!card) return '';
    o = o || {};
    const pc = (core.P().cards && core.P().cards[card.id]) || null;
    const rev = !!REVEALED[card.id];
    const ratedTxt = pc ? (pc.k === 1 ? 'Knew it' : 'Not yet') : '';
    const kind = card.kind || 'term';
    const frontHtml = card.front != null ? card.front : core.esc(card.k || card.term || '');
    const backHtml = card.back != null ? card.back : core.esc(card.v || '');
    const cidA = core.esc(card.id);
    const top =
      '<div class="kcard-top">' +
      '<span class="kkind kkind-' + core.esc(kind) + '">' + core.esc(kindLabel(kind)) + '</span>' +
      (pc ? '<span class="kratep' + (pc.k === 0 ? ' no' : '') + '">' + ratedTxt + '</span>' : '') +
      '</div>';
    const rate = o.stack ? '' :
      '<div class="krate">' +
      '<button type="button" class="btn sm" data-act="labs-krate" data-cid="' + cidA + '" data-k="1" aria-pressed="' + (pc && pc.k === 1 ? 'true' : 'false') + '">' + ICON.tick + ' Knew it</button>' +
      '<button type="button" class="btn sm" data-act="labs-krate" data-cid="' + cidA + '" data-k="0" aria-pressed="' + (pc && pc.k === 0 ? 'true' : 'false') + '">' + ICON.retry + ' Not yet</button>' +
      '</div>';
    /* .ktilt leans (Tilt, below); .kflipper inside it turns over. Two elements, so the transforms never meet. */
    return (
      '<article class="kcard' + (rev ? ' revealed' : '') + (o.stack ? ' kcard-stack' : '') + '" data-cid="' + cidA + '"' + (o.stack ? ' data-stack="1"' : '') + (pc ? ' data-rated="' + (pc.k === 1 ? 'knew' : 'notyet') + '"' : '') + '>' +
      '<div class="ktilt"><div class="kflipper">' +
      '<div class="kface kfront-face"' + (rev ? ' aria-hidden="true"' : '') + '>' + top +
      '<button type="button" class="kreveal" data-act="labs-krev" data-cid="' + cidA + '" aria-expanded="' + (rev ? 'true' : 'false') + '"' + (rev ? ' tabindex="-1"' : '') + '>' +
      '<span class="kfront">' + frontHtml + '</span><span class="khint">Tap to flip</span>' +
      '</button>' +
      '</div>' +
      '<div class="kface fb2"' + (rev ? '' : ' aria-hidden="true"') + '>' +
      top.replace('</div>', '<button type="button" class="kflipback" data-act="labs-krev" data-cid="' + cidA + '" aria-expanded="' + (rev ? 'true' : 'false') + '" aria-label="Flip back to the term"' + (rev ? '' : ' tabindex="-1"') + '>' + ICON.flip + '</button></div>') +
      '<div class="kback" aria-label="' + core.esc(core.strip(frontHtml)) + '">' + backHtml + (card.trap ? '<p class="qsrc" style="margin-top:.375rem"><b>Watch out:</b> ' + card.trap + '</p>' : '') + '</div>' +
      rate +
      '</div>' +
      '</div></div>' +
      '</article>'
    );
  }

  /* turn a card that is on the page: only the face towards the student is readable and focusable */
  function flipCardEl(el, rev) {
    if (!el) return;
    rev = !!rev;
    el.classList.toggle('revealed', rev);
    const front = el.querySelector('.kfront-face');
    const back = el.querySelector('.fb2');
    if (front) { if (rev) front.setAttribute('aria-hidden', 'true'); else front.removeAttribute('aria-hidden'); }
    if (back) { if (rev) back.removeAttribute('aria-hidden'); else back.setAttribute('aria-hidden', 'true'); }
    el.querySelectorAll('.kreveal, .kflipback').forEach(btn => {
      btn.setAttribute('aria-expanded', rev ? 'true' : 'false');
      const inFront = !!btn.closest('.kfront-face');
      if (inFront === rev) btn.setAttribute('tabindex', '-1'); else btn.removeAttribute('tabindex');
    });
  }

  function formulaItemHTML(f) {
    if (!f) return '';
    const eqRaw = f.f != null ? f.f : (f.eq ? core.esc(f.eq) : '');
    const syms = Array.isArray(f.symbols) && f.symbols.length
      ? '<div class="fsym">' + f.symbols.map(pair => '<span class="sy">' + core.esc(pair[0]) + '</span><span class="sm">' + core.esc(pair[1]) + '</span>').join('') + '</div>'
      : '';
    return (
      '<details class="fitem">' +
      '<summary><span class="fname">' + core.esc(f.name || f.title || '') + '</span>' +
      (eqRaw ? '<span class="ff">' + core.esc(core.strip(eqRaw)) + '</span>' : '') +
      '</summary>' +
      '<div class="fbody">' +
      (f.say ? '<p class="fsay">' + f.say + '</p>' : '') +
      (eqRaw ? '<div class="formula">' + eqRaw + '</div>' : '') +
      syms +
      (f.when ? '<p class="fwhen">' + f.when + '</p>' : '') +
      (f.trap ? '<div class="ftrap"><span class="trapglyph" aria-hidden="true">' + ICON.warn + '</span><div class="trapbody"><span class="sr">Trap: </span>' + f.trap + '</div></div>' : '') +
      (f.note ? '<p class="fwhen">' + core.esc(f.note) + '</p>' : '') +
      '</div>' +
      '</details>'
    );
  }

  /* A trap is one quiet row with a single warning glyph; red lives in the glyph only.
     Callout traps already carry their own visible label, so don't add a second one for screen readers. */
  function trapHTML(html) {
    const hasLbl = /^\s*<span class="lbl">/.test(String(html || ''));
    return '<div class="trapitem"><span class="trapglyph" aria-hidden="true">' + ICON.warn + '</span><div class="trapbody">' + (hasLbl ? '' : '<span class="sr">Exam trap: </span>') + html + '</div></div>';
  }

  const EXPANDED_KEEP = Object.create(null);

  /* ---- Keep deck: Stack (one card at a time) or Grid (compact, flip in place). Mode is remembered in U.keepMode. ---- */
  const KSTACK = Object.create(null); /* deck key -> { src: all card ids, ids: this round's queue, pos } */
  function keepMode() {
    const v = core.U().keepMode;
    if (v === 'stack' || v === 'grid') return v;
    return window.matchMedia('(max-width:699px)').matches ? 'stack' : 'grid';
  }

  function kstackState(key, cards) {
    const ids = cards.map(c => c.id);
    let st = KSTACK[key];
    if (!st || st.src.length !== ids.length || st.src.some((id, i) => id !== ids[i])) {
      const pc = core.P().cards || {};
      let pos = ids.findIndex(id => !pc[id]);
      if (pos < 0) pos = ids.length;
      st = KSTACK[key] = { src: ids, ids: ids.slice(), pos };
    }
    return st;
  }

  function kstackCounts(ids) {
    const pc = core.P().cards || {};
    let knew = 0, notyet = 0;
    ids.forEach(id => { const r = pc[id]; if (r) { if (r.k === 1) knew++; else notyet++; } });
    return { knew, notyet };
  }

  function kstackHTML(cards, key) {
    const st = kstackState(key, cards);
    const byId = Object.create(null);
    cards.forEach(c => { byId[c.id] = c; });
    const n = st.ids.length;
    const keyA = core.esc(key);
    if (st.pos >= n) {
      const c = kstackCounts(st.ids);
      return (
        '<div class="kstack kdone" data-key="' + keyA + '">' +
        '<div class="kdone-card"><h3>' + (c.notyet ? 'Round done.' : 'All ' + n + ' known.') + '</h3>' +
        '<p><span class="mono">' + c.knew + '</span> knew it · <span class="mono">' + c.notyet + '</span> not yet</p>' +
        '<div class="kdone-acts">' +
        (c.notyet ? '<button type="button" class="btn pri" data-act="labs-kagain" data-key="' + keyA + '" data-only="1">Go again (not yet only)</button>' : '') +
        '<button type="button" class="btn' + (c.notyet ? '' : ' pri') + '" data-act="labs-kagain" data-key="' + keyA + '" data-only="0">' + ICON.retry + ' Start over</button>' +
        '</div></div></div>'
      );
    }
    const card = byId[st.ids[st.pos]];
    const left = n - st.pos - 1;
    return (
      '<div class="kstack" data-key="' + keyA + '">' +
      '<div class="kstack-meta"><span class="kpos mono" aria-live="polite">' + (st.pos + 1) + ' / ' + n + '</span>' +
      '<span class="khelp">Space flips · ← not yet · → knew it</span></div>' +
      '<div class="kstage" tabindex="0" role="group" aria-label="Key idea ' + (st.pos + 1) + ' of ' + n + '. Space flips the card, left arrow for not yet, right arrow for knew it.">' +
      (left > 1 ? '<span class="kghost g2" aria-hidden="true"></span>' : '') +
      (left > 0 ? '<span class="kghost g1" aria-hidden="true"></span>' : '') +
      kcardHTML(card, { stack: true }) +
      '</div>' +
      '<div class="kstack-acts">' +
      '<button type="button" class="btn" data-act="labs-krate" data-stack="' + keyA + '" data-cid="' + core.esc(card.id) + '" data-k="0">' + ICON.retry + ' Not yet</button>' +
      '<button type="button" class="btn pri" data-act="labs-krate" data-stack="' + keyA + '" data-cid="' + core.esc(card.id) + '" data-k="1">' + ICON.tick + ' Knew it</button>' +
      '</div>' +
      '</div>'
    );
  }

  function kdeckHTML(cards, secId, maxClosed, mode, key) {
    if (mode === 'stack') return kstackHTML(cards, key);
    const expanded = !!(secId && EXPANDED_KEEP[secId]);
    const list = !expanded && cards.length > maxClosed ? cards.slice(0, maxClosed) : cards;
    return '<div class="kgrid">' + list.map(c => kcardHTML(c)).join('') + '</div>';
  }

  function keepModeToggleHTML(mode) {
    return (
      '<div class="seg kmode" role="group" aria-label="Key ideas layout">' +
      '<button type="button" data-act="labs-keep-mode" data-v="stack" aria-pressed="' + (mode === 'stack') + '" aria-label="Stack" title="Stack: one card at a time">' + ICON.stack + '<span class="seg-t">Stack</span></button>' +
      '<button type="button" data-act="labs-keep-mode" data-v="grid" aria-pressed="' + (mode === 'grid') + '" aria-label="Grid" title="Grid: all cards at once">' + ICON.grid + '<span class="seg-t">Grid</span></button>' +
      '</div>'
    );
  }

  /* Shared Keep group renderer reused by inline #keep and the section drawer (drawer: Stack only, compact) */
  function keepGroupsHTML(model, inDrawer) {
    const k = model.keep;
    const secId = model.sec.id;
    const hasAny = k.cards.length || k.formulas.length || k.traps.length;
    if (!hasAny) return '';
    const mode = inDrawer ? 'stack' : keepMode();
    const key = (inDrawer ? 'drawer:' : 'inline:') + secId;
    const maxClosed = 6;
    if (inDrawer) {
      return (
        (k.cards.length ? '<div class="lbl">Key ideas</div><div class="kdeck kdeck-drawer" id="drawer-kdeck-' + core.esc(secId) + '">' + kdeckHTML(k.cards, secId, maxClosed, 'stack', key) + '</div>' : '') +
        (k.formulas.length ? '<div class="lbl" style="margin-top:1rem">Formulas</div><div class="fitems">' + k.formulas.map(formulaItemHTML).join('') + '</div>' : '') +
        (k.traps.length ? '<div class="lbl" style="margin-top:1rem">Traps</div><div class="traps">' + k.traps.map(trapHTML).join('') + '</div>' : '')
      );
    }
    const cardsCol =
      '<div class="keep-col"><div class="lbl">Key ideas' + (k.cards.length ? keepModeToggleHTML(mode) : '') + '</div>' +
      (k.cards.length
        ? '<div class="kdeck kdeck-' + mode + '" id="kdeck-' + core.esc(secId) + '">' + kdeckHTML(k.cards, secId, maxClosed, mode, key) + '</div>' +
          (mode === 'grid' && k.cards.length > maxClosed
            ? '<button type="button" class="btn keep-more" data-act="labs-keep-more" data-sec="' + core.esc(secId) + '">' +
              (EXPANDED_KEEP[secId] ? 'Show fewer' : 'Show all ' + k.cards.length + ' key ideas') + '</button>'
            : '')
        : '<div class="empty-inline"><b>No key ideas here.</b></div>') +
      '</div>';
    const rightCol =
      '<div class="keep-col">' +
      (k.formulas.length ? '<div class="lbl">Formulas</div><div class="fitems">' + k.formulas.map(formulaItemHTML).join('') + '</div>' : '') +
      (k.traps.length ? '<div class="lbl" style="margin-top:' + (k.formulas.length ? '1.25rem' : '0') + '">Traps</div><div class="traps">' + k.traps.map(trapHTML).join('') + '</div>' : '') +
      (!k.formulas.length && !k.traps.length ? '<div class="empty-inline"><b>No formulas or traps here.</b> The key ideas on the left are the whole Keep.</div>' : '') +
      '</div>';
    return '<div class="keep-grid' + (mode === 'grid' && k.cards.length ? ' is-grid' : '') + '">' + cardsCol + rightCol + '</div>';
  }

  function keepHTML(model) {
    const k = model.keep;
    const label = secLabel(model.sec);
    const groups = keepGroupsHTML(model, false);
    if (!groups) {
      return (
        '<section class="keepzone" id="keep">' +
        '<header class="zone-h"><div class="ztext"><h2>Keep · ' + core.esc(label) + '</h2><p>No key ideas, formulas or traps are filed for this section yet.</p></div></header>' +
        '<div class="empty-inline"><b>Nothing filed here yet.</b> Open Formulas for the key formulas and ideas, or keep reading.</div>' +
        '</section>'
      );
    }
    return (
      '<section class="keepzone" id="keep">' +
      '<header class="zone-h">' +
      '<div class="ztext"><h2>Keep · ' + core.esc(label) + '</h2><p>Flip each idea, then say whether you knew it. “Not yet” cards stay in the deck for another go.</p></div>' +
      '<div class="zcount">' + k.cards.length + ' key idea' + (k.cards.length === 1 ? '' : 's') + '<br>' +
      k.formulas.length + ' formula' + (k.formulas.length === 1 ? '' : 's') + '<br>' +
      k.traps.length + ' trap' + (k.traps.length === 1 ? '' : 's') + '</div>' +
      '</header>' +
      groups +
      '</section>'
    );
  }

  function nextSectionHTML(sec) {
    const secs = sectionsList();
    const idx = secs.findIndex(s => s.id === sec.id);
    if (idx < 0 || idx >= secs.length - 1) return '';
    const next = secs[idx + 1];
    return (
      '<a class="nextsec" href="' + core.esc(sectionUrlHash(next)) + '" data-act="labs-sec" data-sec="' + core.esc(next.id) + '">' +
      '<span class="nsl"><span class="nst">Next: ' + core.esc(secLabel(next) + ' · ' + next.title) + '</span></span>' +
      '<span class="na">' + ICON.arrowR + '</span>' +
      '</a>'
    );
  }

  function groupSectionsByChapter() {
    const secs = sectionsList();
    const cm = chMap();
    const byCh = [];
    const seenCh = Object.create(null);
    secs.forEach(s => {
      if (!seenCh[s.ch]) {
        const chObj = cm[s.ch] || {};
        seenCh[s.ch] = { ch: s.ch, label: chObj.title || s.ch, intro: chapterIntro(s.ch, chObj), items: [] };
        byCh.push(seenCh[s.ch]);
      }
      seenCh[s.ch].items.push(s);
    });
    return byCh;
  }

  function splitSectionsForMap() {
    const secs = sectionsList();
    const cm = chMap();
    const byCh = [];
    const seenCh = Object.create(null);
    const classSecs = [];
    secs.forEach(s => {
      if (s.kind === 'class') {
        classSecs.push(s);
        return;
      }
      if (!seenCh[s.ch]) {
        const chObj = cm[s.ch] || {};
        seenCh[s.ch] = { ch: s.ch, label: chObj.title || s.ch, intro: chapterIntro(s.ch, chObj), items: [] };
        byCh.push(seenCh[s.ch]);
      }
      seenCh[s.ch].items.push(s);
    });
    return { byCh, classSecs };
  }

  function qAnswered(qid) {
    const pq = core.P().q && core.P().q[qid];
    return !!(pq && (pq.r != null || pq.n > 0));
  }

  function qidsForSection(sec) {
    if (!sec) return [];
    const seen = Object.create(null);
    const ids = [];
    const push = id => {
      if (!id || seen[id]) return;
      seen[id] = true;
      ids.push(id);
    };
    (sec.checks || []).forEach(push);
    (C().questions || []).forEach(q => {
      if (q && (secCanon(q.sec) === sec.id || (sec._virtual && q.ch === sec.ch))) push(q.id);
    });
    return ids;
  }

  function coverageFromIds(ids) {
    let done = 0;
    const total = ids.length;
    ids.forEach(id => { if (qAnswered(id)) done++; });
    return { done, total, pct: total ? Math.round((done / total) * 100) : 0 };
  }

  function chapterCoverage(chId) {
    const secs = sectionsList().filter(s => s.ch === chId);
    const chSecIds = Object.create(null);
    secs.forEach(s => { chSecIds[s.id] = true; });
    const seen = Object.create(null);
    const ids = [];
    const push = id => { if (id && !seen[id]) { seen[id] = true; ids.push(id); } };
    (C().questions || []).forEach(q => {
      if (q && (q.ch === chId || (q.sec && chSecIds[secCanon(q.sec)]))) push(q.id);
    });
    secs.forEach(s => (s.checks || []).forEach(push));
    return coverageFromIds(ids);
  }

  function courseCoverage() {
    const ids = (C().questions || []).map(q => q.id);
    return coverageFromIds(ids);
  }

  function sectionSwitcherHTML(curSec) {
    const secs = sectionsList();
    if (secs.length <= 1) return '';
    const byCh = groupSectionsByChapter();

    return (
      '<details class="sec-navwrap">' +
      '<summary>All sections (' + secs.length + ')</summary>' +
      '<div class="sec-navlist">' +
      byCh.map(grp => (
        '<div class="sec-navch">' + core.esc(grp.label) + '</div>' +
        grp.items.map(s => (
          '<button type="button" class="sec-navbtn" aria-current="' + (s.id === curSec.id ? 'true' : 'false') + '" data-act="labs-sec" data-sec="' + core.esc(s.id) + '">' +
          '<span>' + core.esc(s.title) + '</span><span class="sec-navid">' + core.esc(s.id) + '</span></button>'
        )).join('')
      )).join('') +
      '</div></details>'
    );
  }

  function tickrowHTML(units, limit, keepEmpty) {
    const secs = Array.isArray(units) ? units : sectionsList();
    const list = limit && secs.length > limit ? secs.slice(0, limit) : secs;
    const m = marksObj();
    /* Sixteen identical empty bars say nothing: draw the row only once something is marked. */
    if (!keepEmpty && !list.some(s => m.seen(s.id) || m.checked(s.id) || m.solid(s.id))) return '';
    return '<span class="tickrow" aria-hidden="true">' + list.map((s, i) => {
      const solid = m.solid(s.id);
      const checked = m.checked(s.id);
      const seen = m.seen(s.id);
      const cls = solid ? 'solid' : (checked ? 'checked' : (seen ? 'seen' : ''));
      return '<i class="' + cls + '" style="--i:' + i + '"></i>';
    }).join('') + '</span>';
  }

  /* Rows with nothing answered stay quiet; the tooltip still carries the 0/N. */
  function bankTitle(cov) {
    return cov && cov.done ? '' : ' title="Question bank: 0 of ' + (cov ? cov.total : 0) + ' answered"';
  }

  function bankLineHTML(cov) {
    const pct = cov && cov.total ? Math.round((cov.done / cov.total) * 100) : 0;
    const done = cov ? cov.done : 0;
    const total = cov ? cov.total : 0;
    return (
      '<span class="bankbar" aria-hidden="true"><i style="width:' + pct + '%"></i></span>' +
      '<span class="bankn" title="Bank coverage: ' + done + ' of ' + total + ' questions answered">' +
      done.toLocaleString('en-GB') + '/' + total.toLocaleString('en-GB') + '</span>'
    );
  }

  function spineSummaryHTML() {
    const secs = sectionsList();
    const m = marksObj();
    let seen = 0, solid = 0, checked = 0;
    secs.forEach(s => {
      if (m.seen(s.id)) seen++;
      if (m.checked(s.id)) checked++;
      if (m.solid(s.id)) solid++;
    });
    return (
      '<div class="ss-row"><span>' + seen + ' of ' + secs.length + ' seen</span><span class="mono">' + solid + ' solid</span></div>' +
      tickrowHTML(secs) +
      '<div class="ss-row" style="margin-top:.375rem"><span>' + checked + ' checked</span><span class="mono">' + secs.length + ' total</span></div>'
    );
  }

  function chapterStatText(items) {
    const m = marksObj();
    let seen = 0, solid = 0;
    items.forEach(s => {
      if (m.seen(s.id)) seen++;
      if (m.solid(s.id)) solid++;
    });
    return seen + '/' + items.length + ' seen · ' + solid + ' solid';
  }

  function spineRowHTML(s, curSec, isClass) {
    const isCur = !!(curSec && s.id === curSec.id);
    const cov = coverageFromIds(qidsForSection(s));
    return (
      '<button type="button" class="srow compact' + (isClass ? ' from' : '') + '" data-act="labs-sec" data-sec="' + core.esc(s.id) + '" aria-current="' + (isCur ? 'page' : 'false') + '"' + bankTitle(cov) + '>' +
      '<span class="srow-top">' +
      '<span class="snum">' + core.esc(secPrefix(s)) + '</span>' +
      '<span class="stitle">' + core.esc(s.title) + '</span>' +
      marksHTML(s) +
      '</span>' +
      '<span class="srow-bot' + (cov && cov.done ? '' : ' zero') + '" data-bankfor="' + core.esc(s.id) + '">' + bankLineHTML(cov) + '</span>' +
      '</button>'
    );
  }

  function spineHTML(curSec) {
    const c = C();
    const secs = sectionsList();
    const map = splitSectionsForMap();
    const dest = labsBnavDest();
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    const exInfo = examInfo();
    const exDate = examDateShort();
    const onFormulas = core.U().tab === 'formulas' || examSub === 'cram';
    const hasVirtual = secs.length > 0 && secs.every(s => !!s._virtual);

    const navCur = id => (id === 'formulas' ? onFormulas : (dest === id && !(id === 'mock' && onFormulas)));
    const nav = [
      ['home', 'Home', ICON.home, 'data-tab="home"'],
      ['sections', 'Sections', ICON.list, 'data-act="labs-sections"'],
      ['mock', 'Practise', ICON.target, 'data-tab="mock"'],
      ...(hasCramContent() ? [['formulas', 'Formulas', ICON.sigma, 'data-act="labs-exam-sub" data-sub="cram"']] : [])
    ].map(([id, label, ic, attr]) => (
      '<button type="button" ' + attr + (navCur(id) ? ' aria-current="page"' : '') + '>' + ic + '<span>' + label + '</span></button>'
    )).join('');

    const cm = chMap();
    const chapGroupsHTML = map.byCh.map((grp, idx) => {
      if (hasVirtual) return grp.items.map(s => spineRowHTML(s, curSec, false)).join('');
      const ch = cm[grp.id];
      const num = (ch && ch.n != null) ? String(ch.n).padStart(2, '0') : String(idx + 1).padStart(2, '0');
      const title = (ch && ch.title) || grp.label || grp.id;
      return (
        '<div class="chaphead" id="spine-ch-' + core.esc(grp.id) + '">' +
        '<span class="chn">' + core.esc(num) + '</span>' +
        '<h2>' + core.esc(title) + '</h2>' +
        '<span class="chstat">' + core.esc(chapterStatText(grp.items)) + '</span>' +
        '</div>' +
        grp.items.map(s => spineRowHTML(s, curSec, false)).join('')
      );
    }).join('');

    const classHTML = map.classSecs.length
      ? '<div class="chaphead band-h"><span class="chn">From class</span><h2>Class notes</h2></div>' +
        map.classSecs.map(s => spineRowHTML(s, curSec, true)).join('')
      : '';

    return (
      '<div class="spine-brand">' +
      '<div class="sb-top"><span class="brand-badge">' + core.esc(brandLetter()) + '</span><span class="brand-code">' + core.esc(courseCode()) + '</span></div>' +
      '<div class="sb-name">' + core.esc(c.shortTitle || c.title || 'Revision') + '</div>' +
      '<div class="sb-sub">' + core.esc((exInfo ? exInfo.label + ' revision' : 'Revision') + ' · ' + secs.length + (hasVirtual ? ' ' + chPl(secs.length) : ' sections')) + '</div>' +
      '</div>' +
      '<nav class="spine-nav" aria-label="Main">' + nav +
      '<button type="button" data-act="search"><span style="display:contents">' + ICON.search + '</span><span>Search</span><span class="kbd">/</span></button>' +
      '</nav>' +
      '<div class="spine-body" id="spine-body">' +
      '<div class="spine-sum" id="spine-sum">' + spineSummaryHTML() + '</div>' +
      '<div class="spine-list">' + chapGroupsHTML + classHTML + '</div>' +
      '</div>' +
      '<div class="spine-foot">' +
      (exInfo
        ? '<button type="button" class="sf-exam" data-act="settings" data-sub="exam">' + ICON.calendar +
          '<span>' + core.esc(examShort()) + '</span>' +
          '<span class="grow">' + core.esc(exDate) + '</span></button>'
        : (datesMode() === 'empty'
          ? '<button type="button" class="sf-exam" data-act="settings" data-sub="exam">' + ICON.calendar + '<span>Add exam date</span></button>'
          : '')) +
      '<div class="sf-row">' +
      '<button type="button" class="btn" data-act="settings">' + ICON.gear + ' Settings</button>' +
      '<button type="button" class="btn" data-act="labs-theme-toggle" title="Switch theme">' +
      (isDark ? ICON.sun : ICON.moon) + ' ' + (isDark ? 'Light' : 'Dark') + '</button>' +
      '</div>' +
      '</div>'
    );
  }

  function mountSpine(sec) {
    let sp = document.getElementById('spine');
    if (!sp) {
      sp = document.createElement('aside');
      sp.id = 'spine';
      sp.className = 'spine';
      sp.setAttribute('aria-label', 'Course');
      document.body.appendChild(sp);
    }
    const prevBody = document.getElementById('spine-body');
    const prevTop = prevBody ? prevBody.scrollTop : 0;
    sp.innerHTML = spineHTML(sec || null);
    const nextBody = document.getElementById('spine-body');
    if (nextBody && prevTop > 0) nextBody.scrollTop = prevTop;
    const activeRow = sp.querySelector('.srow[aria-current="page"]');
    if (activeRow && activeRow.scrollIntoView) {
      activeRow.scrollIntoView({ block: 'nearest' });
    }
    snapSpineTop(nextBody);
  }

  /* Never leave a half-cut row or chapter head clipped at the top edge of the spine list */
  function snapSpineTop(body) {
    if (!body || body.scrollTop <= 0) return;
    const top = body.getBoundingClientRect().top;
    const rows = body.querySelectorAll('.chaphead, .srow');
    for (let i = 0; i < rows.length; i++) {
      const r = rows[i].getBoundingClientRect();
      if (r.bottom <= top + 1) continue;
      if (r.top < top - 1) body.scrollTop += (r.bottom - top);
      break;
    }
  }

  function refreshSpine() {
    const sp = document.getElementById('spine');
    if (!sp) return;
    const prevBody = document.getElementById('spine-body');
    const prevTop = prevBody ? prevBody.scrollTop : 0;
    sp.innerHTML = spineHTML(activeSec || null);
    const nextBody = document.getElementById('spine-body');
    if (nextBody && prevTop > 0) nextBody.scrollTop = prevTop;
  }

  /* Wrong-answered questions tagged to this section (drawer Mistakes) */
  function mistakesForSection(sec, includeOpen) {
    if (!sec) return { wrong: [], visible: [] };
    const pq = core.P().q || {};
    const byId = Object.create(null);
    const ordered = [];
    const pushQ = q => {
      if (!q || byId[q.id]) return;
      if (secCanon(q.sec) !== sec.id) return;
      byId[q.id] = q;
      ordered.push(q);
    };
    (sec.checks || []).forEach(id => pushQ(activeModel && activeModel.qById[id]));
    (C().questions || []).forEach(pushQ);

    const wrong = [];
    const visible = [];
    ordered.forEach(q => {
      const rec = pq[q.id];
      const isWrong = !!(rec && rec.r === 0);
      if (isWrong) wrong.push(q);
      if (isWrong || (includeOpen && OPEN_MISTAKE[q.id])) visible.push(q);
    });
    return { wrong, visible };
  }

  function mistakeItemHTML(q, model) {
    const pq = core.P().q && core.P().q[q.id];
    const isFixed = !!(pq && pq.r === 1);
    const isOpen = !!OPEN_MISTAKE[q.id];
    const stem0 = core.strip(q.stem || '') || 'Question';
    const stem = /[?.:!)”"]$/.test(stem0.trim()) ? stem0 : stem0.trim() + ' …';
    const tagTxt = isFixed ? 'Right' : (pq && pq.r === 0.5 ? 'Part' : 'Wrong');
    return (
      '<details class="mistake-item' + (isFixed ? ' is-fixed' : '') + '" data-qid="' + core.esc(q.id) + '"' + (isOpen ? ' open' : '') + '>' +
      '<summary class="mistake-summary">' +
      '<span class="mistake-stem">' + core.esc(stem) + '</span>' +
      '<span class="mistake-tag">' + tagTxt + '</span>' +
      '</summary>' +
      '<div class="mistake-body">' + questionCardHTML(q, model) + '</div>' +
      '</details>'
    );
  }

  function drawerMistakesZoneHTML(model) {
    const info = mistakesForSection(model.sec, true);
    return (
      '<div class="drawer-sec" id="drawer-mistakes-zone">' +
      '<h3 class="drawer-sec-h"><span>Mistakes in this section</span><span id="drawer-mistakes-count">' + info.wrong.length + '</span></h3>' +
      (info.visible.length
        ? '<div class="mistake-list" id="drawer-mistake-list">' + info.visible.map(q => mistakeItemHTML(q, model)).join('') + '</div>'
        : '<div class="drawer-empty" id="drawer-mistakes-empty">No mistakes here yet. Wrong check answers will appear here so you can retry in place.</div>') +
      '</div>'
    );
  }

  function drawerKeepZoneHTML(model) {
    const groups = keepGroupsHTML(model, true);
    return (
      '<div class="drawer-sec" id="drawer-keep-zone">' +
      (groups || '<div class="empty-inline"><b>Nothing filed in Keep yet.</b> Flashcards, formulas, and exam traps appear here when tagged.</div>') +
      '</div>'
    );
  }

  function drawerHTML(model) {
    const sec = model.sec;
    const wrongCnt = mistakesForSection(sec, false).wrong.length;
    return (
      '<div class="drawer-head">' +
      '<button type="button" class="iconbtn drawer-toggle" data-act="labs-drawer-toggle" aria-controls="drawer-body" aria-expanded="false" aria-label="Collapse Keep and mistakes" title="Keep and mistakes">' +
      ICON.drawer + (wrongCnt > 0 ? '<span class="drawerbtn-cnt">' + wrongCnt + '</span>' : '') + '</button>' +
      '<div class="dh"><b>Keep and mistakes</b></div>' +
      '<button type="button" class="iconbtn drawer-x" data-act="labs-drawer-close" aria-label="Close drawer">' + ICON.close + '</button>' +
      '</div>' +
      '<div class="drawer-body" id="drawer-body">' +
      drawerKeepZoneHTML(model) +
      drawerMistakesZoneHTML(model) +
      '</div>'
    );
  }

  /* >= 1440: a third column, open unless the student collapsed it (U.drawer === false). 1024-1439: an overlay, closed until opened. */
  function drawerIsOpen() {
    const w = window.innerWidth;
    if (w < 1024) return false;
    if (w >= 1440) return core.U().drawer !== false;
    return drawerOverlay;
  }

  function setDrawerOpen(open) {
    if (window.innerWidth >= 1440) {
      core.U().drawer = !!open;
      core.save();
    } else {
      drawerOverlay = !!open;
    }
    syncDrawerState();
  }

  function syncDrawerState() {
    const w = window.innerWidth;
    const open = drawerIsOpen();
    document.body.classList.toggle('drawer-open', open);
    document.body.classList.toggle('drawer-rail', w >= 1440 && !open);
    const dr = document.getElementById('drawer');
    if (dr) {
      const hidden = !open && w < 1440;
      if (hidden) dr.setAttribute('inert', ''); else dr.removeAttribute('inert');
      const body = dr.querySelector('.drawer-body');
      if (body) { if (open) body.removeAttribute('inert'); else body.setAttribute('inert', ''); }
    }
    document.querySelectorAll('[data-act="labs-drawer-toggle"]').forEach(b => {
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (b.classList.contains('drawer-toggle')) b.setAttribute('aria-label', open ? 'Collapse Keep and mistakes' : 'Open Keep and mistakes');
    });
  }

  function mountDrawer(model) {
    let dr = document.getElementById('drawer');
    if (!dr) {
      dr = document.createElement('aside');
      dr.id = 'drawer';
      dr.className = 'drawer';
      dr.setAttribute('aria-label', 'Keep and mistakes');
      document.body.appendChild(dr);
    }
    dr.innerHTML = drawerHTML(model);
    syncDrawerState();
  }

  function refreshDrawer() {
    if (!activeModel || !activeSec) return;
    const zone = document.getElementById('drawer-mistakes-zone');
    const info = mistakesForSection(activeSec, true);
    document.querySelectorAll('[data-act="labs-drawer-toggle"]').forEach(btn => {
      const cnt = btn.querySelector('.drawerbtn-cnt');
      if (info.wrong.length > 0) {
        if (cnt) cnt.textContent = String(info.wrong.length);
        else btn.insertAdjacentHTML('beforeend', '<span class="drawerbtn-cnt">' + info.wrong.length + '</span>');
      } else if (cnt) {
        cnt.remove();
      }
    });
    if (!zone) return;
    const cntEl = document.getElementById('drawer-mistakes-count');
    if (cntEl) cntEl.textContent = String(info.wrong.length);

    /* Preserve open <details.mistake-item> DOM nodes so retry focus stays steady */
    const list = document.getElementById('drawer-mistake-list');
    if (!list || info.visible.length === 0) {
      zone.outerHTML = drawerMistakesZoneHTML(activeModel);
      return;
    }
    const pq = core.P().q || {};
    const existingById = Object.create(null);
    list.querySelectorAll('.mistake-item[data-qid]').forEach(el => {
      existingById[el.dataset.qid] = el;
    });
    const wantedIds = new Set(info.visible.map(q => q.id));
    Object.keys(existingById).forEach(qid => {
      if (!wantedIds.has(qid)) existingById[qid].remove();
    });
    info.visible.forEach(q => {
      const el = existingById[q.id];
      if (!el) {
        list.insertAdjacentHTML('beforeend', mistakeItemHTML(q, activeModel));
      } else {
        const rec = pq[q.id];
        const isFixed = !!(rec && rec.r === 1);
        el.classList.toggle('is-fixed', isFixed);
        const tag = el.querySelector('.mistake-tag');
        if (tag) tag.textContent = isFixed ? 'Right' : (rec && rec.r === 0.5 ? 'Part' : 'Wrong');
      }
    });
  }

  function renderSectionPage(model) {
    const sec = model.sec;
    const ch = chMap()[sec.ch];
    const chLabel = (ch && (ch.title || ch.short)) || sec.ch;
    const cs = checkStats(sec);
    const beatCount = (model.sliced.beats || []).length;
    const wrongCnt = mistakesForSection(sec, false).wrong.length;

    return (
      '<div class="section-page section-enter view-anim" id="section-page" data-sec="' + core.esc(sec.id) + '" tabindex="-1">' +
      '<header class="sechead" id="sechead">' +
      '<div class="sechead-row">' +
      '<button type="button" class="iconbtn back" data-act="labs-sections" aria-label="Back to sections">' + ICON.arrowL + '</button>' +
      '<span class="sechead-id">' + core.esc(secLabel(sec)) + '</span>' +
      '<span class="sechead-title">' + core.esc(sec.title) + '</span>' +
      '<span class="sechead-spacer"></span>' +
      '<button type="button" class="iconbtn drawerbtn" id="labs-drawer-btn" data-act="labs-drawer-toggle" aria-controls="drawer" aria-expanded="false" aria-label="Keep and mistakes" title="Keep and mistakes">' +
      ICON.drawer +
      (wrongCnt > 0 ? '<span class="drawerbtn-cnt">' + wrongCnt + '</span>' : '') +
      '</button>' +
      '</div>' +
      progress3HTML(model, 0) +
      '</header>' +
      '<div class="section-body"><div class="section-col" id="read">' +
      '<header class="section-hero">' +
      '<h1 class="section-title">' + core.esc(sec.title) + '</h1>' +
      (model.sliced.ledeHtml ? '<p class="lede">' + model.sliced.ledeHtml + '</p>' : '') +
      '<div class="hero-meta">' +
      '<span class="mono">' + core.esc(secLabel(sec) + ' · ' + chLabel + (sec.minutes ? ' · ' + sec.minutes + ' min' : '') + ' · ' + beatCount + ' beat' + (beatCount === 1 ? '' : 's')) + '</span>' +
      (sec.from ? '<span class="pill warn">' + ICON.book + ' Class notes</span>' : '') +
      (cs.total ? '<span class="mono hm-checks">' + cs.done + ' / ' + cs.total + ' checks answered</span>' : '') +
      '</div>' +
      '<div class="head-marks" id="head-marks">' + headMarksHTML(sec) + '</div>' +
      '</header>' +
      beatsHTML(model) +
      '<div id="doneblock">' + doneblockHTML(sec) + '</div>' +
      '<div id="zone-check-anchor"></div>' +
      keepHTML(model) +
      (model.sliced.footerHtml ? '<footer class="sources"><details><summary>Sources &amp; traceability</summary><div class="sourcebody">' + model.sliced.footerHtml + '</div></details></footer>' : '') +
      nextSectionHTML(sec) +
      '</div></div>' +
      '</div>'
    );
  }

  /* ---------- Live scroll, resume position & chrome refresh ---------- */
  function saveResumeDebounced(beatId) {
    if (!activeSec) return;
    const u = core.U();
    u.resume = {
      view: 'section',
      sec: activeSec.id,
      beat: beatId || curBeatId || null,
      y: Math.round(window.scrollY || 0)
    };
    clearTimeout(resumeTimer);
    resumeTimer = setTimeout(() => {
      core.save();
    }, 450);
  }

  function detectCurrentBeat() {
    const beats = document.querySelectorAll('.beat[data-beat]');
    if (!beats.length) return null;
    const yMark = (window.innerHeight || 667) * 0.35;
    let best = beats[0].dataset.beat;
    for (let i = 0; i < beats.length; i++) {
      if (beats[i].getBoundingClientRect().top <= yMark) {
        best = beats[i].dataset.beat;
      }
    }
    return best;
  }

  function updateReadFromScroll() {
    if (!activeSec || !activeModel) return;
    curBeatId = detectCurrentBeat();
    const rp = readPercent();
    const rv = document.getElementById('p3-read-v');
    const rb = document.getElementById('p3-read-b');
    const seen = marksObj().seen(activeSec.id);
    if (rv) rv.textContent = readLabel(activeModel, seen);
    if (rb) rb.style.width = rp + '%';
    saveResumeDebounced(curBeatId);
  }

  /* Rate the top card of a stack: it flies off (or cross-fades under reduced motion), then the next card is dealt. */
  function kstackAdvance(key, cid, k) {
    const host = document.querySelector('.kstack[data-key="' + CSS.escape(key) + '"]');
    const st = KSTACK[key];
    if (!host || !st || host.dataset.busy) return;
    host.dataset.busy = '1';
    const hadFocus = host.contains(document.activeElement);
    const card = host.querySelector('.kcard-stack');
    const reduce = reducedMotion();
    if (card) card.classList.add(reduce ? 'fade-out' : (k ? 'fly-r' : 'fly-l'));
    const finish = () => {
      st.pos++;
      delete REVEALED[cid];
      document.querySelectorAll('.kcard[data-cid="' + CSS.escape(cid) + '"]:not([data-stack])').forEach(el => {
        const cardObj = ((activeModel && activeModel.keep.cards) || []).find(c => c.id === cid);
        if (cardObj) el.outerHTML = kcardHTML(cardObj);
      });
      const cur = document.querySelector('.kstack[data-key="' + CSS.escape(key) + '"]');
      if (cur && activeModel) {
        cur.outerHTML = kstackHTML(activeModel.keep.cards, key);
        const nh = document.querySelector('.kstack[data-key="' + CSS.escape(key) + '"]');
        if (nh && hadFocus) {
          const tgt = nh.querySelector('.kstage') || nh.querySelector('button');
          if (tgt) tgt.focus({ preventScroll: true });
        }
        const left = st.ids.length - st.pos;
        announce(left > 0 ? (st.pos + 1) + ' of ' + st.ids.length : 'Round done');
      }
      refreshChrome();
    };
    setTimeout(finish, reduce ? 180 : 320);
  }

  function refreshChrome() {
    if (!activeSec || !activeModel) return;
    const cs = checkStats(activeSec);
    const ks = keepStats(activeModel);
    const m = marksObj();
    const isSeen = m.seen(activeSec.id);
    const rp = isSeen ? 100 : readPercent();
    const cp = cs.total ? Math.round((cs.done / cs.total) * 100) : (m.checked(activeSec.id) ? 100 : 0);
    const kp = ks.total ? Math.round((ks.rated / ks.total) * 100) : 100;

    const rv = document.getElementById('p3-read-v');
    const rb = document.getElementById('p3-read-b');
    const cv = document.getElementById('p3-check-v');
    const cb = document.getElementById('p3-check-b');
    const kv = document.getElementById('p3-keep-v');
    const kb = document.getElementById('p3-keep-b');
    if (rv) rv.textContent = readLabel(activeModel, isSeen);
    if (rb) { rb.style.width = rp + '%'; rb.closest('.p3').classList.toggle('done', isSeen); }
    if (cv) cv.textContent = cs.total ? cs.done + '/' + cs.total : '0';
    if (cb) { cb.style.width = cp + '%'; cb.closest('.p3').classList.toggle('done', cs.total > 0 && cs.done === cs.total); }
    if (kv) kv.textContent = ks.total ? ks.rated + '/' + ks.total : 'Ready';
    if (kb) { kb.style.width = kp + '%'; kb.closest('.p3').classList.toggle('done', ks.total > 0 && ks.rated === ks.total); }

    const hm = document.getElementById('head-marks');
    if (hm) hm.innerHTML = headMarksHTML(activeSec);

    const db = document.getElementById('doneblock');
    if (db) db.innerHTML = doneblockHTML(activeSec);

    refreshSpine();
    refreshDrawer();
    window.dispatchEvent(new Event('resize'));
  }

  function findQuestion(qid) {
    if (!qid) return null;
    if (activeModel && activeModel.qById && activeModel.qById[qid]) return activeModel.qById[qid];
    return (C().questions || []).find(q => q.id === qid) || null;
  }

  function setupSection(u, restoreY, restoreBeat) {
    if (scrollHandler) window.removeEventListener('scroll', scrollHandler);
    scrollHandler = () => updateReadFromScroll();
    window.addEventListener('scroll', scrollHandler, { passive: true });

    if (resizeHandler) window.removeEventListener('resize', resizeHandler);
    resizeHandler = () => syncDrawerState();
    window.addEventListener('resize', resizeHandler);

    mountSpine(activeSec);
    mountDrawer(activeModel);

    if (pendingBeatId) {
      const bid = pendingBeatId;
      pendingBeatId = null;
      const bel = document.querySelector('.beat[data-beat="' + CSS.escape(bid) + '"]');
      if (bel) {
        if (bel.scrollIntoView) bel.scrollIntoView({ behavior: 'auto', block: 'center' });
        bel.classList.remove('flashbeat');
        void bel.offsetWidth;
        bel.classList.add('flashbeat');
        curBeatId = bid;
      }
    } else if (pendingCardId) {
      const cid = pendingCardId;
      pendingCardId = null;
      const cel = document.querySelector('.kcard[data-cid="' + CSS.escape(cid) + '"]') || document.getElementById('keep');
      if (cel) {
        if (cel.scrollIntoView) cel.scrollIntoView({ behavior: 'auto', block: 'center' });
        cel.classList.remove('flashhit');
        void cel.offsetWidth;
        cel.classList.add('flashhit');
      }
    } else if (restoreY > 0) {
      window.scrollTo(0, restoreY);
      requestAnimationFrame(() => window.scrollTo(0, restoreY));
    } else if (restoreBeat) {
      const bel = document.querySelector('.beat[data-beat="' + CSS.escape(restoreBeat) + '"]');
      if (bel && bel.scrollIntoView) bel.scrollIntoView({ behavior: 'auto', block: 'start' });
    }

    const landedY = restoreY > 0 ? restoreY : Math.round(window.scrollY || 0);
    const landedBeat = restoreBeat || curBeatId || (activeModel.sliced.beats[0] && activeModel.sliced.beats[0].id) || null;
    u.resume = {
      view: 'section',
      sec: activeSec.id,
      beat: landedBeat,
      y: landedY
    };
    core.save();
    /* Update read bar UI without overwriting restored resume before scroll settles */
    curBeatId = detectCurrentBeat() || landedBeat;
    const rp = readPercent();
    const rv = document.getElementById('p3-read-v');
    const rb = document.getElementById('p3-read-b');
    const seen = marksObj().seen(activeSec.id);
    if (rv) rv.textContent = readLabel(activeModel, seen);
    if (rb) rb.style.width = rp + '%';
    window.dispatchEvent(new Event('resize'));
  }

  /* ---------- Interactive actions ---------- */
  function quick5Stats() {
    ensureQuick5Selection(false);
    const total = quick5.qids.length;
    const pos = Math.max(0, Math.min(quick5.idx || 0, total));
    const q = pos < total ? findQuestion(quick5.qids[pos]) : null;
    const pq = core.P().q || {};
    let right = 0, wrong = 0;
    quick5.qids.forEach(id => {
      const a = pq[id];
      if (!a || a.r == null) return;
      if (a.r === 1) right++;
      else wrong++;
    });
    const pct = total ? Math.round((pos / total) * 100) : 0;
    return { total, pos, q, right, wrong, pct };
  }

  function refreshQuick5Status() {
    if (!quick5.open || activeView !== 'home') return;
    const st = quick5Stats();
    const qb = document.querySelector('#view .queuebar');
    if (qb) {
      qb.innerHTML =
        '<span class="qpos">Question ' + Math.min(st.pos + 1, Math.max(1, st.total)) + ' of ' + st.total + '</span>' +
        '<span class="meter"><i style="width:' + st.pct + '%"></i></span>' +
        '<span class="qstat">' + st.right + ' right · ' + st.wrong + ' wrong</span>';
    }
    refreshSpine();
  }

  function cardOptsForView(qid) {
    if (activeView === 'mock') {
      const m = core.Mock && activeMock();
      if (m && m.ids) {
        const idx = m.ids.indexOf(qid);
        return {
          pos: idx >= 0 ? idx + 1 : 1,
          total: m.ids.length,
          mock: m,
          showDetails: !!m.done
        };
      }
    }
    if (activeView !== 'practice') return null;
    const linked = practLinkedSet();
    if (linked && linked.ids.length === 1 && linked.ids[0] === qid) {
      return { single: true, showDetails: true };
    }
    const qIds = linked ? linked.ids : (pract.queues[pract.door] || []);
    const posIdx = linked ? pract.linkedIdx : (pract.idx[pract.door] || 0);
    const q = findQuestion(qid);
    return {
      pos: Math.min(posIdx + 1, Math.max(1, qIds.length)),
      total: qIds.length,
      showDetails: true
    };
  }

  function refreshQuestionCard(qid) {
    const q = findQuestion(qid);
    if (!q) return;
    const modelForCard = activeSec ? activeModel : null;
    const opts = cardOptsForView(qid);
    document.querySelectorAll('.qcard[data-qid="' + CSS.escape(qid) + '"]').forEach(card => {
      card.outerHTML = questionCardHTML(q, modelForCard, opts);
    });
    if (core.Figs && core.Figs.decorate) {
      document.querySelectorAll('.qcard[data-qid="' + CSS.escape(qid) + '"]').forEach(card => {
        core.Figs.decorate(card);
      });
    }
    if (activeSec) {
      refreshChrome();
    } else if (activeView === 'home') {
      refreshQuick5Status();
      const nsHost = document.getElementById('labs-next-host');
      if (nsHost) nsHost.innerHTML = heroHTML(nextStep());
    } else if (activeView === 'practice') {
      refreshPractiseAfterAnswer();
    } else if (activeView === 'mock') {
      updateMockChrome();
    }
  }

  /* The review flag (P().q[id].f) — the one engine path Flag always used; "Not sure" now drives it too, so Classic, exports and the Mistakes door agree. */
  function setQuestionFlag(qid, on) {
    const p = core.P();
    p.q = p.q || {};
    const prev = p.q[qid];
    if (prev) {
      prev.f = on ? 1 : 0;
      prev.ft = core.now();      /* the record stays, even when empty: a deleted one would come back from sync or another tab */
    } else if (on) {
      p.q[qid] = { f: 1, ft: core.now(), t: 0 };
    }
  }

  function submitResult(q, resp, r, unsure) {
    const wasUnsure = !!(unsure || UNSURE_Q[q.id]);
    delete DRAFT[q.id];
    delete WRITTEN_REV[q.id];
    delete PEEK_OPEN[q.id];
    delete RETRY_Q[q.id];
    delete UNSURE_Q[q.id];
    delete GUESS_UNDO[q.id];
    delete STEPS_OPEN[q.id];
    delete NUM_ERR[q.id];
    core.record(q, resp, r, wasUnsure);
    core.buzz(r === 1);
    refreshQuestionCard(q.id);
  }

  function submitQuestion(qid) {
    const q = findQuestion(qid);
    if (!q) return;
    let resp = Object.prototype.hasOwnProperty.call(DRAFT, qid) ? DRAFT[qid] : undefined;
    if (q.type === 'order' && !Array.isArray(resp)) resp = defaultOrder(q);
    if (!core.answered(q, resp)) return;
    if (q.type === 'num') {
      const parts = q.parts || [];
      const vals = Array.isArray(resp) ? resp : parts.map(() => '');
      const bad = {};
      let firstBad = -1;
      vals.forEach((raw, idx) => {
        const s = String(raw == null ? '' : raw).trim();
        if (!s) return;
        const parsed = core.parseNum ? core.parseNum(s) : Number(s);
        if (typeof parsed !== 'number' || !Number.isFinite(parsed)) {
          bad[idx] = true;
          if (firstBad < 0) firstBad = idx;
        }
      });
      if (firstBad >= 0) {
        const msg = "Couldn't read that number — check symbols or brackets";
        NUM_ERR[qid] = { msg, bad };
        refreshQuestionCard(qid);
        if (core.toast) core.toast(msg);
        const inp = document.getElementById('qn-' + q.id + '-' + firstBad);
        if (inp) inp.focus();
        return;
      }
      delete NUM_ERR[qid];
    }
    const r = core.grade(q, resp);
    if (r == null) return;
    submitResult(q, resp, r, !!UNSURE_Q[qid]);
  }

  function markDone() {
    if (!activeSec) return;
    const p = core.P();
    p.seen = p.seen || {};
    p.seen[activeSec.id] = core.now();
    core.save(true);
    core.toast('Marked as seen');
    refreshChrome();
  }

  function jumpToBeat(beatId) {
    const el = document.getElementById('beat-' + beatId) || document.querySelector('[data-beat="' + CSS.escape(beatId) + '"]');
    if (!el) return;
    el.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'start' });
    if (!reducedMotion()) {
      el.classList.remove('flashbeat');
      void el.offsetWidth;
      el.classList.add('flashbeat');
    }
  }

  function jumpToZone(to) {
    const beh = reducedMotion() ? 'auto' : 'smooth';
    if (to === 'read') {
      const topEl = document.getElementById('read') || document.getElementById('zone-read');
      if (topEl) topEl.scrollIntoView({ behavior: beh, block: 'start' });
      return;
    }
    if (to === 'check') {
      const ck = document.querySelector('.checkblock') || document.getElementById('zone-check-anchor');
      if (ck) ck.scrollIntoView({ behavior: beh, block: 'center' });
      return;
    }
    if (to === 'keep') {
      const kp = document.getElementById('keep') || document.getElementById('zone-keep');
      if (kp) kp.scrollIntoView({ behavior: beh, block: 'start' });
    }
  }

  /* ---------- C3: First open, Home, Quick 5 & Sections map ---------- */
  function examInfo() {
    const ev = core.Events ? core.Events.next() : null;
    if (!ev) return null;
    const date = new Date(ev.date + 'T00:00:00');
    return { ev, date, label: core.Events.name(ev), days: core.Events.days(ev), chapters: ev.chapters };
  }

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

  function noticeHTML() {
    if (!inAppActive()) return '';
    return (
      '<div class="notice" data-inapp="1" role="status">' + ICON.info +
      '<span>In-app browser — progress stays here. Open in Safari or Chrome to keep it.</span>' +
      '<button type="button" data-act="labs-dismiss-notice" aria-label="Dismiss notice">' + ICON.close + '</button>' +
      '</div>'
    );
  }

  function hasAnyProgress() {
    const p = core.P();
    const qn = Object.keys(p.q || {}).filter(id => { const r = p.q[id]; return r && (r.r != null || r.k != null || r.f); }).length;
    const cn = Object.keys(p.cards || {}).length;
    const sn = Object.keys(p.seen || {}).length;
    const mn = Array.isArray(p.mocks) ? p.mocks.length : 0;
    return (qn + cn + sn + mn) > 0;
  }

  function courseCounts() {
    const secs = sectionsList();
    const m = marksObj();
    let seen = 0, solid = 0, checked = 0;
    secs.forEach(s => {
      if (m.seen(s.id)) seen++;
      if (m.checked(s.id)) checked++;
      if (m.solid(s.id)) solid++;
    });
    return { seen, solid, checked, total: secs.length };
  }

  function legendHTML() {
    return (
      '<div class="legend">' +
      '<span><span class="mk seen on" aria-hidden="true"></span>Seen</span>' +
      '<span><span class="mk checked on" aria-hidden="true">' + TICK + '</span>Checked</span>' +
      '<span><span class="mk solid on" aria-hidden="true">' + TICK + '</span>Solid</span>' +
      '<details><summary>What the marks mean</summary>' +
      '<p><b>Seen</b> — you tapped “Done reading”, or answered every check. <b>Checked</b> — every check has an answer. <b>Solid</b> — every check is right and every key idea is rated “Knew it”. The thin bar is separate: it counts how many of the section’s full bank of questions you have answered.</p>' +
      '</details>' +
      '</div>'
    );
  }

  function nextStep() {
    const u = core.U();
    const inPlan = s => (u.off || []).indexOf(s.ch) < 0;      /* chapters switched off never come up as the next step */
    const secs = sectionsList().filter(inPlan);
    const pq = core.P().q || {};
    const m = marksObj();
    /* the next event's chapters come first (when it has any) */
    const focus = core.Events ? core.Events.chapters() : null;
    const prefFocus = list => {
      if (!focus) return list;
      const f = list.filter(x => focus.indexOf(x.ch) >= 0);
      return f.length ? f : list;
    };

    /* 1. Resume: unfinished section referenced by U.resume */
    if (u.resume && u.resume.sec) {
      const rSec = findSection(u.resume.sec);
      if (rSec && inPlan(rSec) && !m.seen(rSec.id)) {
        let beatTitle = '';
        if (u.resume.beat) {
          const b = (rSec.beats || []).find(x => x.id === u.resume.beat);
          if (b && b.title) beatTitle = b.title;
        }
        return {
          rule: 'resume',
          status: 'In progress',
          sec: rSec,
          beatTitle,
          why: 'You opened this section but have not finished it. The next beat is waiting.',
          cta: 'Pick up where you stopped',
          act: 'labs-resume'
        };
      }
    }

    /* 2. First unread section */
    const unread = prefFocus(secs.filter(s => !m.seen(s.id)))[0];
    if (unread) {
      return {
        rule: 'unread',
        status: 'Start next section',
        sec: unread,
        why: 'It is the next ' + (unread._virtual ? 'chapter' : 'section') + ' you have not read. Reading first makes the questions easier.',
        cta: 'Open the section',
        act: 'labs-sec'
      };
    }

    /* 3. A shaky section (answered checks with wrong results) */
    const qm = qMap();
    let bestShakySec = null;
    let bestShakyCount = 0;
    const scanShaky = list => list.forEach(s => {
      const ids = qidsForSection(s);
      let wrong = 0;
      ids.forEach(id => {
        const ent = pq[id];
        const q = qm[id];
        if (!q || !isQInScope(q, u)) return;
        if (ent && ent.r != null && (ent.r === 0 || core.status(q) === 'shaky')) wrong++;
      });
      if (wrong > bestShakyCount) {
        bestShakyCount = wrong;
        bestShakySec = s;
      }
    });
    scanShaky(prefFocus(secs));
    if (!bestShakySec && prefFocus(secs).length !== secs.length) scanShaky(secs);
    if (bestShakySec) {
      return {
        rule: 'shaky',
        status: 'Weak spots',
        title: 'Clear ' + bestShakyCount + ' shaky question' + (bestShakyCount === 1 ? '' : 's'),
        meta: 'Practise · about ' + Math.max(3, Math.round(bestShakyCount * 0.7)) + ' min',
        sec: bestShakySec,
        why: 'These came back wrong. Start with them, then move to questions that are due and new.',
        cta: 'Review ' + secLabel(bestShakySec),
        act: 'labs-sec'
      };
    }

    /* 4. Due spaced review (core.todaySet) */
    const today = core.todaySet ? core.todaySet(10) : { d: 0 };
    if (today && today.d > 0) {
      return {
        rule: 'due',
        status: 'Due for review',
        title: 'Review ' + today.d + ' question' + (today.d === 1 ? '' : 's'),
        meta: 'Practise · about ' + Math.max(3, Math.round(today.d * 0.7)) + ' min',
        sec: null,
        why: 'You answered these correctly a few days ago. A short look keeps them fresh.',
        cta: 'Start the queue',
        tab: 'practice'
      };
    }

    /* 5. Exam close (within 7 days) */
    const ex = examInfo();
    if (ex && ex.days >= 0 && ex.days <= 7) {
      return {
        rule: 'exam',
        status: ex.label + ' is close',
        title: 'Sit a timed mock',
        meta: 'Timed questions · answers at the end',
        sec: null,
        why: 'The ' + ex.label.toLowerCase() + ' is ' + evWhen(ex.days) + (ex.chapters ? ', covering ' + ex.chapters.length + ' ' + chPl(ex.chapters.length) + '. The mock draws on those.' : ' — a timed set is the fastest check.'),
        cta: 'Start the mock',
        tab: 'mock'
      };
    }

    /* 6. Fallback when everything is clear */
    return {
      rule: 'clear',
      status: 'Keep it fresh',
      title: 'Open Formulas',
      meta: ((C().formulas && C().formulas.items && C().formulas.items.length) || 0) + ' formulas · ' + ((C().cards && C().cards.length) || 0) + ' key ideas',
      sec: null,
      why: 'Every section is seen and nothing is shaky. Running through the formulas and key ideas is the calm way to review.',
      cta: 'Open Formulas',
      sub: 'cram'
    };
  }

  function pickQuick5() {
    const qs = scopedQuestions('');
    if (!qs.length) return [];
    const pq = core.P().q || {};
    const today = core.todaySet ? core.todaySet(qs.length) : null;
    const dueIds = (today && today.d > 0)
      ? today.ids.slice(today.s + today.l, today.s + today.l + today.d)
      : [];
    const dueSet = Object.create(null);
    dueIds.forEach(id => { dueSet[id] = true; });
    const due = dueIds.slice();
    const shaky = [];
    const unseen = [];
    const rest = [];

    qs.forEach(q => {
      if (dueSet[q.id]) return;
      const ent = pq[q.id];
      const st = core.status(q);
      if (st === 'shaky' || (ent && ent.r === 0)) {
        shaky.push(q.id);
      } else if (!ent || ent.r == null) {
        unseen.push(q.id);
      } else {
        rest.push(q.id);
      }
    });

    const picked = [];
    const seen = Object.create(null);
    [due, shaky, unseen, rest].forEach(pool => {
      for (let i = 0; i < pool.length && picked.length < 5; i++) {
        if (!seen[pool[i]]) {
          seen[pool[i]] = true;
          picked.push(pool[i]);
        }
      }
    });
    return picked;
  }

  function ensureQuick5Selection(forceRefresh) {
    const inScope = new Set(scopedQuestions('').map(q => q.id));
    const valid = quick5.qids.filter(id => inScope.has(id));
    if (forceRefresh || !valid.length) {
      quick5.qids = pickQuick5();
      quick5.idx = 0;
    } else {
      quick5.qids = valid;
      if (quick5.idx > quick5.qids.length) quick5.idx = 0;
    }
  }

  function renderQuickPage() {
    ensureQuick5Selection(false);
    const total = quick5.qids.length;
    const pos = Math.max(0, Math.min(quick5.idx || 0, total));
    const q = pos < total ? findQuestion(quick5.qids[pos]) : null;
    const pq = core.P().q || {};
    let right = 0, wrong = 0;
    quick5.qids.forEach(id => {
      const a = pq[id];
      if (!a || a.r == null) return;
      if (a.r === 1) right++;
      else wrong++;
    });
    const pct = total ? Math.round((pos / total) * 100) : 0;
    return (
      '<div class="page pract-page view-anim"><div class="pract-wrap">' +
      '<header class="pract-head">' +
      '<div class="pt"><h1>Quick 5</h1><p>Five questions, one at a time. Answers feed your marks.</p></div>' +
      '<button type="button" class="btn" data-act="labs-quick-close">' + ICON.close + ' Close</button>' +
      '</header>' +
      '<div class="queuebar">' +
      '<span class="qpos">Question ' + Math.min(pos + 1, Math.max(1, total)) + ' of ' + total + '</span>' +
      '<span class="meter"><i style="width:' + pct + '%"></i></span>' +
      '<span class="qstat">' + right + ' right · ' + wrong + ' wrong</span>' +
      '</div>' +
      (q ? '<div class="qwrap">' + questionCardHTML(q, null, { pos: pos + 1, total, showDetails: true }) + '</div>' : '') +
      (q
        ? '<div class="practfoot">' +
          '<button type="button" class="btn" data-act="labs-q5-step" data-dir="-1"' + (pos <= 0 ? ' disabled' : '') + '>' + ICON.prev + ' Previous</button>' +
          '<span class="spacer"></span>' +
          '<button type="button" class="btn pri" data-act="labs-q5-step" data-dir="1">' + (pos + 1 >= total ? 'See result' : 'Next question') + ' ' + ICON.next + '</button>' +
          '</div>'
        : '<div class="queueend">' +
          '<h2>' + (right === total ? 'Five for five.' : right + ' of ' + total + ' right.') + '</h2>' +
          '<p>The answers are saved, so the shaky ones will come back in Weak spots.</p>' +
          '<div class="qestats">' +
          '<div class="qs"><span class="qn">' + right + '</span><span class="ql">right</span></div>' +
          '<div class="qs"><span class="qn">' + wrong + '</span><span class="ql">wrong</span></div>' +
          '<div class="qs"><span class="qn">' + Math.max(0, total - right - wrong) + '</span><span class="ql">skipped</span></div>' +
          '</div>' +
          '<div class="qeacts">' +
          '<button type="button" class="btn pri" data-act="labs-q5-fresh">Another 5</button>' +
          '<button type="button" class="btn" data-tab="practice">Open Practise</button>' +
          '<button type="button" class="btn" data-act="labs-quick-close">Home</button>' +
          '</div>' +
          '</div>') +
      '</div></div>'
    );
  }

  /* ---------- Course credits and the Revision Kit link (optional, DESIGN.md §10.8) ---------- */
  const KIT_URL = 'https://github.com/ananas-wonders/revision-kit';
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
  /* "Prof. X · notes with A, B & C" · "Prof. X" · "Notes by A & B" · '' — plain text, escape before use */
  function byline() {
    const c = creditsInfo();
    const names = c.people.map(p => p.name);
    const shown = names.length > 4 ? names.slice(0, 3).concat((names.length - 3) + ' others') : names;
    const list = shown.length > 1 ? shown.slice(0, -1).join(', ') + ' & ' + shown[shown.length - 1] : (shown[0] || '');
    if (c.lecturer) return c.lecturer.name + (list ? ' · notes with ' + list : '');
    return list ? 'Notes by ' + list : '';
  }
  function creditsListHTML() {
    const c = creditsInfo();
    const rows = (c.lecturer ? [c.lecturer] : []).concat(c.people);
    return (rows.length
      ? '<dl class="f-creds">' + rows.map(p => '<div><dt>' + core.esc(p.name) + '</dt>' + (p.role ? '<dd>' + core.esc(p.role) + '</dd>' : '') + '</div>').join('') + '</dl>'
      : '') + (c.note ? '<p class="f-fine">' + core.esc(c.note) + '</p>' : '');
  }
  const showKit = () => C().attribution !== false;
  const kitLink = cls => '<a class="' + cls + '" href="' + KIT_URL + '" target="_blank" rel="noopener">';

  /* An icon for the 4.3 screens: the shared registry plus size/tint classes */
  function ic(name, cls) {
    return core.ICO[name].replace('class="ph', 'class="f-i' + (cls ? ' ' + cls : '') + ' ph');
  }
  const pl = (n, w, ws) => n.toLocaleString('en-GB') + ' ' + (n === 1 ? w : (ws || w + 's'));
  const niceDate = d => d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
  function dayFrom(n) { const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + n); return d; }

  /* ---------- Pacing chart (Home and setup step 3) ----------
     One bar per day (per week past 45 days, per 30 days past a year), from zero; the dashed line is the daily goal. */
  const paceShell = '<p class="f-say"></p><div class="f-chart"><div class="f-plot" role="img"></div><div class="f-ends"></div><div class="f-keyl"></div></div>';
  function paceSay(p) {
    if (!p.left) return 'Every question in your plan is Solid.';
    if (p.D == null) return p.per + ' a day for ' + pl(p.need, 'day') + '.';
    if (p.late) return p.per + ' a day runs ' + pl(-p.spare, 'day') + ' past the exam. ' + p.enough + ' a day would get you there.';
    return p.per + ' a day for ' + pl(p.need, 'day') + ', then ' + (p.spare ? pl(p.spare, 'free day') : 'the exam') + '.';
  }
  function drawPace(el, p) {
    if (!el) return;
    const plot = el.querySelector('.f-plot');
    const span = Math.max(1, p.need, p.D || 0);
    const u = span > 365 ? 30 : (span > 45 ? 7 : 1);
    const unit = u === 30 ? 'month' : (u === 7 ? 'week' : 'day');
    const N = Math.min(60, Math.ceil(span / u));
    const cut = p.D == null ? -1 : Math.min(N, Math.max(1, Math.ceil(p.D / u)));
    const top = p.per * 1.18 * u;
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
      b.className = 'f-b' + (free ? ' f-free' : '') + (p.late && i >= cut ? ' f-over' : '') + (quiz && Math.floor(core.Events.days(quiz) / u) === i ? ' f-flagq' : '');
      b.style.setProperty('--h', free ? '14%' : Math.max(2, n / top * 100) + '%');
    });
    el.classList.toggle('f-late', p.late);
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

  /* ---------- Home: next step, today's pace, sections, one quiet line ---------- */
  function heroHTML(ns) {
    const sec = ns.sec;
    let attr;
    let title = core.esc(ns.title || '');
    let meta = ns.meta || '';
    if (sec) {
      title = core.esc(ns.title || sec.title);
      const checks = sec._virtual ? 0 : (sec.checks || []).length;
      const cards = (C().cards || []).filter(k => secCanon(k.sec) === sec.id).length;
      if (!meta) {
        meta = [secLabel(sec), ns.rule === 'resume' && ns.beatTitle ? 'you were at “' + ns.beatTitle + '”' : '', sec.minutes ? sec.minutes + ' min' : '',
          checks ? pl(checks, 'check') : '', cards ? pl(cards, 'card') : ''].filter(Boolean).join(' · ');
      }
      attr = 'data-act="' + core.esc(ns.act || 'labs-sec') + '" data-sec="' + core.esc(sec.id) + '"';
    } else {
      attr = ns.sub ? 'data-act="labs-exam-sub" data-sub="' + core.esc(ns.sub) + '"' : 'data-tab="' + core.esc(ns.tab || 'practice') + '"';
    }
    return (
      '<button type="button" class="nextcard f-hb" data-rule="' + core.esc(ns.rule) + '" ' + attr + '>' +
      '<span class="next-status">' + core.esc(ns.status) + '</span>' +
      '<span class="next-title">' + title + '</span>' +
      (meta ? '<span class="next-sub">' + ic(sec ? 'book-open-text' : 'target') + '<span>' + core.esc(meta) + '</span></span>' : '') +
      '<span class="next-why">' + core.esc(ns.why) + '</span>' +
      '<span class="next-cta">' + core.esc(ns.cta) + ic('arrow-right', 'f-arr') + '</span>' +
      '</button>'
    );
  }

  function homePaceHTML() {
    const t = core.Pace.today();
    const p = core.Pace.plan(t.tg.t);
    const mode = datesMode();
    const name = p.ev ? core.Events.name(p.ev) : '';
    const head = p.ev ? (p.D === 0 ? name + ' is today' : pl(p.D, 'day') + ' to ' + name) : (mode === 'past' ? 'Nothing coming up' : 'No exam date');
    const done = t.done >= t.tg.t;
    return (
      '<div class="f-exh"><h2>' + core.esc(head) + '</h2>' +
      '<button type="button" class="f-link" data-act="labs-plan-edit" data-step="3" data-from="home">' + (p.ev ? core.esc(niceDate(dayFrom(p.D))) : 'Set a date') + ic('pencil-simple') + '<span class="sr">Change exam dates and daily goal</span></button></div>' +
      (t.state === 'clear' && !t.done
        ? '<p class="f-tl1"><span>Every question in your plan is Solid.</span></p>'
        : '<div class="f-today"><p class="f-tl1"><b>' + t.done + ' of ' + t.tg.t + '</b><span>' + (done ? 'today, goal reached' : 'today') + '</span></p>' +
          '<div class="f-tb" style="--w:' + Math.min(100, t.done / t.tg.t * 100) + '%"></div></div>') +
      paceShell
    );
  }

  function homeSecsHTML() {
    const secs = sectionsList();
    const m = marksObj();
    const cnt = courseCounts();
    const off = core.U().off || [];
    const hasVirtual = secs.length > 0 && secs.every(s => !!s._virtual);
    const res = core.U().resume && core.U().resume.sec;
    let at = secs.findIndex(s => off.indexOf(s.ch) < 0 && !m.seen(s.id));
    if (at < 0) at = 0;
    const from = Math.max(0, Math.min(at - 1, secs.length - 5));
    const rows = secs.slice(from, from + 5).map((s, i) => {
      const out = off.indexOf(s.ch) >= 0;
      const st = m.solid(s.id) ? ['Solid', 'check-circle', 100] : m.checked(s.id) ? ['Checked', 'check-circle', 70] : m.seen(s.id) ? ['Seen', 'eye', 35]
        : out ? ['Not in plan', '', 0] : res === s.id ? ['In progress', 'book-open-text', 15] : from + i === at ? ['Next', 'arrow-right', 0] : ['', '', 0];
      return '<li><button type="button" class="f-sc' + (st[0] === 'Solid' ? ' f-solid' : '') + (st[0] === 'Next' || st[0] === 'In progress' ? ' f-now' : '') + '" data-act="labs-sec" data-sec="' + core.esc(s.id) + '">' +
        '<span class="f-tk" aria-hidden="true"><i style="width:' + st[2] + '%"></i></span><span class="mono">' + core.esc(secPrefix(s)) + '</span><span class="f-nm">' + core.esc(s.title) + '</span>' +
        '<span class="f-stt">' + (st[1] ? ic(st[1]) : '') + st[0] + '</span></button></li>';
    }).join('');
    return (
      '<div class="f-sh2"><h2>' + (hasVirtual ? 'Chapters' : 'Sections') + '</h2><p class="f-fine">' + cnt.seen + ' of ' + cnt.total + ' seen · ' + cnt.solid + ' solid</p>' +
      '<button type="button" class="f-link" data-act="labs-sections">See all' + ic('arrow-right') + '</button></div>' +
      tickrowHTML(secs, 0, true) +
      '<ol class="f-sec5">' + rows + '</ol>'
    );
  }

  const HOME_PARTS = [
    ['labs-next-host', () => heroHTML(nextStep())],
    ['hm-pace', homePaceHTML],
    ['hm-secs', homeSecsHTML]
  ];
  const homeLast = Object.create(null);

  function renderHome() {
    const by = byline();
    const part = i => (homeLast[HOME_PARTS[i][0]] = HOME_PARTS[i][1]());
    return (
      '<div class="page home f-scope view-anim"><div class="f-homew">' +
      '<h1 class="sr" id="hm-h1" tabindex="-1">' + core.esc((C().code || C().title || 'Course') + ' · Home') + '</h1>' +
      noticeHTML() +
      '<div id="instSlot"></div>' +
      '<div class="f-bento f-home1"><div class="f-tile f-slab f-hero">' +
      '<div id="labs-next-host">' + part(0) + '</div>' +
      '<button type="button" class="f-quick" data-act="labs-quick-start">' + ic('timer') + '<span><b>Quick 5</b> <span>five questions, no setup</span></span>' + ic('arrow-right', 'f-arr') + '</button>' +
      '</div>' +
      '<section class="f-tile f-pace f-compact" id="hm-pace" aria-label="Exam and today">' + part(1) + '</section></div>' +
      '<section class="f-secs2" id="hm-secs" aria-label="Sections">' + part(2) + '</section>' +
      (by || showKit()
        ? '<footer class="home-foot f-homef">' + (by ? '<p>' + core.esc(by) + '</p>' : '<span></span>') +
          (showKit() ? kitLink('f-kitl') + '<span>Built with Revision Kit</span>' + ic('arrow-right') + '</a>' : '') + '</footer>'
        : '') +
      '</div></div>'
    );
  }

  function drawHomePace() {
    const el = document.getElementById('hm-pace');
    if (el) drawPace(el, core.Pace.plan(core.dailyTarget().t));
  }

  /* Sync or another tab changed something while Home is open: swap only the parts that differ, keep keyboard focus */
  function patchHome() {
    const a = document.activeElement;
    HOME_PARTS.forEach(([id, make]) => {
      const el = document.getElementById(id);
      const html = make();
      if (!el || homeLast[id] === html) return;
      const inside = a && el.contains(a) ? Array.from(el.querySelectorAll('button')).indexOf(a) : -1;
      homeLast[id] = html;
      el.innerHTML = html;
      if (inside >= 0) { const b = el.querySelectorAll('button')[inside]; if (b) b.focus({ preventScroll: true }); }
    });
    drawHomePace();
    refreshSpine();
  }

  /* Called for changes that didn't come from the student. true = handled without a full redraw. */
  function softRefresh() {
    if (!enabled() || !hasSections() || activeView !== 'home' || sectionsMode) return false;
    if (quick5.open) refreshQuick5Status();
    else patchHome();
    return true;
  }

  function zeroSectionsHTML() {
    const cnt = courseCounts();
    const secs = sectionsList();
    const pq = core.P().q || {};
    const ps = core.P().seen || {};
    if (cnt.total && cnt.seen === cnt.total) {
      return (
        '<div class="zero allseen"><h2>Every section is seen.</h2>' +
        '<p>Now make them solid, or stop reading and start recalling. Formulas and a mock are both open.</p>' +
        '<div class="zacts">' +
        '<button type="button" class="btn pri" data-act="labs-exam-sub" data-sub="cram">' + ICON.sigma + ' Open Formulas</button>' +
        '<button type="button" class="btn" data-tab="mock">Sit a mock</button>' +
        '</div></div>'
      );
    }
    if (cnt.seen > 0 || cnt.checked > 0 || Object.keys(pq).length > 0 || Object.keys(ps).length > 0) return '';
    const first = secs[0];
    if (!first) return '';
    const unitWord = first._virtual ? 'chapter' : 'section';
    return (
      '<div class="zero"><h2>Nothing marked yet — that is the starting line.</h2>' +
      '<p>Read a ' + unitWord + ', answer its checks, and the first marks appear. You can also open any ' + unitWord + ' in the middle; nothing is locked.</p>' +
      '<div class="zacts">' +
      '<button type="button" class="btn pri" data-act="labs-sec" data-sec="' + core.esc(first.id) + '">' +
      core.esc(first._virtual ? 'Open Chapter ' + (first.sn || first.id) : 'Start ' + secLabel(first)) + ' ' + ICON.arrowR + '</button>' +
      '<button type="button" class="btn" data-act="labs-quick-start">Quick 5</button>' +
      '</div></div>'
    );
  }

  function sectionMapRowHTML(s, isClass) {
    const cov = coverageFromIds(qidsForSection(s));
    return (
      '<button type="button" class="srow' + (isClass ? ' from' : '') + '" data-act="labs-sec" data-sec="' + core.esc(s.id) + '"' + bankTitle(cov) + '>' +
      '<span class="srow-top">' +
      '<span class="snum">' + core.esc(secPrefix(s)) + '</span>' +
      '<span class="stitle">' + core.esc(s.title) + '</span>' +
      marksHTML(s) +
      '</span>' +
      '<span class="srow-bot' + (cov && cov.done ? '' : ' zero') + '" data-bankfor="' + core.esc(s.id) + '">' + bankLineHTML(cov) + '</span>' +
      '</button>'
    );
  }

  function renderSectionsPage() {
    const secs = sectionsList();
    const map = splitSectionsForMap();
    const cm = chMap();
    const hasVirtual = secs.length > 0 && secs.every(s => !!s._virtual);
    const unitWord = hasVirtual ? chPl(2) : 'sections';

    const chaptersHTML = map.byCh.map((grp, idx) => {
      if (hasVirtual) {
        return '<section class="chapter" id="ch-' + core.esc(grp.id) + '"><div class="slist">' +
          grp.items.map(s => sectionMapRowHTML(s, false)).join('') + '</div></section>';
      }
      const ch = cm[grp.id];
      const num = (ch && ch.n != null) ? String(ch.n).padStart(2, '0') : String(idx + 1).padStart(2, '0');
      const title = (ch && ch.title) || grp.label || grp.id;
      return (
        '<section class="chapter" id="ch-' + core.esc(grp.id) + '">' +
        '<header class="chaphead">' +
        '<span class="chn">' + core.esc(num) + '</span>' +
        '<h2>' + core.esc(title) + '</h2>' +
        '<span class="chstat">' + core.esc(chapterStatText(grp.items)) + '</span>' +
        (grp.intro ? '<p class="chintro">' + core.esc(grp.intro) + '</p>' : '') +
        (tickrowHTML(grp.items) ? '<span class="chtick">' + tickrowHTML(grp.items) + '</span>' : '') +
        '</header>' +
        '<div class="slist">' + grp.items.map(s => sectionMapRowHTML(s, false)).join('') + '</div>' +
        '</section>'
      );
    }).join('');

    const classHTML = map.classSecs.length
      ? '<section class="chapter band" id="ch-class" aria-label="Class notes">' +
        '<header class="chaphead">' +
        '<span class="chn">From class</span>' +
        '<h2>Class notes</h2>' +
        '<span class="chstat">' + core.esc(chapterStatText(map.classSecs)) + '</span>' +
        '</header>' +
        '<div class="slist">' + map.classSecs.map(s => sectionMapRowHTML(s, true)).join('') + '</div>' +
        '</section>'
      : '';

    return (
      '<div class="page sections-page view-anim"><div class="page-in">' +
      '<header class="page-head">' +
      '<h1>' + (hasVirtual ? 'Chapters' : 'Sections') + '</h1>' +
      '<p class="lede">' + secs.length + ' ' + unitWord + ' in course order. Marks show how far each one has come; the thin line under a title counts how many bank questions you have answered there.</p>' +
      '</header>' +
      '<div class="legend-row">' + legendHTML() + '</div>' +
      zeroSectionsHTML() +
      chaptersHTML +
      classHTML +
      '</div></div>'
    );
  }

  function switchSection(secId, opts) {
    const s = findSection(secId);
    if (!s) return;
    Object.keys(OPEN_MISTAKE).forEach(k => delete OPEN_MISTAKE[k]);
    sectionsMode = false;
    quick5.open = false;
    const u = core.U();
    u.labsStarted = true;
    u.notes = s.ch;
    u.tab = 'notes';
    pendingSecId = s.id;
    skipRestoreScroll = !(opts && opts.restoreResume);
    if (!opts || !opts.restoreResume) {
      u.resume = { view: 'section', sec: s.id, beat: null, y: 0 };
    }
    core.save();
    render();
    try { history.pushState({ tab: 'notes', hash: sectionUrlHash(s) }, '', sectionUrlHash(s)); } catch (e) {}
    if (!opts || !opts.restoreResume) window.scrollTo(0, 0);
    if (opts && opts.focus === 'spine') {
      const srow = document.querySelector('#spine .srow[data-sec="' + CSS.escape(s.id) + '"]');
      if (srow) srow.focus({ preventScroll: true });
    } else {
      const page = document.getElementById('section-page');
      if (page) page.focus({ preventScroll: true });
    }
    announce('Section ' + s.id + ': ' + s.title);
  }

  function openSectionsMap(opts) {
    sectionsMode = true;
    quick5.open = false;
    const u = core.U();
    u.labsStarted = true;
    u.tab = 'home';
    core.save();
    render();
    if (!opts || !opts.fromPop) {
      try { history.pushState({ tab: 'home', labsView: 'sections' }, '', '#sections'); } catch (e) {}
    }
    window.scrollTo(0, 0);
  }

  /* ---------- C4: Practise (three doors, section filter sheet, swipe & keys) ---------- */
  pract.linkedIdx = 0;
  pract.linkedAt = 0;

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

  function scopedQuestions(filter) {
    const u = core.U();
    return (C().questions || []).filter(q => isQInScope(q, u) && questionMatchesFilter(q, filter));
  }

  function groupKeyForQ(q) {
    const sid = secCanon(q.sec);
    if (sid && findSection(sid)) return 'sec:' + sid;
    return 'ch:' + (q.ch || '');
  }

  function practStateSig() {
    const u = core.U();
    const p = core.P();
    const pq = p.q || {};
    const qSig = Object.keys(pq).sort().map(id => {
      const x = pq[id] || {};
      return id + ':' + (x.r == null ? '-' : x.r) + ':' + (x.k == null ? '-' : x.k) + ':' + (x.g || 0) + ':' + (x.s || 0) + ':' + (x.t || 0);
    }).join(',');
    return [
      (u.off || []).slice().sort().join(','),
      (u.offT || []).slice().sort().join(','),
      (u.offS || []).slice().sort().join(','),
      u.back ? '1' : '0',
      (u.pr && u.pr.shuf) ? ('1:' + (u.prSeed || 1)) : '0',
      FKINDS.map(k => (practF()[k] ? k + '=' + Array.from(practF()[k]).sort().join(',') : '')).join(';'),
      p.sess || 0,
      qSig
    ].join('|');
  }

  function buildFilterEntries() {
    const u = core.U();
    const basePool = scopedQuestions('');
    const secs = sectionsList();
    const chs = C().chapters || [];
    const offCh = new Set(u.off || []);

    const secCounts = {};
    const unsecChCounts = {};
    basePool.forEach(q => {
      const sid = secCanon(q.sec);
      if (sid && findSection(sid)) {
        secCounts[sid] = (secCounts[sid] || 0) + 1;
      } else if (q.ch) {
        unsecChCounts[q.ch] = (unsecChCounts[q.ch] || 0) + 1;
      }
    });

    const groups = [];
    chs.forEach(ch => {
      if (offCh.has(ch.id)) return;
      const items = [];
      secs.filter(s => s.ch === ch.id).forEach(s => {
        const cnt = secCounts[s.id] || 0;
        if (cnt > 0) items.push({ key: 'sec:' + s.id, label: s.title, meta: s.id, count: cnt });
      });
      if (unsecChCounts[ch.id]) {
        items.push({ key: 'ch:' + ch.id, label: ch.title + ' (' + chPl(1) + ' checks)', meta: chAb() + ' ' + (ch.n || ''), count: unsecChCounts[ch.id] });
      }
      if (items.length) groups.push({ ch, items });
    });

    const knownCh = new Set(chs.map(c => c.id));
    const orphanSecs = secs.filter(s => !knownCh.has(s.ch) && !offCh.has(s.ch) && secCounts[s.id] > 0);
    if (orphanSecs.length) {
      groups.push({
        ch: { id: '_other', n: '', title: 'Other sections' },
        items: orphanSecs.map(s => ({ key: 'sec:' + s.id, label: s.title, meta: s.id, count: secCounts[s.id] }))
      });
    }

    return { total: basePool.length, groups };
  }

  /* ---- Practise filter bar state (Practise-local; never touches U.off / U.offT / U.offS) ---- */
  const FKINDS = ['secs', 'types', 'skills', 'diffs', 'srcs', 'st'];
  const FSTATUS = [['new', 'New'], ['shaky', 'Shaky'], ['likely', 'Likely'], ['solid', 'Solid'], ['flagged', 'Marked not sure']];

  function practF() {
    if (!pract.f) {
      pract.f = { secs: null, types: null, skills: null, diffs: null, srcs: null, st: null };
      const sv = core.U().prf;
      if (sv && typeof sv === 'object') FKINDS.forEach(k => { if (Array.isArray(sv[k]) && sv[k].length) pract.f[k] = new Set(sv[k]); });
    }
    return pract.f;
  }

  function practSave() {
    const o = {};
    FKINDS.forEach(k => { if (practF()[k]) o[k] = Array.from(practF()[k]); });
    core.U().prf = o;
    core.save();
  }

  function practHasFilter() {
    const f = practF();
    return FKINDS.some(k => !!f[k]);
  }

  function qIsFlagged(q) {
    const r = core.P().q && core.P().q[q.id];
    return !!(r && r.f);
  }

  function practMatch(q) {
    const f = practF();
    if (f.secs && !f.secs.has(groupKeyForQ(q))) return false;
    if (f.types && !f.types.has(q.type)) return false;
    if (f.skills && !f.skills.has(q.skill || '')) return false;
    if (f.diffs) {
      const d = +q.diff;
      if (!f.diffs.has(d && DIFF_LABEL[d] ? String(d) : '')) return false;
    }
    if (f.srcs && !f.srcs.has(q.origin || '')) return false;
    if (f.st) {
      const st = core.status(q);
      let ok = f.st.has(st);
      if (!ok && f.st.has('flagged') && qIsFlagged(q)) ok = true;
      if (!ok) return false;
    }
    return true;
  }

  /* One option list per dropdown: [{ id, label, short, items: [{ key, label, meta, count }] }] (a single unlabelled group for flat lists) */
  function practOptions(kind) {
    const base = scopedQuestions('');
    if (kind === 'secs') {
      return buildFilterEntries().groups.map(g => ({
        id: g.ch.id,
        label: (g.ch.n ? chAb() + ' ' + g.ch.n + ' · ' : '') + g.ch.title,
        short: g.ch.n ? chAb() + ' ' + g.ch.n : g.ch.title,
        items: g.items.map(it => ({ key: it.key, label: it.label, meta: it.key.startsWith('sec:') ? '§' + dispSec(it.key.slice(4)) : 'Ch', count: it.count }))
      }));
    }
    const counts = Object.create(null);
    const order = [];
    const bump = key => { if (!(key in counts)) { counts[key] = 0; order.push(key); } counts[key]++; };
    if (kind === 'types') {
      base.forEach(q => bump(q.type || 'mcq'));
      const rank = Object.keys(TYPES_LABEL);
      order.sort((a, b) => (rank.indexOf(a) < 0 ? 99 : rank.indexOf(a)) - (rank.indexOf(b) < 0 ? 99 : rank.indexOf(b)));
      return [{ id: '', label: '', items: order.map(k => ({ key: k, label: TYPES_LABEL[k] || k, meta: '', count: counts[k] })) }];
    }
    if (kind === 'skills') {
      if (!base.some(q => q.skill)) return [{ id: '', label: '', items: [] }];
      base.forEach(q => bump(q.skill || ''));
      order.sort((a, b) => {
        if (!a) return 1;
        if (!b) return -1;
        return a.localeCompare(b);
      });
      return [{ id: '', label: '', items: order.map(k => ({ key: k, label: k || 'Other', meta: '', count: counts[k] })) }];
    }
    if (kind === 'diffs') {
      if (!base.some(q => +q.diff && DIFF_LABEL[+q.diff])) return [{ id: '', label: '', items: [] }];
      base.forEach(q => {
        const d = +q.diff;
        bump(d && DIFF_LABEL[d] ? String(d) : '');
      });
      order.sort((a, b) => (parseInt(a, 10) || 99) - (parseInt(b, 10) || 99));
      return [{ id: '', label: '', items: order.map(k => ({ key: k, label: (k && DIFF_LABEL[+k]) || 'Other', meta: '', count: counts[k] })) }];
    }
    if (kind === 'srcs') {
      base.forEach(q => bump(q.origin || ''));
      const srcs = C().sources || [];
      return [{ id: '', label: '', items: order.map(k => {
        const src = srcs.find(x => x.id === k);
        return { key: k, label: k ? ((src && src.label) || k) : 'Other', meta: '', count: counts[k] };
      }) }];
    }
    const sc = Object.create(null);
    base.forEach(q => { const st = core.status(q); sc[st] = (sc[st] || 0) + 1; if (qIsFlagged(q)) sc.flagged = (sc.flagged || 0) + 1; });
    return [{ id: '', label: '', items: FSTATUS.map(([k, l]) => ({ key: k, label: l, meta: '', count: sc[k] || 0 })) }];
  }

  function practAllKeys(kind) {
    const out = [];
    practOptions(kind).forEach(g => g.items.forEach(it => out.push(it.key)));
    return out;
  }

  /* Deep links ('Practise this chapter') still set pract.filter; fold it into the section selection once. */
  function practAdoptLegacy() {
    const lf = pract.filter;
    if (!lf) return;
    pract.filter = '';
    const opts = practOptions('secs');
    let keys = [];
    if (lf.startsWith('ch:')) {
      const cid = lf.slice(3);
      opts.forEach(g => { if (g.id === cid) g.items.forEach(it => keys.push(it.key)); });
    } else {
      const want = lf.startsWith('sec:') ? lf : 'sec:' + secCanon(lf);
      opts.forEach(g => g.items.forEach(it => { if (it.key === want) keys.push(it.key); }));
    }
    const f = practF();
    f.secs = keys.length ? new Set(keys) : null;
    FKINDS.forEach(k => { if (k !== 'secs') f[k] = null; });
    practSave();
  }

  /* Drop selections that no longer exist (scope changed, section removed); a selection equal to "everything" is stored as null. */
  function practSanitize() {
    practAdoptLegacy();
    const f = practF();
    let changed = false;
    FKINDS.forEach(k => {
      if (!f[k]) return;
      const all = new Set(practAllKeys(k));
      const keep = new Set(Array.from(f[k]).filter(x => all.has(x)));
      const next = (keep.size === 0 || keep.size >= all.size) ? null : keep;
      if (next === null || next.size !== f[k].size) { f[k] = next; changed = true; }
    });
    if (changed) practSave();
  }

  function practFLabel(kind) {
    const f = practF();
    const sel = f[kind];
    const none = { secs: 'All sections', types: 'All types', skills: 'All skills', diffs: 'All levels', srcs: 'All sources', st: 'Any status' }[kind];
    if (!sel) return none;
    const opts = practOptions(kind);
    const flat = [];
    opts.forEach(g => g.items.forEach(it => { if (sel.has(it.key)) flat.push({ it, g }); }));
    const n = flat.length;
    if (kind === 'secs') {
      if (n === 1) return flat[0].it.label;
      const gids = Array.from(new Set(flat.map(x => x.g.id)));
      if (gids.length === 1) return flat[0].g.short + ' · ' + n + ' sections';
      return n + ' sections';
    }
    if (n === 1) return flat[0].it.label;
    return n + ' ' + { types: 'types', skills: 'skills', diffs: 'levels', srcs: 'sources', st: 'statuses' }[kind];
  }

  function fddHTML(kind) {
    const on = !!practF()[kind];
    return (
      '<div class="fdd" data-kind="' + kind + '">' +
      '<button type="button" class="fbtn' + (on ? ' on' : '') + '" data-act="labs-f-open" data-kind="' + kind + '" aria-haspopup="dialog" aria-expanded="false">' +
      '<span class="fl">' + core.esc(practFLabel(kind)) + '</span>' + ICON.chev + '</button>' +
      '</div>'
    );
  }

  function fbarHTML() {
    const kinds = FKINDS.filter(k => practAllKeys(k).length >= 2);
    return (
      '<div class="fbar" id="labs-fbar" role="group" aria-label="Filter the questions">' +
      '<span class="fbar-ic" aria-hidden="true">' + ICON.filter + '</span>' +
      kinds.map(fddHTML).join('') +
      '<button type="button" class="linkbtn fclear" data-act="labs-clear-filter"' + (practHasFilter() ? '' : ' hidden') + '>Clear filters</button>' +
      '</div>'
    );
  }

  /* ---- Filter popover (anchored on desktop, bottom sheet on phones) ---- */
  let fpop = null; /* { kind, draft:Set } while a popover is open */

  function fpopHTML(kind) {
    const opts = practOptions(kind);
    const title = { secs: 'Sections', types: 'Question types', skills: 'Skills', diffs: 'Difficulty', srcs: 'Sources', st: 'Status' }[kind];
    const totalOpts = opts.reduce((n, g) => n + g.items.length, 0);
    const grouped = opts.some(g => g.label);
    const body = opts.map(g => {
      const gSel = g.items.filter(it => fpop.draft.has(it.key)).length;
      return (
        '<div class="fgroup" data-gid="' + core.esc(g.id) + '">' +
        (g.label
          ? '<label class="fgrp"><input type="checkbox" data-act="labs-f-group" data-gid="' + core.esc(g.id) + '"' + (gSel === g.items.length ? ' checked' : '') + '>' +
            '<span class="fgt">' + core.esc(g.label) + '</span><span class="fn">' + gSel + '/' + g.items.length + '</span></label>'
          : '') +
        g.items.map(it => (
          '<label class="fitm" data-s="' + core.esc((it.label + ' ' + it.meta + ' ' + g.label).toLowerCase()) + '">' +
          '<input type="checkbox" data-act="labs-f-item" data-key="' + core.esc(it.key) + '" data-gid="' + core.esc(g.id) + '"' + (fpop.draft.has(it.key) ? ' checked' : '') + '>' +
          (it.meta ? '<span class="fs">' + core.esc(it.meta) + '</span>' : '') +
          '<span class="ft">' + core.esc(it.label) + '</span><span class="fc">' + it.count + '</span></label>'
        )).join('') +
        '</div>'
      );
    }).join('');
    return (
      '<div class="fpop-scrim" data-act="labs-f-done"></div>' +
      '<div class="fpop' + (grouped ? ' grouped' : '') + '" role="dialog" aria-modal="true" aria-label="' + core.esc(title) + ' filter" data-kind="' + kind + '" tabindex="-1">' +
      '<div class="sheetgrab" aria-hidden="true"></div>' +
      '<div class="fpop-h"><b>' + core.esc(title) + '</b><button type="button" class="iconbtn" data-act="labs-f-done" aria-label="Close">' + ICON.close + '</button></div>' +
      (totalOpts > 8
        ? '<div class="fpop-search"><input type="search" class="input" data-act="labs-f-search" placeholder="Search ' + core.esc(title.toLowerCase()) + '" aria-label="Search ' + core.esc(title.toLowerCase()) + '" autocomplete="off"></div>'
        : '') +
      '<div class="fpop-tools"><button type="button" class="linkbtn" data-act="labs-f-all">Select all</button><button type="button" class="linkbtn" data-act="labs-f-none">Clear</button></div>' +
      '<div class="fpop-list" role="group" aria-label="' + core.esc(title) + '">' + body + '<p class="fpop-none" hidden>No match.</p></div>' +
      '<div class="fpop-foot"><span class="fpop-count" aria-live="polite"></span><button type="button" class="btn pri sm" data-act="labs-f-done">Done</button></div>' +
      '</div>'
    );
  }

  function fpopSyncCount() {
    const pop = document.querySelector('.fpop');
    if (!pop || !fpop) return;
    const all = practAllKeys(fpop.kind);
    const n = fpop.draft.size;
    const c = pop.querySelector('.fpop-count');
    if (c) c.textContent = n === 0 ? 'None ticked · showing all' : n + ' of ' + all.length + ' selected';
    pop.querySelectorAll('.fgroup').forEach(g => {
      const items = g.querySelectorAll('input[data-act="labs-f-item"]');
      const on = Array.prototype.filter.call(items, i => i.checked).length;
      const gc = g.querySelector('input[data-act="labs-f-group"]');
      if (gc) {
        gc.checked = on === items.length && items.length > 0;
        gc.indeterminate = on > 0 && on < items.length;
        const fn = g.querySelector('.fn');
        if (fn) fn.textContent = on + '/' + items.length;
      }
    });
  }

  function fpopOpen(kind) {
    fpopClose(true);
    const host = document.querySelector('.fdd[data-kind="' + kind + '"]');
    if (!host) return;
    const cur = practF()[kind];
    fpop = { kind, draft: new Set(cur ? Array.from(cur) : practAllKeys(kind)) };
    /* The popover lives on <body> so no scroll container or transformed ancestor can clip or re-anchor it. */
    document.body.insertAdjacentHTML('beforeend', '<div class="fpop-layer" data-kind="' + kind + '">' + fpopHTML(kind) + '</div>');
    const btn = host.querySelector('.fbtn');
    if (btn) btn.setAttribute('aria-expanded', 'true');
    document.body.classList.add('fpop-open');
    fpopSyncCount();
    const phone = window.matchMedia('(max-width:699px)').matches;
    const layer = document.querySelector('.fpop-layer');
    if (!phone && btn && layer) {
      const r = btn.getBoundingClientRect();
      const w = Math.min(352, window.innerWidth - 16);
      layer.style.left = Math.max(8, Math.min(r.left, window.innerWidth - w - 8)) + window.scrollX + 'px';
      layer.style.top = (r.bottom + 6 + window.scrollY) + 'px';
    }
    const pop = document.querySelector('.fpop');
    if (pop) {
      core.modal.enter(pop, btn || document.activeElement);
      const inp = pop.querySelector('.fpop-search input');
      (phone || !inp ? pop : inp).focus({ preventScroll: true });
    }
  }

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

  /* Apply the popover's ticks to the queue straight away (live), leaving the popover open. */
  function fpopApply() {
    if (!fpop) return;
    const all = practAllKeys(fpop.kind);
    practF()[fpop.kind] = (fpop.draft.size === 0 || fpop.draft.size >= all.length) ? null : new Set(fpop.draft);
    practSave();
    practRefreshLive();
    fpopSyncCount();
  }

  function practRefreshLive() {
    pract.idx = { continue: 0, weak: 0, mistakes: 0 };
    ensurePract(true, false);
    const dh = document.getElementById('labs-doors-host');
    if (dh) dh.innerHTML = practiseDoorsHTML() + '<p class="doorwhy">' + core.esc(doorExplanation(pract.door)) + '</p>';
    const drh = document.getElementById('labs-drills-host');
    if (drh) drh.innerHTML = practiseDrillsHTML();
    const mh = document.getElementById('labs-pract-main');
    if (mh) {
      mh.innerHTML = practMainHTML();
      if (core.Figs && core.Figs.decorate) core.Figs.decorate(mh);
    }
    FKINDS.forEach(k => {
      const b = document.querySelector('.fdd[data-kind="' + k + '"] .fbtn');
      if (!b) return;
      b.classList.toggle('on', !!practF()[k]);
      const l = b.querySelector('.fl');
      if (l) l.textContent = practFLabel(k);
    });
    const cl = document.querySelector('.fclear');
    if (cl) cl.hidden = !practHasFilter();
    refreshSpine();
  }

  function seededRand(seed) {
    let s = (seed >>> 0) || 1;
    return () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  function seededShuffle(arr, seed) {
    const out = arr.slice();
    const rnd = seededRand(seed);
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(rnd() * (i + 1));
      const tmp = out[i];
      out[i] = out[j];
      out[j] = tmp;
    }
    return out;
  }

  function buildQueuesData() {
    const u = core.U();
    const p = core.P();
    const pq = p.q || {};
    const allQ = C().questions || [];
    const basePool = scopedQuestions('');
    const pool = practHasFilter() ? basePool.filter(practMatch) : basePool;

    /* Section/chapter accuracy across active base pool so weakest-new stays consistent */
    const grpStats = {};
    basePool.forEach(q => {
      const k = groupKeyForQ(q);
      if (!grpStats[k]) grpStats[k] = { n: 0, c: 0 };
      const r = pq[q.id];
      if (r && r.n) {
        grpStats[k].n += r.n;
        grpStats[k].c += r.c || 0;
      }
    });
    const grpAcc = k => {
      const g = grpStats[k];
      return g && g.n ? (g.c / g.n) : null;
    };

    const grpOrder = {};
    let ord = 0;
    sectionsList().forEach(s => { grpOrder['sec:' + s.id] = ord++; });
    (C().chapters || []).forEach(ch => { grpOrder['ch:' + ch.id] = ord++; });

    const qIdx = {};
    allQ.forEach((q, i) => { qIdx[q.id] = i; });
    const qRec = q => pq[q.id] || {};
    const sess = p.sess || 1;

    /* Spaced-review due IDs from canonical core.todaySet */
    const dueOrder = {};
    const dueSet = new Set();
    if (core.todaySet && allQ.length) {
      const td = core.todaySet(Math.max(1, allQ.length));
      if (td && Array.isArray(td.ids)) {
        const dueIds = td.ids.slice((td.s || 0) + (td.l || 0), (td.s || 0) + (td.l || 0) + (td.d || 0));
        dueIds.forEach((id, i) => {
          dueSet.add(id);
          dueOrder[id] = i;
        });
      }
    }

    const reasons = {};
    const contSeen = new Set();

    const shaky = pool.filter(q => core.status(q) === 'shaky').sort((a, b) => {
      const ra = qRec(a);
      const rb = qRec(b);
      return ((ra.k || 0) - (rb.k || 0)) || ((ra.t || 0) - (rb.t || 0)) || ((qIdx[a.id] || 0) - (qIdx[b.id] || 0));
    });
    shaky.forEach(q => { contSeen.add(q.id); reasons[q.id] = 'Shaky'; });

    const likely = pool.filter(q => core.status(q) === 'likely' && !contSeen.has(q.id)).sort((a, b) => {
      const ra = qRec(a);
      const rb = qRec(b);
      const sameA = ra.s === sess ? 1 : 0;
      const sameB = rb.s === sess ? 1 : 0;
      return (sameA - sameB) || ((ra.t || 0) - (rb.t || 0)) || ((qIdx[a.id] || 0) - (qIdx[b.id] || 0));
    });
    likely.forEach(q => { contSeen.add(q.id); reasons[q.id] = 'Likely'; });

    const due = pool.filter(q => dueSet.has(q.id) && !contSeen.has(q.id)).sort((a, b) => {
      return (dueOrder[a.id] - dueOrder[b.id]) || ((qIdx[a.id] || 0) - (qIdx[b.id] || 0));
    });
    due.forEach(q => { contSeen.add(q.id); reasons[q.id] = 'Due'; });

    const fresh = pool.filter(q => core.status(q) === 'new' && !contSeen.has(q.id)).sort((a, b) => {
      const ga = groupKeyForQ(a);
      const gb = groupKeyForQ(b);
      const aa = grpAcc(ga);
      const ab = grpAcc(gb);
      const sa = aa == null ? 2 : aa;
      const sb = ab == null ? 2 : ab;
      if (sa !== sb) return sa - sb;
      const oa = grpOrder[ga] != null ? grpOrder[ga] : 9999;
      const ob = grpOrder[gb] != null ? grpOrder[gb] : 9999;
      return (oa - ob) || ((qIdx[a.id] || 0) - (qIdx[b.id] || 0));
    });
    fresh.forEach(q => { contSeen.add(q.id); reasons[q.id] = 'Weakest new'; });

    const shufPr = !!(u.pr && u.pr.shuf);
    const seed = u.prSeed || 1;
    const orderArr = (arr, salt) => (shufPr ? seededShuffle(arr, seed + salt) : arr);

    const continueIds = orderArr(shaky, 11).concat(orderArr(likely, 23), orderArr(due, 37), orderArr(fresh, 53)).map(q => q.id);

    const evFocus = core.Events ? core.Events.chapters() : null;
    const weakSorted = pool.filter(q => {
      const st = core.status(q);
      const r = qRec(q);
      if (st === 'shaky') return true;
      if (r.r != null && r.r < 1) return true;
      if ((r.n || 0) > (r.c || 0) && st !== 'solid') return true;
      return false;
    }).sort((a, b) => {
      const fa = evFocus && evFocus.indexOf(a.ch) >= 0 ? 0 : 1;
      const fb = evFocus && evFocus.indexOf(b.ch) >= 0 ? 0 : 1;
      if (fa !== fb) return fa - fb;
      const sa = core.status(a) === 'shaky' ? 0 : 1;
      const sb = core.status(b) === 'shaky' ? 0 : 1;
      if (sa !== sb) return sa - sb;
      const ra = qRec(a);
      const rb = qRec(b);
      const la = ra.r === 0 ? 0 : 1;
      const lb = rb.r === 0 ? 0 : 1;
      return (la - lb) || ((rb.t || 0) - (ra.t || 0)) || ((qIdx[a.id] || 0) - (qIdx[b.id] || 0));
    });
    const weakIds = orderArr(weakSorted, 71).map(q => q.id);

    /* Mistakes door: wrong last time, or marked "Not sure" (the review flag; older Flag marks live here too) */
    const mistakeSorted = pool.filter(q => {
      const r = qRec(q);
      return r && (r.r === 0 || r.f);
    }).sort((a, b) => {
      return ((qRec(b).t || 0) - (qRec(a).t || 0)) || ((qIdx[a.id] || 0) - (qIdx[b.id] || 0));
    });
    const mistakeIds = orderArr(mistakeSorted, 89).map(q => q.id);

    return {
      queues: { continue: continueIds, weak: weakIds, mistakes: mistakeIds },
      reasons,
      hasScopeLimits: !!((u.off && u.off.length) || (u.offT && u.offT.length) || (u.offS && u.offS.length))
    };
  }

  function ensurePract(forceRebuild, preserveActiveDoor) {
    practSanitize();
    const sig = practStateSig();
    if (!forceRebuild && pract.knownSig === sig) return;
    const built = buildQueuesData();
    if (preserveActiveDoor && pract.knownSig !== null) {
      const curDoor = pract.door;
      ['continue', 'weak', 'mistakes'].forEach(d => {
        if (d !== curDoor) pract.queues[d] = built.queues[d];
      });
    } else {
      pract.queues = built.queues;
      pract.idx = { continue: 0, weak: 0, mistakes: 0 };
    }
    pract.reasons = built.reasons;
    pract.knownSig = sig;
  }

  function practDoorReason(q, door) {
    if (!q) return '';
    if (door === 'mistakes') {
      const r = core.P().q && core.P().q[q.id];
      return r && r.r !== 0 && r.f ? 'Not sure' : 'Wrong last time';
    }
    if (door === 'weak') return core.status(q) === 'shaky' ? 'Shaky' : 'Missed recently';
    return pract.reasons[q.id] || '';
  }

  function practLinkedSet() {
    const u = core.U();
    const s = u.pr && u.pr.set;
    if (!s || !Array.isArray(s.ids) || !s.ids.length) return null;
    const valid = s.ids.filter(id => !!findQuestion(id));
    if (!valid.length) return null;
    const tok = s.at || ((s.label || 'Linked') + ':' + valid.join(','));
    if (pract.linkedAt !== tok) {
      pract.linkedIdx = 0;
      pract.linkedAt = tok;
    }
    if (pract.linkedIdx >= valid.length) pract.linkedIdx = Math.max(0, valid.length - 1);
    return { label: s.label || 'Linked question', ids: valid };
  }

  function practiseStatsHTML(qids) {
    const pq = core.P().q || {};
    let answered = 0;
    let wrong = 0;
    qids.forEach(id => {
      const r = pq[id];
      if (r && r.r != null) { answered += 1; if (!r.r) wrong += 1; }
    });
    return answered + ' answered · ' + wrong + ' wrong';
  }

  function practiseDoorsHTML() {
    const d = pract.door;
    const qs = pract.queues;
    const doors = [
      { id: 'continue', label: 'Continue', meta: 'Shaky first, then due', ic: ICON.play, count: qs.continue.length },
      { id: 'weak', label: 'Weak spots', meta: 'Wrong, guessed, due', ic: ICON.target, count: qs.weak.length },
      { id: 'mistakes', label: 'Mistakes', meta: 'Wrong or not sure', ic: ICON.warn, count: qs.mistakes.length }
    ];
    return (
      '<div class="doors" role="group" aria-label="Practise queues">' +
      doors.map(it => {
        const on = d === it.id;
        return (
          '<button type="button" class="door" aria-pressed="' + (on ? 'true' : 'false') + '"' +
          ' data-act="labs-door" data-door="' + it.id + '">' +
          '<span class="dt">' + it.ic + core.esc(it.label) + '</span>' +
          '<span class="dn">' + it.count.toLocaleString('en-GB') + '</span>' +
          '<span class="dm">' + core.esc(it.meta) + '</span>' +
          '</button>'
        );
      }).join('') +
      '</div>'
    );
  }

  function doorExplanation(door) {
    if (door === 'weak') return 'Wrong answers first, then ones you guessed, then answers that are a few days old.';
    if (door === 'mistakes') return 'Answers that were wrong last time, and anything you marked Not sure.';
    return 'The queue runs shaky first, then likely, due, and new questions from your weakest sections.';
  }

  function queueEmptyHTML(door) {
    const hasFilter = practHasFilter();
    const what = door === 'weak' ? 'weak spots' : door === 'mistakes' ? 'mistakes' : 'questions';
    const body = hasFilter
      ? 'Try clearing the filters, or widen the selection.'
      : 'That is a good place to be. Try another door, or read a section you have not seen.';
    return (
      '<div class="pract-empty">' +
      '<h2>No ' + what + (hasFilter ? ' with these filters.' : ' right now.') + '</h2>' +
      '<p>' + core.esc(body) + '</p>' +
      '<div class="peacts">' +
      (hasFilter ? '<button type="button" class="btn" data-act="labs-clear-filter">Clear filters</button>' : '') +
      '<button type="button" class="btn pri" data-act="labs-door" data-door="continue">Continue queue</button>' +
      '<button type="button" class="btn" data-act="labs-quick-start">Quick 5</button>' +
      '</div>' +
      '</div>'
    );
  }

  function queueEndHTML(door, qids) {
    const pq = core.P().q || {};
    let right = 0;
    let totalAnswered = 0;
    qids.forEach(id => {
      const r = pq[id];
      if (r && r.r != null) {
        totalAnswered += 1;
        if (r.r === 1) right += 1;
      }
    });
    return (
      '<div class="queueend">' +
      '<h2>That is the end of this door.</h2>' +
      '<p>' + (door === 'mistakes'
        ? 'You reached the end of your mistakes queue (' + right + ' of ' + totalAnswered + ' answered right).'
        : 'Nothing left in this queue (' + right + ' of ' + totalAnswered + ' answered right). Build another one when ready, or switch doors.') + '</p>' +
      '<div class="qeacts">' +
      '<button type="button" class="btn pri" data-act="labs-rebuild-queue">Build another queue</button>' +
      '<button type="button" class="btn" data-act="labs-door" data-door="' + (door === 'mistakes' ? 'weak' : 'mistakes') + '">Try ' + (door === 'mistakes' ? 'Weak spots' : 'Mistakes') + '</button>' +
      '<button type="button" class="btn" data-tab="home">Home</button>' +
      '</div>' +
      '</div>'
    );
  }

  function practiseFootHTML(idx, total) {
    const atEnd = idx >= total;
    return (
      '<div class="practfoot">' +
      '<button type="button" class="btn" data-act="labs-prev-q"' + (idx <= 0 ? ' disabled' : '') + '>' + ICON.prev + ' Previous</button>' +
      '<span class="spacer"></span>' +
      '<span class="qmsg" style="margin:0">Use ← → or N</span>' +
      '<button type="button" class="btn pri" data-act="labs-next-q"' + (atEnd ? ' disabled' : '') + '>' +
      (idx + 1 >= total ? 'Finish pass' : 'Next question') + ' ' + ICON.next +
      '</button>' +
      '</div>'
    );
  }

  function renderSingleQuestion(linked) {
    const idx = pract.linkedIdx;
    const qid = linked.ids[idx];
    const q = findQuestion(qid);
    const total = linked.ids.length;
    const sec = q && q.sec ? findSection(q.sec) : null;
    const cardOpts = total === 1
      ? { single: true, showDetails: true }
      : { pos: idx + 1, total, reasonLabel: linked.label, showDetails: true };
    return (
      '<div class="page pract-page view-anim"><div class="pract-wrap">' +
      '<header class="pract-head"><div class="pt"><h1>Practise · ' + core.esc(linked.label) + '</h1><p>Answer it, then go back to the queue. The answer still feeds your marks.</p></div></header>' +
      '<div class="queuebar">' +
      '<span class="qpos">' + core.esc(sec ? secLabel(sec) : 'Question') + '</span>' +
      '<span class="meter"><i style="width:' + Math.round(((idx + 1) / Math.max(1, total)) * 100) + '%"></i></span>' +
      '<span class="qstat">' + (total === 1 ? 'Single question' : (idx + 1) + ' of ' + total) + '</span>' +
      '<button type="button" class="qfilter" data-act="labs-back-pract">' + ICON.arrowL + 'Back to Practise</button>' +
      '</div>' +
      '<div class="qwrap" id="labs-pract-qwrap" data-qid="' + core.esc(qid) + '">' +
      questionCardHTML(q, null, cardOpts) +
      '</div>' +
      (total > 1 ? practiseFootHTML(idx, total) :
        '<div class="practfoot"><button type="button" class="btn" data-act="labs-sections">Sections</button><span class="spacer"></span>' +
        (sec ? '<button type="button" class="btn" data-act="labs-open-sec" data-sec="' + core.esc(sec.id) + '"' + (q.beat ? ' data-beat="' + core.esc(q.beat) + '"' : '') + '>Open ' + core.esc(secLabel(sec)) + '</button>' : '') +
        '<button type="button" class="btn pri" data-act="labs-back-pract">Practise ' + ICON.arrowR + '</button></div>') +
      '</div></div>'
    );
  }

  /* Queue bar + stage: the part of Practise that changes when a filter does. */
  function practMainHTML() {
    const u = core.U();
    const door = pract.door;
    const qids = pract.queues[door] || [];
    let idx = pract.idx[door] || 0;
    if (idx < 0) idx = 0;
    if (idx > qids.length) idx = qids.length;
    pract.idx[door] = idx;

    const hasScopeLimits = !!((u.off && u.off.length) || (u.offT && u.offT.length) || (u.offS && u.offS.length));
    const curId = idx < qids.length ? qids[idx] : null;
    const curQ = curId ? findQuestion(curId) : null;
    const pct = qids.length ? Math.round((idx / qids.length) * 100) : 0;

    let stageHTML = '';
    if (!qids.length) {
      stageHTML = queueEmptyHTML(door);
    } else if (!curQ || idx >= qids.length) {
      stageHTML = queueEndHTML(door, qids);
    } else {
      const swipeCls = !reducedMotion() && pract.swipeDir
        ? (pract.swipeDir > 0 ? ' is-enter-next' : ' is-enter-prev')
        : '';
      pract.swipeDir = 0;
      stageHTML =
        '<div class="qwrap' + swipeCls + '" id="labs-pract-qwrap" data-qid="' + core.esc(curQ.id) + '" data-reason="' + core.esc(practDoorReason(curQ, door)) + '">' +
        questionCardHTML(curQ, null, {
          pos: idx + 1,
          total: qids.length,
          showDetails: true
        }) +
        '</div>' +
        practiseFootHTML(idx, qids.length);
    }

    const posText = qids.length
      ? (idx < qids.length ? ('Question ' + (idx + 1) + ' of ' + qids.length) : (qids.length + ' of ' + qids.length + ' done'))
      : 'No questions';

    return (
      (qids.length
        ? '<div class="queuebar">' +
          '<span class="qpos" id="labs-qpos">' + core.esc(posText) + '</span>' +
          '<span class="meter"><i style="width:' + pct + '%"></i></span>' +
          '<span class="qstat" id="labs-qstat">' + core.esc(practiseStatsHTML(qids)) + '</span>' +
          '</div>'
        : '') +
      (hasScopeLimits ? '<p class="doorwhy scopenote">Respecting your scope settings (Settings → Scope).</p>' : '') +
      stageHTML
    );
  }

  function methodChoiceInfo() {
    const pool = scopedQuestions('').filter(q => /method choice/i.test(String(q.skill || '')));
    if (!pool.length) return null;
    const skills = Array.from(new Set(pool.map(q => q.skill).filter(Boolean)));
    const label = skills.find(s => /^method choice$/i.test(s)) || skills[0];
    return { pool, skills, label };
  }

  function isMethodDrillActive(mc) {
    if (!mc) return false;
    const sel = practF().skills;
    return !!(sel && sel.size === mc.skills.length && mc.skills.every(s => sel.has(s)));
  }

  function practiseDrillsHTML() {
    const mc = methodChoiceInfo();
    if (!mc) return '';
    const on = isMethodDrillActive(mc);
    return (
      '<div class="pract-drills" role="group" aria-label="Skill drills">' +
      '<button type="button" class="chip" data-act="labs-method-drill" aria-pressed="' + (on ? 'true' : 'false') + '">' +
      ICON.target + '<span>Which method?</span><span class="n">' + mc.pool.length + '</span></button>' +
      '</div>'
    );
  }

  function renderPractisePage() {
    const linked = practLinkedSet();
    if (linked) return renderSingleQuestion(linked);

    ensurePract(false, false);
    const mc = methodChoiceInfo();
    return (
      '<div class="page pract-page view-anim"><div class="pract-wrap">' +
      '<div class="pract-back">' + subviewBack('labs-exam-back', 'Practise') + '</div>' +
      '<header class="pract-head"><div class="pt"><h1>Practice questions</h1><p>Pick a queue, narrow it if you like, and answer one question at a time.</p></div></header>' +
      '<div id="labs-doors-host">' + practiseDoorsHTML() + '<p class="doorwhy">' + core.esc(doorExplanation(pract.door)) + '</p></div>' +
      (mc ? '<div id="labs-drills-host">' + practiseDrillsHTML() + '</div>' : '') +
      fbarHTML() +
      '<div id="labs-pract-main">' + practMainHTML() + '</div>' +
      '</div></div>'
    );
  }

  function refreshPractiseAfterAnswer() {
    const keepActive = !practLinkedSet() && pract.knownSig !== null;
    ensurePract(true, keepActive);
    const view = document.getElementById('view');
    if (view) {
      const doorsHost = view.querySelector('.doors');
      if (doorsHost) doorsHost.outerHTML = practiseDoorsHTML();
      const qstat = document.getElementById('labs-qstat');
      if (qstat) qstat.textContent = practiseStatsHTML(pract.queues[pract.door] || []);
    }
    refreshSpine();
  }

  function stepPractise(delta) {
    const linked = practLinkedSet();
    if (linked) {
      const nIdx = pract.linkedIdx + delta;
      if (nIdx < 0 || nIdx >= linked.ids.length) return;
      pract.linkedIdx = nIdx;
      pract.swipeDir = delta;
      render();
      return;
    }
    const qids = pract.queues[pract.door] || [];
    if (!qids.length) return;
    const cur = pract.idx[pract.door] || 0;
    const next = cur + delta;
    if (next < 0 || next > qids.length) return;
    pract.idx[pract.door] = next;
    pract.swipeDir = delta;
    render();
    if (next < qids.length) {
      announce('Question ' + (next + 1) + ' of ' + qids.length);
    } else {
      announce('End of pass');
    }
  }

  function initPractiseSwipe() {
    const view = document.getElementById('view');
    if (!view || swipeBoundEl === view) return;
    swipeBoundEl = view;
    let tStart = null;
    view.addEventListener('touchstart', e => {
      if (!enabled() || !hasSections() || activeView !== 'practice') return;
      if (window.innerWidth > 1023 || e.touches.length !== 1) { tStart = null; return; }
      const tgt = e.target;
      if (tgt && tgt.closest && tgt.closest('figure, table, .scrollx, .tscroll, .fig-scroll, .vw-stage, .vw-card, .ov, input, textarea, select')) {
        tStart = null;
        return;
      }
      const qwrap = document.getElementById('labs-pract-qwrap');
      if (!qwrap || !qwrap.contains(tgt)) { tStart = null; return; }
      tStart = { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now() };
    }, { passive: true });
    view.addEventListener('touchend', e => {
      if (!tStart || activeView !== 'practice') { tStart = null; return; }
      const ch = e.changedTouches && e.changedTouches[0];
      const st = tStart;
      tStart = null;
      if (!ch) return;
      const dx = ch.clientX - st.x;
      const dy = ch.clientY - st.y;
      if (Math.abs(dx) < 56 || Math.abs(dy) > 48 || Math.abs(dx) < Math.abs(dy) * 1.35) return;
      if (dx < 0) stepPractise(1);
      else stepPractise(-1);
    }, { passive: true });
  }

  /* ---------- C5: Exam hub, Mock runner/results, Cram sheet, Past papers, Frameworks, Essay ---------- */
  function fmtT(sec) {
    const n = Math.max(0, Math.round(sec || 0));
    const m = Math.floor(n / 60);
    const s = n % 60;
    return m + ':' + (s < 10 ? '0' : '') + s;
  }

  function fmtDate(ms) {
    try {
      return new Date(ms).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
    } catch (e) {
      return '';
    }
  }

  function fmtScore(x) {
    const v = Number(x) || 0;
    return Number.isInteger(v) ? String(v) : v.toFixed(1);
  }

  function fmtPct(num, den) {
    return den ? Math.round((num / den) * 100) : 0;
  }

  function isWrittenType(t) {
    return t === 'short' || t === 'essay';
  }

  function isDupQ(q) {
    return !!(q && q.dup && findQuestion(q.dup));
  }

  function activeChapters() {
    const u = core.U();
    const off = new Set(u.off || []);
    return (C().chapters || []).filter(c => !off.has(c.id));
  }

  function getPapers() {
    const p = C().papers;
    const arr = Array.isArray(p) ? p : (p && Array.isArray(p.items) ? p.items : []);
    return arr.filter(x => x && x.id && Array.isArray(x.qs) && x.qs.some(id => !!findQuestion(id)));
  }

  function getFrameworks() {
    const f = C().frameworks;
    const arr = Array.isArray(f) ? f : (f && Array.isArray(f.items) ? f.items : []);
    return arr.filter(x => x && x.id);
  }

  function getFormulas() {
    const f = C().formulas;
    const raw = f && !Array.isArray(f) ? f : {};
    const items = (Array.isArray(f) ? f : (raw.items || [])).filter(Boolean);
    const syms = Array.isArray(raw.symbols) ? raw.symbols : [];
    const groups = Array.isArray(raw.groups) ? raw.groups : [];
    return { raw, items, syms, groups };
  }

  function getEssay() {
    const ess = C().essay || null;
    if (!ess) return { ess: null, prompts: [], parts: [], ok: false };
    const prompts = Array.isArray(ess.prompts) ? ess.prompts : [];
    const allParts = [
      ['prompts', 'Prompts (' + prompts.length + ')', prompts.length],
      ['drill', 'Quick drill', prompts.length],
      ['blueprint', 'Blueprint', ess.blueprint && ess.blueprint.length],
      ['verbs', 'Verbs', ess.verbs && ess.verbs.length],
      ['mistakes', 'Mistakes', ess.mistakes && ess.mistakes.length],
      ['routine', 'Routine', (ess.routine && ess.routine.length) || (ess.rubric && ess.rubric.length)]
    ];
    const parts = allParts.filter(x => !!x[2]).map(x => ({ id: x[0], label: x[1] }));
    return { ess, prompts, parts, ok: parts.length > 0 };
  }

  function getAllTraps() {
    if (trapsCache) return trapsCache;
    const out = [];
    const seenTxt = new Set();
    const secs = sectionsList();
    const notesObj = C().notes || {};

    secs.forEach(sec => {
      const html = (sec._virtual ? notesObj[sec.ch] : notesObj[sec.id]) || '';
      if (!html) return;
      const tmp = document.createElement('div');
      tmp.innerHTML = html;
      extractTraps(Array.from(tmp.childNodes)).forEach(th => {
        const plain = core.strip(th).toLowerCase();
        if (!plain || seenTxt.has(plain)) return;
        seenTxt.add(plain);
        out.push({ ch: sec.ch, secId: sec.id, secTitle: sec.title, html: th, src: sec.title });
      });
    });

    getFormulas().items.forEach(f => {
      if (!f || !f.trap) return;
      const plain = core.strip(f.trap).toLowerCase();
      if (!plain || seenTxt.has(plain)) return;
      seenTxt.add(plain);
      const sec = f.sec ? findSection(f.sec) : null;
      const ch = f.ch || (sec && sec.ch) || null;
      out.push({ ch, secId: sec ? sec.id : null, secTitle: sec ? sec.title : '', html: f.trap, src: f.name || 'Formula trap' });
    });

    trapsCache = out;
    return out;
  }

  function hasCramContent() {
    const f = getFormulas();
    const cards = C().cards || [];
    return f.items.length > 0 || f.syms.length > 0 || cards.length > 0 || getAllTraps().length > 0;
  }

  function weakChapterSet() {
    const pq = core.P().q || {};
    const weak = new Set();
    const byCh = Object.create(null);
    (C().questions || []).forEach(q => {
      if (!q || !q.ch) return;
      if (!byCh[q.ch]) byCh[q.ch] = { done: 0, score: 0, missed: 0, shaky: 0 };
      const st = pq[q.id];
      if (st && st.r != null) {
        byCh[q.ch].done++;
        byCh[q.ch].score += st.r || 0;
        if (st.r < 1) byCh[q.ch].missed++;
      }
      if (core.status(q) === 'shaky') byCh[q.ch].shaky++;
    });
    Object.keys(byCh).forEach(chId => {
      const s = byCh[chId];
      if (s.shaky > 0 || (s.done > 0 && (fmtPct(s.score, s.done) < 70 || s.missed > 0))) {
        weak.add(chId);
      }
    });
    return weak;
  }

  function mockOptionsHTML() {
    const cfg = core.Mock.cfg();
    const pool = core.Mock.pool(cfg);
    const allCount = pool.length;
    const isPreset = cfg.n === 'all' || [10, 20, 30, 50].indexOf(+cfg.n) >= 0;
    const showCustomN = mockCustN || !isPreset;
    const nVal = cfg.n === 'all' ? allCount : Math.max(1, Math.min(allCount || (+cfg.n || 1), +cfg.n || 20));
    const sample = pool.slice(0, nVal);
    const estMin = core.Mock.autoMinutes(sample.length ? sample : pool.slice(0, 1));
    const hasWritten = (C().questions || []).some(q => isWrittenType(q.type));
    const fullPoolWithDups = core.Mock.pool(Object.assign({}, cfg, { skipDup: false, ch: activeChapters().map(c => c.id), written: true }));
    const dupCount = fullPoolWithDups.filter(isDupQ).length;
    const chList = activeChapters().filter(c => (C().questions || []).some(q => q.ch === c.id));

    return (
      '<div class="exam-setup mk-form">' +
      (chList.length
        ? '<div class="form-row"><span class="lbl">Chapters</span><div class="chips">' +
          chList.map(c => {
            const on = cfg.ch.indexOf(c.id) >= 0;
            return '<button type="button" class="chip" data-act="labs-mk-ch" data-ch="' + core.esc(c.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
              core.esc((c.n ? c.n + ' · ' : '') + (c.short || c.title)) + '</button>';
          }).join('') +
          '</div></div>'
        : '') +
      '<div class="form-row"><span class="lbl">Questions</span><div class="exam-row-inline"><div class="seg">' +
      [10, 20, 30, 50, 'all', 'custom'].map(v => {
        const active = v === 'custom' ? showCustomN : (!showCustomN && String(cfg.n) === String(v));
        const lbl = v === 'all' ? ('All (' + allCount.toLocaleString('en-GB') + ')') : (v === 'custom' ? 'Custom' : String(v));
        return '<button type="button" data-act="labs-mk-n" data-v="' + v + '" aria-pressed="' + (active ? 'true' : 'false') + '">' + core.esc(lbl) + '</button>';
      }).join('') +
      '</div>' +
      (showCustomN
        ? '<input class="input exam-custom-num" type="number" min="1" max="' + Math.max(1, allCount) + '" data-act="labs-mk-n-custom" value="' + Math.max(1, +cfg.n || Math.min(5, Math.max(1, allCount))) + '" aria-label="Custom question count">'
        : '') +
      '</div></div>' +
      '<div class="form-row"><span class="lbl">Time limit</span><div class="exam-row-inline"><div class="seg">' +
      [['auto', 'Suggested (~' + estMin + ' min)'], ['custom', 'Custom'], ['none', 'Untimed']].map(pair => (
        '<button type="button" data-act="labs-mk-time" data-v="' + pair[0] + '" aria-pressed="' + (cfg.time === pair[0] ? 'true' : 'false') + '">' + core.esc(pair[1]) + '</button>'
      )).join('') +
      '</div>' +
      (cfg.time === 'custom'
        ? '<label class="exam-min-lbl"><input class="input exam-custom-num" type="number" min="1" max="600" data-act="labs-mk-min" value="' + (cfg.minutes || 30) + '" aria-label="Minutes"><span>min</span></label>'
        : '') +
      '</div></div>' +
      (hasWritten
        ? '<div class="form-row"><span class="lbl">Written answers</span><div class="seg">' +
          '<button type="button" data-act="labs-mk-w" data-v="0" aria-pressed="' + (!cfg.written ? 'true' : 'false') + '">Leave out</button>' +
          '<button type="button" data-act="labs-mk-w" data-v="1" aria-pressed="' + (cfg.written ? 'true' : 'false') + '">Include (you mark them)</button>' +
          '</div></div>'
        : '') +
      (dupCount
        ? '<div class="setrow mkdup' + (cfg.skipDup ? '' : ' off') + '">' +
          '<div class="grow"><div class="st">Skip duplicate questions</div>' +
          '<div class="sd">' + dupCount + ' ' + (dupCount === 1 ? 'question repeats' : 'questions repeat') + ' another one. They stay in Practise either way.</div></div>' +
          '<button type="button" class="tgl" data-act="labs-mk-dup" aria-pressed="' + (cfg.skipDup ? 'true' : 'false') + '" aria-label="Skip duplicate questions"><span></span></button>' +
          '</div>'
        : '') +
      '</div>'
    );
  }

  /* Options open where the user tapped: a bottom sheet on phones, an inline expansion on wider screens. */
  function isPhoneW() { return window.matchMedia('(max-width:699px)').matches; }
  function mkOptSheet() { return document.getElementById('ovMkOpt'); }
  function mkOptSheetOpen() { const o = mkOptSheet(); return !!(o && o.classList.contains('on')); }

  function mockSheetHTML() {
    const cfg = core.Mock.cfg();
    const pool = core.Mock.pool(cfg);
    return (
      '<div class="sheetgrab" aria-hidden="true"></div>' +
      '<div class="sheet-h"><div class="sh"><h2>Mock options</h2></div>' +
      '<button type="button" class="iconbtn" data-act="close" aria-label="Close">' + ICON.close + '</button></div>' +
      '<div class="sheet-body">' + mockOptionsHTML() + '</div>' +
      '<div class="sheet-foot"><button type="button" class="btn pri" data-act="labs-mk-start"' + (pool.length ? '' : ' disabled') + '>Start the mock ' + ICON.arrowR + '</button></div>'
    );
  }

  function openMockSheet() {
    let ov = mkOptSheet();
    if (!ov) {
      const grid = document.getElementById('ovMkGrid');
      ov = document.createElement('div');
      ov.className = 'ov';
      ov.id = 'ovMkOpt';
      ov.innerHTML = '<div class="bd" data-act="close"></div><div class="panel sheetp" role="dialog" aria-label="Mock options" id="mkOptBody"></div>';
      (grid && grid.parentNode ? grid.parentNode : document.body).appendChild(ov);
    }
    document.getElementById('mkOptBody').innerHTML = mockSheetHTML();
    core.openOv('ovMkOpt');
  }

  /* Re-render the page (meta line, Start) and refresh whichever options surface is open. */
  function mockOptsChanged() {
    const body = document.getElementById('mkOptBody');
    const keep = body ? body.scrollTop : 0;
    render();
    const b2 = document.getElementById('mkOptBody');
    if (b2 && mkOptSheetOpen()) {
      b2.innerHTML = mockSheetHTML();
      b2.scrollTop = keep;
    }
  }

  function mockMeta() {
    const mcfg = core.Mock.cfg();
    const mpool = core.Mock.pool(mcfg);
    const n = mcfg.n === 'all' ? mpool.length : Math.max(1, Math.min(mpool.length || (+mcfg.n || 1), +mcfg.n || 20));
    const min = mcfg.time === 'none' ? null : (mcfg.time === 'custom' ? (mcfg.minutes || 30) : core.Mock.autoMinutes(mpool.slice(0, n).length ? mpool.slice(0, n) : mpool.slice(0, 1)));
    return { n, min, text: (min ? min + ' min · ' : 'Untimed · ') + n.toLocaleString('en-GB') + ' questions' };
  }

  /* update the mock card's heading + meta line in place (keeps focus in a number input) */
  function refreshMockMeta() {
    const door = document.querySelector('.examdoor:has([data-act="labs-mk-start"])');
    if (!door) return;
    const mm = mockMeta();
    const h = door.querySelector('h2');
    if (h) h.textContent = mm.n.toLocaleString('en-GB') + '-question mock';
    const m = door.querySelector('.edm .mono');
    if (m) m.textContent = mm.text;
  }

  function examDoorsHTML() {
    const cramOk = hasCramContent();
    const papers = getPapers();
    const frameworks = getFrameworks();
    const essay = getEssay();
    const cards = C().cards || [];
    const form = getFormulas();
    const traps = getAllTraps();

    const doors = [];
    {
      const pqN = (C().questions || []).length;
      doors.push(
        '<div class="examdoor pq-door">' +
        '<h2>' + ICON.play + 'Practice questions</h2>' +
        '<p>Answer one question at a time from a queue that puts your shaky and weakest ' + chPl(2) + ' first. Filter by ' + chPl(1) + ', section or type.</p>' +
        '<div class="edf"><span class="mono">' + pqN.toLocaleString('en-GB') + (pqN === 1 ? ' question' : ' questions') + '</span>' +
        '<button type="button" class="btn pri" data-tab="practice">Start practising ' + ICON.arrowR + '</button></div>' +
        '</div>'
      );
    }
    {
      const mpool = core.Mock.pool(core.Mock.cfg());
      const mm = mockMeta(), mN = mm.n, mMin = mm.min;
      const lastM = (core.P().mocks || []).slice().reverse().map(raw => core.Mock.clean(raw)).filter(Boolean)[0];
      const inlineOpen = mockOptsOpen && !isPhoneW();
      doors.push(
        '<div class="examdoor' + (inlineOpen ? ' mk-open' : '') + '">' +
        '<h2>' + ICON.exam + mN.toLocaleString('en-GB') + '-question mock</h2>' +
        '<p>' + (mMin ? 'A timed paper' : 'An untimed paper') + ' across your selected ' + chPl(2) + (mMin ? ', ' + mMin + ' minutes' : '') + ', answers at the end. Wrong answers go back into Practice questions.</p>' +
        '<div class="edm"><span class="mono">' + mm.text + '</span>' +
        (lastM ? '<span class="lastscore">Last: ' + core.esc(lastM.score) + '/' + core.esc(lastM.n) + '</span>' : '') + '</div>' +
        '<div class="edf">' +
        '<button type="button" class="btn pri" data-act="labs-mk-start"' + (mpool.length ? '' : ' disabled') + '>Start the mock ' + ICON.arrowR + '</button>' +
        '<button type="button" class="iconbtn mk-opts" data-act="labs-mk-opts" aria-label="Mock options" title="Mock options" aria-expanded="' + (inlineOpen ? 'true' : 'false') + '"' + (isPhoneW() ? ' aria-haspopup="dialog"' : '') + '>' + ICON.cog + '</button></div>' +
        (inlineOpen ? mockOptionsHTML() : '') +
        '</div>'
      );
    }
    if (cramOk) {
      const bits = [];
      if (form.items.length) bits.push(form.items.length + (form.items.length === 1 ? ' formula' : ' formulas'));
      if (cards.length) bits.push(cards.length + (cards.length === 1 ? ' idea' : ' ideas'));
      if (traps.length) bits.push(traps.length + (traps.length === 1 ? ' trap' : ' traps'));
      doors.push(
        '<div class="examdoor">' +
        '<h2>' + ICON.sigma + 'Formulas</h2>' +
        '<p>Every formula, key idea and trap in one place, with a symbols list. Filter by ' + chPl(1) + ' or by the ' + chPl(2) + ' you are weakest in.</p>' +
        '<div class="edf"><span class="mono">' + core.esc(bits.join(' · ') || 'Quick review') + '</span>' +
        '<button type="button" class="btn" data-act="labs-exam-sub" data-sub="cram">Open ' + ICON.arrowR + '</button></div>' +
        '</div>'
      );
    }
    if (papers.length) {
      const donePapers = papers.filter(p => p.qs.every(id => qAnswered(id))).length;
      doors.push(
        '<div class="examdoor">' +
        '<h2>' + ICON.papers + core.esc(papersLabel()) + '</h2>' +
        '<p>' + secIntro(C().papers, 'Exam-style papers and timed runs with section traceability.') + '</p>' +
        '<div class="edf"><span class="mono">' + papers.length + (papers.length === 1 ? ' paper' : ' papers') + (donePapers ? ' · ' + donePapers + ' done' : '') + '</span>' +
        '<button type="button" class="btn" data-act="labs-exam-sub" data-sub="papers">Open ' + ICON.arrowR + '</button></div>' +
        '</div>'
      );
    }
    if (essay.ok) {
      const pq = core.P().q || {};
      const marked = essay.prompts.filter(pr => pq['es:' + pr.id] && pq['es:' + pr.id].r != null).length;
      doors.push(
        '<div class="examdoor">' +
        '<h2>' + ICON.note + core.esc((essay.ess && essay.ess.label) || 'Essay drill') + '</h2>' +
        '<p>' + secIntro(essay.ess, 'Structured prompts, command verbs, blueprints, and self-marking.') + '</p>' +
        '<div class="edf"><span class="mono">' + essay.prompts.length + (essay.prompts.length === 1 ? ' prompt' : ' prompts') + (marked ? ' · ' + marked + ' marked' : '') + '</span>' +
        '<button type="button" class="btn" data-act="labs-exam-sub" data-sub="essay">Open ' + ICON.arrowR + '</button></div>' +
        '</div>'
      );
    }
    if (frameworks.length) {
      const fwLabel = frameworksLabel();
      doors.push(
        '<div class="examdoor">' +
        '<h2>' + ICON.grid + core.esc(fwLabel) + '</h2>' +
        '<p>' + secIntro(C().frameworks, 'Decision rules, comparison tables, and structured revision cues.') + '</p>' +
        '<div class="edf"><span class="mono">' + frameworks.length + ' ' + core.esc(fwLabel.toLowerCase()) + ' with cues</span>' +
        '<button type="button" class="btn" data-act="labs-exam-sub" data-sub="frameworks">Open ' + ICON.arrowR + '</button></div>' +
        '</div>'
      );
    }
    {
      const mc = methodChoiceInfo();
      if (mc) {
        doors.push(
          '<div class="examdoor">' +
          '<h2>' + ICON.target + 'Which method?</h2>' +
          '<p>Spot which test, rule or formula fits a prompt before calculating — rapid exam-technique drill.</p>' +
          '<div class="edf"><span class="mono">' + mc.pool.length + (mc.pool.length === 1 ? ' question' : ' questions') + '</span>' +
          '<button type="button" class="btn" data-act="labs-exam-method">Practise ' + ICON.arrowR + '</button></div>' +
          '</div>'
        );
      }
    }
    if (!doors.length) return '';
    return '<div class="exam-grid">' + doors.join('') + '</div>';
  }

  function examHistoryHTML() {
    const mocks = (core.P().mocks || []).slice().reverse().slice(0, 10).map(raw => core.Mock.clean(raw)).filter(Boolean);
    if (!mocks.length) return '';
    return (
      '<section class="exam-history">' +
      '<h2>Past attempts</h2>' +
      '<div class="mocklist">' +
      mocks.map(m => {
        const cls = m.pct >= 70 ? 'good' : (m.pct >= 50 ? 'warn' : 'bad');
        return (
          '<div class="mockhist-row">' +
          '<span class="mono muted">' + core.esc(fmtDate(m.at0 || m.at)) + '</span>' +
          '<span class="pill ' + cls + '">' + core.esc(m.pct) + '%</span>' +
          '<span>' + core.esc(m.score) + ' / ' + core.esc(m.n) + '</span>' +
          (m.label ? '<span class="muted">' + core.esc(m.label) + '</span>' : '') +
          '<span class="muted">· ' + core.esc(fmtT(m.secs)) + '</span>' +
          '</div>'
        );
      }).join('') +
      '</div>' +
      '</section>'
    );
  }

  function capFirst(t) { t = String(t || ''); return t.charAt(0).toUpperCase() + t.slice(1); }

  function examDateLineHTML() {
    const mode = datesMode();
    if (mode === 'off' || mode === 'past') return '';
    if (mode === 'empty') {
      return '<button type="button" class="exam-date" data-act="settings" data-sub="exam">' + ICON.calendar + 'Add exam date</button>';
    }
    const ex = examInfo();
    let dtStr = '';
    try { dtStr = ex.date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }); } catch (e) {}
    const full = ex.label + (dtStr ? ' · ' + dtStr : '') + ' · ' + evWhen(ex.days) +
      (ex.chapters ? ' · ' + ex.chapters.length + ' ' + chPl(ex.chapters.length) : '');
    return '<button type="button" class="exam-date" data-act="settings" data-sub="exam" title="Edit exam dates in Settings">' +
      ICON.calendar + core.esc(full) + ' · Edit</button>';
  }

  function renderExamPage() {
    const ex = examInfo();
    const headTitle = ex
      ? ('Practise · ' + capFirst(ex.label) + ' ' + evWhen(ex.days))
      : 'Practise';
    return (
      '<div class="page exam-page view-anim"><div class="page-in" style="max-width:900px">' +
      '<header class="exam-head">' +
      '<h1>' + core.esc(headTitle) + '</h1>' +
      '<p class="ehl">Answer questions, sit a timed mock, or open the papers, methods and formulas. Everything draws on the sections you have been reading.</p>' +
      examDateLineHTML() +
      '</header>' +
      examDoorsHTML() +
      '<p class="examnote">The mock draws on your selected chapters. Use Options to change the question count, time limit and written answers.</p>' +
      examHistoryHTML() +
      '<div id="instSlot"></div>' +
      '</div></div>'
    );
  }

  /* ---------- Mock runner & results ---------- */
  function activeMock() {
    const m = core.U().mock;
    return m && Array.isArray(m.ids) && m.ids.length ? m : null;
  }

  function mockQuestions(m) {
    if (!m || !Array.isArray(m.ids)) return [];
    return m.ids.map(id => findQuestion(id)).filter(Boolean);
  }

  function updateMockChrome() {
    const m = activeMock();
    if (!m || m.done) return;
    const qs = mockQuestions(m);
    const ans = qs.filter(q => core.answered(q, m.resp[q.id])).length;
    const prog = document.getElementById('labs-mk-ans');
    if (prog) prog.innerHTML = (mockIdx + 1) + ' / ' + qs.length + '<span class="mansw"> · ' + ans + ' answered</span>';
    const pctDone = qs.length ? Math.round((ans / qs.length) * 100) : 0;
    const fill = document.getElementById('labs-mk-fill');
    if (fill) fill.style.width = pctDone + '%';
  }

  function startMockTimer() {
    clearMockTimer();
    const m = activeMock();
    if (!m || m.done) return;
    mockTimer = setInterval(() => {
      const cur = activeMock();
      if (!cur || cur.done || activeView !== 'mock') {
        clearMockTimer();
        return;
      }
      if (cur.pauseAt) return;
      const el = document.getElementById('labs-mk-timer');
      if (cur.dur) {
        const left = core.Mock.left();
        if (el) {
          el.textContent = fmtT(left);
          el.classList.toggle('warn', left <= 60);
        }
        if (left <= 0) {
          clearMockTimer();
          core.Mock.finish(true);
          render();
        }
      } else if (el) {
        el.textContent = fmtT((core.now() - cur.start) / 1000);
      }
    }, 500);
  }

  function stepMock(delta) {
    const m = activeMock();
    if (!m || m.done) return;
    const qs = mockQuestions(m);
    const next = Math.max(0, Math.min(qs.length - 1, mockIdx + delta));
    if (next === mockIdx) return;
    mockIdx = next;
    render();
    window.scrollTo({ top: 0, behavior: reducedMotion() ? 'auto' : 'smooth' });
  }

  function openMockGrid() {
    const m = activeMock();
    const body = document.getElementById('mkGridBody');
    if (!m || !body) return;
    const qs = mockQuestions(m);
    const ansCount = qs.filter(q => core.answered(q, m.resp[q.id])).length;
    const flgCount = qs.filter(q => m.flags && m.flags[q.id]).length;
    body.innerHTML =
      '<div class="sheetgrab" aria-hidden="true"></div>' +
      '<div class="sheet-h"><div class="sh"><h2>Questions</h2></div>' +
      '<button type="button" class="iconbtn" data-act="close" aria-label="Close">' + ICON.close + '</button></div>' +
      '<div class="sheet-body">' +
      '<div class="grid-nav">' +
      qs.map((q, i) => {
        const ans = core.answered(q, m.resp[q.id]);
        const flg = !!(m.flags && m.flags[q.id]);
        const cls = (i === mockIdx ? ' cur' : '') + (ans ? ' ans' : '') + (flg ? ' flg' : '');
        return '<button type="button" class="' + cls.trim() + '" data-act="labs-mk-jump" data-i="' + i + '">' + (i + 1) + '</button>';
      }).join('') +
      '</div>' +
      '<p class="note">' + ansCount + ' of ' + qs.length + ' answered' + (flgCount ? ' · ' + flgCount + ' flagged' : '') + '</p>' +
      '</div>';
    core.openOv('ovMkGrid');
  }

  function regradeMock() {
    const m = activeMock();
    if (!m || !m.done) return;
    const qs = mockQuestions(m);
    qs.forEach(q => {
      if (!isWrittenType(q.type) && core.answered(q, m.resp[q.id])) {
        const r = core.grade(q, m.resp[q.id]);
        core.record(q, m.resp[q.id], r, !!(m.guess && m.guess[q.id]));
      }
    });
    core.Mock.log();
    const res = core.Mock.score(m, qs);
    core.toast(res.pending > 0
      ? ('Regraded — ' + fmtScore(res.score) + ' / ' + res.graded + ' graded (' + res.gradedPct + '%)')
      : ('Regraded — ' + fmtScore(res.score) + ' / ' + qs.length + ' (' + res.pct + '%)'));
    render();
  }

  function mockSectionBreakdown(m, qs) {
    const buckets = Object.create(null);
    qs.forEach(q => {
      const sid = q.sec ? secCanon(q.sec) : '';
      const sec = sid ? findSection(sid) : null;
      const key = sec ? ('sec:' + sec.id) : ('ch:' + (q.ch || 'other'));
      if (!buckets[key]) {
        const chObj = chMap()[q.ch];
        buckets[key] = {
          key,
          sec,
          chId: q.ch || null,
          label: sec ? sec.title : ((chObj && (chObj.short || chObj.title)) || q.ch || 'General') + ' (unsectioned)',
          sub: sec && chObj ? (chObj.short || chObj.title) : '',
          qs: []
        };
      }
      buckets[key].qs.push(q);
    });

    const ordered = [];
    const used = new Set();
    sectionsList().forEach(s => {
      const k = 'sec:' + s.id;
      if (buckets[k]) { ordered.push(buckets[k]); used.add(k); }
    });
    Object.keys(buckets).forEach(k => { if (!used.has(k)) ordered.push(buckets[k]); });
    return ordered;
  }

  function mockResultsHTML(m, qs) {
    const res = core.Mock.score(m, qs);
    const breakdown = mockSectionBreakdown(m, qs);
    const dispPct = res.pending > 0 ? res.gradedPct : res.pct;
    const ringCls = dispPct >= 70 ? '' : (dispPct >= 50 ? ' warn' : ' bad');
    const flaggedN = qs.filter(q => m.flags && m.flags[q.id]).length;
    /* One outcome per question, so Right + Partly + Wrong + Unmarked + Skipped always add up to the paper. */
    const outcome = q => {
      if (!core.answered(q, m.resp[q.id])) return 'skip';
      const r = core.grade(q, m.resp[q.id]);
      if (isWrittenType(q.type) && r == null) return 'pend';
      return r === 1 ? 'ok' : (r === 0.5 ? 'part' : 'no');
    };
    const pend = qs.filter(q => outcome(q) === 'pend');
    const tally = { ok: 0, part: 0, no: 0, skip: 0, pend: 0 };
    qs.forEach(q => { tally[outcome(q)]++; });
    const wrongN = tally.no + tally.part;
    const skipN = tally.skip;
    const pendN = tally.pend;
    if (mockResFilter === 'pend' && !pendN) mockResFilter = 'all';

    const filtered = qs.map((q, idx) => ({ q, idx })).filter(item => {
      if (mockResFilter === 'flagged') return !!(m.flags && m.flags[item.q.id]);
      if (mockResFilter === 'wrong') { const o = outcome(item.q); return o === 'no' || o === 'part'; }
      if (mockResFilter === 'pend') return outcome(item.q) === 'pend';
      if (mockResFilter === 'skipped') return outcome(item.q) === 'skip';
      return true;
    });

    return (
      '<div class="page mock-page view-anim"><div class="page-in" style="max-width:900px">' +
      '<section class="mkres">' +
      '<div class="ring' + ringCls + '" style="--p:' + dispPct + '">' +
      '<div><b>' + dispPct + '%</b><span>' + (res.pending > 0 ? fmtScore(res.score) + ' / ' + res.graded + ' graded' : fmtScore(res.score) + ' / ' + qs.length) + '</span></div>' +
      (res.pending === 0 && dispPct >= 80 ? '<i class="seal draw" aria-label="Distinction">' + TICK + '</i>' : '') +
      '</div>' +
      '<div class="resulthead" style="margin:0;flex:1;min-width:14rem"><div class="rt">' +
      '<h1>' + (pend.length ? 'Mark your written answers' : (res.blank >= qs.length ? 'Mock result · nothing answered' : 'Mock result · ' + (res.pct >= 80 ? 'that is solid' : (res.pct >= 50 ? 'getting there' : 'plenty to work with')))) + '</h1>' +
      (pend.length
        ? '<p>' + pend.length + ' written ' + (pend.length === 1 ? 'answer needs' : 'answers need') + ' your marking' + (res.graded ? ' · ' + res.graded + ' auto-graded' : '') + (skipN ? ' · ' + skipN + ' skipped' : '') + '. Score updates live.</p>'
        : '<p>' + (qs.length - res.blank) + ' answered · ' + res.blank + ' skipped · ' + fmtT(m.secs || 0) + ' time used.</p>') +
      '<div class="mkstats">' +
      '<div><span class="n good">' + tally.ok + '</span><span class="lbl">Right</span></div>' +
      (tally.part ? '<div><span class="n warn">' + tally.part + '</span><span class="lbl">Partly</span></div>' : '') +
      '<div><span class="n bad">' + tally.no + '</span><span class="lbl">Wrong</span></div>' +
      (pendN ? '<div><span class="n warn">' + pendN + '</span><span class="lbl">Unmarked</span></div>' : '') +
      '<div><span class="n">' + skipN + '</span><span class="lbl">Skipped</span></div>' +
      '</div>' +
      '</div></div>' +
      '</section>' +
      '<section class="mk-sec-card">' +
      '<h2>By section</h2>' +
      '<div class="mk-sec-list">' +
      breakdown.map(b => {
        const sc = b.qs.reduce((sum, q) => sum + (core.grade(q, m.resp[q.id]) || 0), 0);
        const pc = fmtPct(sc, b.qs.length);
        const cls = pc >= 70 ? 'good' : (pc < 50 ? 'bad' : '');
        const inner =
          '<span class="mk-sec-main">' +
          '<strong class="mk-sec-name">' + core.esc(b.label) + '</strong>' +
          (b.sub ? '<span class="mk-sec-sub">' + core.esc(b.sub) + ' · ' + b.qs.length + ' ' + (b.qs.length === 1 ? 'Q' : 'Qs') + '</span>' : '<span class="mk-sec-sub">' + b.qs.length + ' ' + (b.qs.length === 1 ? 'Q' : 'Qs') + '</span>') +
          '<span class="bankbar mk-sec-bar" aria-hidden="true"><i class="' + cls + '" style="width:' + pc + '%"></i></span>' +
          '</span>' +
          '<span class="mk-sec-score">' +
          '<span class="mk-sec-num">' + fmtScore(sc) + '/' + b.qs.length + '</span>' +
          '<span class="mk-sec-pct ' + cls + '">' + pc + '%</span>' +
          '<span class="mk-sec-go" aria-hidden="true">' + ICON.more + '</span>' +
          '</span>';
        if (b.sec) {
          return '<button type="button" class="mk-sec-row" data-act="labs-open-sec" data-sec="' + core.esc(b.sec.id) + '">' + inner + '</button>';
        }
        return '<button type="button" class="mk-sec-row" data-act="labs-pract-ch" data-ch="' + core.esc(b.chId || '') + '">' + inner + '</button>';
      }).join('') +
      '</div>' +
      '</section>' +
      '<section class="mk-review-card">' +
      '<div class="mk-review-head">' +
      '<h2>Review answers</h2>' +
      '<div class="mk-review-ctrls">' +
      '<div class="seg">' +
      '<button type="button" data-act="labs-mk-rfilt" data-v="all" aria-pressed="' + (mockResFilter === 'all' ? 'true' : 'false') + '">All (' + qs.length + ')</button>' +
      '<button type="button" data-act="labs-mk-rfilt" data-v="wrong" aria-pressed="' + (mockResFilter === 'wrong' ? 'true' : 'false') + '">Wrong (' + wrongN + ')</button>' +
      (pendN ? '<button type="button" data-act="labs-mk-rfilt" data-v="pend" aria-pressed="' + (mockResFilter === 'pend' ? 'true' : 'false') + '">Unmarked (' + pendN + ')</button>' : '') +
      (skipN ? '<button type="button" data-act="labs-mk-rfilt" data-v="skipped" aria-pressed="' + (mockResFilter === 'skipped' ? 'true' : 'false') + '">Skipped (' + skipN + ')</button>' : '') +
      (flaggedN ? '<button type="button" data-act="labs-mk-rfilt" data-v="flagged" aria-pressed="' + (mockResFilter === 'flagged' ? 'true' : 'false') + '">Flagged (' + flaggedN + ')</button>' : '') +
      '</div>' +
      '<button type="button" class="btn sm" data-act="labs-mk-showall" aria-pressed="' + (mockShowAll ? 'true' : 'false') + '">' + ICON.expand + ' ' + (mockShowAll ? 'Collapse all' : 'Expand all') + '</button>' +
      '</div>' +
      '</div>' +
      '<div class="grid-nav">' +
      qs.map((q, i) => {
        const oc = outcome(q);
        const c = oc === 'ok' ? 'ok' : (oc === 'part' ? 'part' : (oc === 'no' ? 'no' : (oc === 'pend' ? 'pend' : 'skipped')));
        const lblSuffix = oc === 'skip' ? ', skipped' : (oc === 'pend' ? ', unmarked' : '');
        return '<button type="button" class="' + c + '" aria-label="Question ' + (i + 1) + lblSuffix + '" data-act="labs-mk-rjump" data-qid="' + core.esc(q.id) + '">' + (i + 1) + '</button>';
      }).join('') +
      '</div>' +
      '<div class="resultlist">' +
      filtered.map(item => {
        const q = item.q;
        const oc = outcome(q);
        const isPend = oc === 'pend';
        const open = mockShowAll || isPend || !!mockReviewOpen[q.id];
        const statusCls = oc === 'ok' ? 'ok' : (oc === 'part' ? 'part' : (oc === 'no' ? 'no' : (oc === 'pend' ? 'pend' : 'skipped')));
        const statusTxt = oc === 'ok' ? 'Correct' : (oc === 'part' ? 'Partly' : (oc === 'no' ? 'Wrong' : (oc === 'pend' ? 'Unmarked' : 'Skipped')));
        const stemPrev = core.strip(q.stem || q.q || q.text || '');
        return (
          '<div class="rwrap" id="labs-mk-rq-' + core.esc(q.id) + '">' +
          '<button type="button" class="rrow ' + statusCls + (open ? ' is-open' : '') + '" aria-expanded="' + (open ? 'true' : 'false') + '" data-act="labs-mk-rrow" data-qid="' + core.esc(q.id) + '">' +
          '<span class="rix">' + (item.idx + 1) + '</span>' +
          '<span class="rstem">' + core.esc(stemPrev.length > 96 ? stemPrev.slice(0, 96) + '…' : stemPrev) + '</span>' +
          '<span class="rst ' + statusCls + '">' + statusTxt + '</span>' +
          '</button>' +
          (open ? '<div class="rrow-card">' + questionCardHTML(q, null, { pos: item.idx + 1, total: qs.length, mock: m, showDetails: true }) + '</div>' : '') +
          '</div>'
        );
      }).join('') +
      '</div>' +
      '<div class="resultacts">' +
      '<button type="button" class="btn pri" data-act="labs-mk-new">' + ICON.plus + ' New mock exam</button>' +
      '<button type="button" class="btn" data-act="labs-mk-regrade">' + ICON.retry + ' Regrade</button>' +
      '<button type="button" class="btn" data-tab="practice">Open Practise</button>' +
      '</div>' +
      '</section>' +
      '</div></div>'
    );
  }

  function renderMockPage() {
    const m = activeMock();
    if (!m) return renderExamPage();
    const qs = mockQuestions(m);
    if (!qs.length) {
      core.U().mock = null;
      core.save();
      return renderExamPage();
    }
    if (!m.done && m.dur && core.Mock.left() <= 0) {
      core.Mock.finish(true);
    }
    if (m.done) return mockResultsHTML(m, qs);

    if (mockIdx < 0) mockIdx = 0;
    if (mockIdx >= qs.length) mockIdx = qs.length - 1;
    const q = qs[mockIdx];
    const ans = qs.filter(x => core.answered(x, m.resp[x.id])).length;
    const pctDone = qs.length ? Math.round((ans / qs.length) * 100) : 0;
    const isLow = m.dur && core.Mock.left() <= 60;
    const timeText = m.dur ? fmtT(core.Mock.left()) : fmtT((core.now() - m.start) / 1000);
    const timeLbl = m.dur ? 'Time left' : 'Elapsed';

    return (
      '<div class="mock-page view-anim">' +
      '<header class="mockbar">' +
      '<div class="mockbar-in">' +
      '<span class="mtitle">Mock</span>' +
      '<span class="timer' + (isLow ? ' warn' : '') + '" id="labs-mk-timer" role="timer" aria-label="' + timeLbl + '">' + timeText + '</span>' +
      '<span class="meter" role="img" aria-label="' + pctDone + '% answered"><i id="labs-mk-fill" style="width:' + pctDone + '%"></i></span>' +
      '<span class="mcount" id="labs-mk-ans">' + (mockIdx + 1) + ' / ' + qs.length + '<span class="mansw"> · ' + ans + ' answered</span></span>' +
      '<button type="button" class="btn sm" data-act="labs-mk-grid" aria-haspopup="dialog">Grid</button>' +
      '<button type="button" class="btn sm ghost" data-act="labs-mk-quit">Abandon</button>' +
      '<button type="button" class="btn sm pri" data-act="labs-mk-submit">' + ICON.tick + ' Finish</button>' +
      '</div>' +
      '</header>' +
      '<div class="mockbody"><div class="mockcol">' +
      '<div id="labs-mk-qwrap" data-qid="' + core.esc(q.id) + '">' +
      questionCardHTML(q, null, { pos: mockIdx + 1, total: qs.length, mock: m }) +
      '</div>' +
      '<div class="practfoot">' +
      '<button type="button" class="btn" data-act="labs-mk-step" data-dir="-1"' + (mockIdx <= 0 ? ' disabled' : '') + '>' + ICON.prev + ' Previous</button>' +
      '<span class="spacer"></span>' +
      '<span class="qmsg" style="margin:0">Question ' + (mockIdx + 1) + ' of ' + qs.length + '</span>' +
      (mockIdx < qs.length - 1
        ? '<button type="button" class="btn pri" data-act="labs-mk-step" data-dir="1">Next question ' + ICON.next + '</button>'
        : '<button type="button" class="btn pri" data-act="labs-mk-submit">' + ICON.tick + ' Finish exam</button>') +
      '</div>' +
      '</div></div>' +
      '</div>'
    );
  }

  /* ---------- Formulas page (was the Cram sheet) ---------- */
  /* ---------- Cram sheet: a scannable reference (tabs, live search, compact rows) ---------- */
  function cramItemCh(it) {
    if (it.ch) return it.ch;
    if (it.sec) {
      const s = findSection(it.sec);
      if (s) return s.ch;
    }
    return null;
  }

  function cramRefHTML(secId) {
    const sec = secId ? findSection(secId) : null;
    if (!sec) return '';
    return '<button type="button" class="cram-ref" data-act="labs-open-sec" data-sec="' + core.esc(sec.id) + '" aria-label="Open ' + core.esc(secLabel(sec) + ' ' + sec.title) + '">' + core.esc(secLabel(sec)) + ' →</button>';
  }

  function cramFormulaHTML(f) {
    const eqRaw = f.f != null ? f.f : (f.eq ? core.esc(f.eq) : '');
    const eqText = eqRaw ? core.strip(eqRaw) : '';
    const say = f.say ? core.strip(f.say) : '';
    const hasMore = !!((f.symbols && f.symbols.length) || f.when || f.example || f.trap || f.note);
    const body =
      (f.symbols && f.symbols.length
        ? '<div class="fsym">' + f.symbols.map(p => '<span class="sy">' + core.esc(p[0]) + '</span><span class="sm">' + core.esc(p[1]) + '</span>').join('') + '</div>'
        : '') +
      (f.when ? '<p class="cf-when"><b>When:</b> ' + f.when + '</p>' : '') +
      (f.example ? '<div class="cf-ex"><span class="lbl">Worked example</span>' + f.example + '</div>' : '') +
      (f.note ? '<p class="cf-when">' + core.esc(f.note) + '</p>' : '') +
      (f.trap ? '<div class="ftrap"><span class="trapglyph" aria-hidden="true">' + ICON.warn + '</span><div class="trapbody"><span class="sr">Trap: </span>' + f.trap + '</div></div>' : '');
    const head =
      '<span class="cf-main"><span class="cf-name">' + core.esc(f.name || 'Formula') + '</span>' +
      (eqText ? '<span class="cf-eq">' + core.esc(eqText) + '</span>' : '') +
      (say ? '<span class="cf-say">' + core.esc(say) + '</span>' : '') + '</span>';
    return (
      '<div class="cf" data-cid="' + core.esc(f.id || '') + '"' + (f.id ? ' id="fm-' + core.esc(f.id) + '"' : '') + '>' +
      (hasMore
        ? '<details><summary>' + head + '<span class="cf-chev" aria-hidden="true">' + ICON.chev + '</span></summary><div class="cf-body">' + body + '</div></details>'
        : '<div class="cf-flat">' + head + '</div>') +
      cramRefHTML(f.sec) +
      '</div>'
    );
  }

  function cramCardHTML(c) {
    const front = c.front != null ? c.front : core.esc(c.k || c.term || '');
    const back = c.back != null ? c.back : core.esc(c.v || '');
    return (
      '<div class="ci ideacard" data-cid="' + core.esc(c.id) + '">' +
      '<dt class="ci-t">' + front + '</dt><dd class="ci-d">' + back + cramRefHTML(c.sec) + '</dd>' +
      '</div>'
    );
  }

  function cramTrapHTML(t) {
    return trapHTML(t.html + (t.secId ? ' ' + cramRefHTML(t.secId) : ''));
  }

  function cramText(html) {
    return core.strip(String(html || '')).toLowerCase();
  }

  function cramData() {
    const form = getFormulas();
    const cards = C().cards || [];
    const traps = getAllTraps();
    const weakSet = weakChapterSet();
    const q = cramQ.trim().toLowerCase();
    const okCh = ch => {
      if (cramWeak && (!ch || !weakSet.has(ch))) return false;
      if (cramCh !== 'all' && ch !== cramCh) return false;
      return true;
    };
    const fItems = form.items.filter(f => okCh(cramItemCh(f)) &&
      (!q || (cramText(f.name) + ' ' + cramText(f.f != null ? f.f : f.eq) + ' ' + cramText(f.say) + ' ' + cramText(f.when) + ' ' + cramText(f.example) + ' ' + cramText(f.trap)).indexOf(q) >= 0));
    const cItems = cards.filter(c => okCh(cramItemCh(c)) &&
      (!q || (cramText(c.front != null ? c.front : (c.k || c.term)) + ' ' + cramText(c.back != null ? c.back : c.v)).indexOf(q) >= 0));
    const tItems = traps.filter(t => okCh(t.ch) && (!q || (cramText(t.html) + ' ' + cramText(t.secTitle)).indexOf(q) >= 0));
    const hasSymCh = form.syms.some(s => !!cramItemCh(s));
    const symItems = form.syms.map((x, i) => ({ x, i })).filter(o => {
      if (hasSymCh && (cramWeak || cramCh !== 'all') && !okCh(cramItemCh(o.x))) return false;
      return !q || cramText(String(o.x.sym || '') + ' ' + String(o.x.name || '') + ' ' + String(o.x.means || '') + ' ' + String(o.x.note || '')).indexOf(q) >= 0;
    });
    return { form, cards, traps, weakSet, fItems, cItems, tItems, symItems, hasSymCh };
  }

  /* Group rows under sticky chapter headers, in course order. */
  function cramGrouped(items, chOf, rowHTML) {
    const order = (C().chapters || []).map(c => c.id);
    const by = Object.create(null);
    items.forEach(it => {
      const ch = chOf(it) || '_';
      (by[ch] = by[ch] || []).push(it);
    });
    const keys = Object.keys(by).sort((x, y) => {
      const ix = order.indexOf(x), iy = order.indexOf(y);
      return (ix < 0 ? 999 : ix) - (iy < 0 ? 999 : iy);
    });
    return keys.map(k => {
      const ch = chMap()[k];
      const label = ch ? ((ch.n ? chAb() + ' ' + ch.n + ' · ' : '') + (ch.title || ch.short || k)) : 'Other';
      return (
        '<section class="cgrp"><h3 class="cgrp-h"><span>' + core.esc(label) + '</span><span class="n">' + by[k].length + '</span></h3>' +
        rowHTML(by[k]) + '</section>'
      );
    }).join('');
  }

  /* Symbols view: the glossary, searchable, with a drill that hides each meaning until asked. */
  function symMeanHTML(x) {
    const nm = String(x.name || '').trim();
    const mn = String(x.means || '').replace(/^\s*[—–-]\s*/, '').trim();
    const nt = String(x.note || '').trim();
    return (nm ? '<b>' + core.esc(nm) + '</b>' : '') +
      (nm && mn ? '<span class="sy-sep" aria-hidden="true"> — </span><span class="sr"> — </span>' : '') +
      (mn ? '<span class="sy-mean">' + mn + '</span>' : '') +
      (nt ? '<span class="sy-note">' + core.esc(nt) + '</span>' : '');
  }

  function symRowHTML(x, i) {
    const shown = !cramHideMean || !!SYM_SHOWN[i];
    const btn = cramHideMean
      ? '<button type="button" class="linkbtn quiet" data-act="labs-cram-sym" data-i="' + i + '" aria-expanded="' + shown + '">' +
        '<span class="symt">' + (shown ? 'Hide' : 'Show') + '</span><span class="sr"> meaning of ' + core.esc(core.strip(String(x.sym || '')) || 'this symbol') + '</span></button>'
      : '';
    return '<div class="sy-row"><dt id="sy-' + i + '">' + x.sym + '</dt><dd>' + btn +
      '<span class="sy-rev"' + (shown ? '' : ' hidden') + '>' + symMeanHTML(x) + '</span></dd></div>';
  }

  function cramSymbolsHTML(d) {
    return (
      '<div class="cram-symbar">' +
      '<button type="button" class="chip" data-act="labs-cram-symhide" aria-pressed="' + (cramHideMean ? 'true' : 'false') + '">Hide meanings</button>' +
      '</div>' +
      (d.symItems.length
        ? '<dl class="cram-syms cram-syms-list">' + d.symItems.map(o => symRowHTML(o.x, o.i)).join('') + '</dl>'
        : '<p class="empty-cram">No symbols match' + (cramQ.trim() ? ' “' + core.esc(cramQ.trim()) + '”' : ' that filter') + '.</p>')
    );
  }

  function cramPanelsHTML(d) {
    const emptyMsg = what => '<p class="empty-cram">No ' + what + ' match' + (cramQ.trim() ? ' “' + core.esc(cramQ.trim()) + '”' : ' that filter') + '.</p>';
    const fPanel = d.fItems.length
      ? '<div class="cf-list">' + d.fItems.map(cramFormulaHTML).join('') + '</div>'
      : emptyMsg('formulas');
    const iPanel = d.cItems.length
      ? cramGrouped(d.cItems, cramItemCh, rows => '<dl class="ci-list">' + rows.map(cramCardHTML).join('') + '</dl>')
      : emptyMsg('key ideas');
    const tPanel = d.tItems.length
      ? cramGrouped(d.tItems, t => t.ch, rows => '<div class="traps">' + rows.map(cramTrapHTML).join('') + '</div>')
      : emptyMsg('traps');
    const panel = (id, title, html) =>
      '<section class="cp' + (cramTab === id ? '' : ' cp-off') + '" id="cp-' + id + '" data-panel="' + id + '" aria-label="' + title + '"><h2 class="cp-print">' + title + '</h2>' + html + '</section>';
    return panel('formulas', 'Formulas', fPanel) +
      (d.form.syms.length ? panel('symbols', 'Symbols', cramSymbolsHTML(d)) : '') +
      panel('ideas', core.esc(C().cardsLabel || 'Key ideas'), iPanel) + panel('traps', 'Traps', tPanel);
  }

  /* Four views on a phone: the counts squeeze each tab so its label breaks mid-word, so a course
     with a Symbols view shows the four view names only (the panels keep their own counts). */
  function cramTabsHTML(d) {
    const showN = !d.form.syms.length;
    const tabs = [
      ['formulas', 'Formulas', d.fItems.length]
    ];
    if (d.form.syms.length) tabs.push(['symbols', 'Symbols']);
    tabs.push(['ideas', C().cardsLabel || 'Key ideas', d.cItems.length], ['traps', 'Traps', d.tItems.length]);
    return (
      '<div class="seg cram-tabs" role="group" aria-label="Formulas page sections">' +
      tabs.map(t => '<button type="button" data-act="labs-cram-tab" data-ctab="' + t[0] + '" aria-pressed="' + (cramTab === t[0]) + '">' + core.esc(t[1]) + (showN && t.length > 2 ? ' <span class="n">' + t[2] + '</span>' : '') + '</button>').join('') +
      '</div>'
    );
  }

  function cramFilterHTML(d) {
    const chs = activeChapters();
    let pool = d.form.items;
    let chOf = cramItemCh;
    if (cramTab === 'ideas') pool = d.cards;
    else if (cramTab === 'traps') { pool = d.traps; chOf = t => t.ch; }
    else if (cramTab === 'symbols') pool = d.form.syms;
    const totalAll = pool.length;
    return (
      '<div class="cramfilter" role="group" aria-label="Filter by chapter">' +
      '<div class="chips">' +
      '<button type="button" class="chip" data-act="labs-cram-ch" data-ch="all" aria-pressed="' + (!cramWeak && cramCh === 'all' ? 'true' : 'false') + '">All ' + chPl(2) + ' <span class="n">' + totalAll + '</span></button>' +
      chs.map(c => {
        const cnt = cramTab === 'symbols' && !d.hasSymCh ? 0 : pool.filter(x => chOf(x) === c.id).length;
        return '<button type="button" class="chip" data-act="labs-cram-ch" data-ch="' + core.esc(c.id) + '" aria-pressed="' + (!cramWeak && cramCh === c.id ? 'true' : 'false') + '">' +
          core.esc(c.n ? chAb() + ' ' + c.n : c.short || c.title) + ' <span class="n">' + cnt + '</span>' +
          (d.weakSet.has(c.id) ? '<i class="wdot" aria-label="weak"></i>' : '') + '</button>';
      }).join('') +
      '</div>' +
      '<button type="button" class="chip weak" data-act="labs-cram-weak" aria-pressed="' + (cramWeak ? 'true' : 'false') + '">' + ICON.target + ' Weak ' + chPl(2) + (d.weakSet.size ? ' <span class="n">' + d.weakSet.size + '</span>' : '') + '</button>' +
      '</div>'
    );
  }

  function cramRefreshList() {
    const host = document.getElementById('cram-list');
    if (!host) return;
    const d = cramData();
    host.innerHTML = cramPanelsHTML(d);
    const tabs = document.querySelector('.cram-tabs');
    if (tabs) tabs.outerHTML = cramTabsHTML(d);
    const flt = document.querySelector('.cramfilter');
    if (flt) flt.outerHTML = cramFilterHTML(d);
    const cp = document.querySelector('.cram-page');
    if (cp) cp.classList.toggle('cram-on-sym', cramTab === 'symbols' && !d.hasSymCh);
  }

  function cramMeasure() {
    const bar = document.querySelector('.cram-bar');
    const page = document.querySelector('.cram-page');
    if (!bar || !page) return;
    /* phones: only the tab row sticks (the bar itself is display: contents) */
    const stuck = getComputedStyle(bar).display === 'contents' ? document.querySelector('.cram-tabwrap') : bar;
    page.style.setProperty('--cram-bar-h', stuck.getBoundingClientRect().height + 'px');
    /* the top bar's real height, so the sticky rows sit under it and never overlap (plan 10 E4) */
    const top = document.querySelector('.top');
    if (top) document.body.style.setProperty('--top-h', top.getBoundingClientRect().height + 'px');
  }

  function renderCramPage() {
    const d = cramData();
    if (cramTab === 'symbols' && !d.form.syms.length) cramTab = 'formulas';

    return (
      '<div class="page cram-page view-anim' + (cramTab === 'symbols' && !d.hasSymCh ? ' cram-on-sym' : '') + '"><div class="page-in cram-in">' +
      '<header class="cram-head">' +
      '<div class="chtext"><h1>Formulas</h1>' +
      '<p>' + core.esc(d.form.raw.intro || 'Formulas, key ideas and traps in one place. Filter by chapter, or search.') + '</p></div>' +
      '<button type="button" class="btn" data-act="labs-exam-back">' + ICON.arrowL + ' Practise</button>' +
      '</header>' +
      '<div class="cram-bar">' +
      '<div class="cram-tabwrap">' + cramTabsHTML(d) + '</div>' +
      '<label class="cram-search"><span class="sr">Search formulas, symbols, ideas and traps</span>' + ICON.search +
      '<input type="search" class="input" data-act="labs-cram-q" value="' + core.esc(cramQ) + '" placeholder="' + (d.form.syms.length ? 'Search formulas, symbols, ideas, traps' : 'Search formulas, ideas, traps') + '" autocomplete="off"></label>' +
      cramFilterHTML(d) +
      '</div>' +
      '<div class="crambody" id="cram-list">' + cramPanelsHTML(d) + '</div>' +
      (cramWeak && d.weakSet.size === 0 ? '<p class="empty-cram">No weak ' + chPl(2) + ' flagged yet — answer a few questions or sit a mock.</p>' : '') +
      '</div></div>'
    );
  }

  /* ---------- Past papers, Frameworks, Essay drill ---------- */
  function subviewShell(cls, inner) {
    return '<div class="page exam-page ' + cls + ' view-anim"><div class="page-in">' + inner + '</div></div>';
  }

  function subviewBack(act, label) {
    return '<button type="button" class="btn" data-act="' + act + '">' + ICON.arrowL + '<span>' + core.esc(label) + '</span></button>';
  }

  function papersLabel() { return (C().papers && C().papers.label) || 'Past papers'; }
  function frameworksLabel() { return (C().frameworks && C().frameworks.label) || 'Frameworks'; }
  function secIntro(obj, fallback) {
    const t = obj && !Array.isArray(obj) && obj.intro ? String(obj.intro).trim() : '';
    return core.esc(t || fallback);
  }

  function renderPapersPage() {
    const papers = getPapers();
    if (!papers.length) return renderExamPage();
    const u = core.U();
    const cur = u.pp ? papers.find(p => p.id === u.pp) : null;

    if (cur) {
      const qs = cur.qs.map(id => findQuestion(id)).filter(Boolean);
      const pq = core.P().q || {};
      const doneN = qs.filter(q => pq[q.id] && pq[q.id].r != null).length;
      const rightSum = qs.reduce((s, q) => s + ((pq[q.id] && pq[q.id].r) || 0), 0);
      return subviewShell('pp-page',
        '<header class="subview-head">' +
        subviewBack('labs-pp-back', papersLabel()) +
        '<h1>' + core.esc((cur.group ? cur.group + ' — ' : '') + cur.title) + '</h1>' +
        '<p class="sv-meta">' + [cur.date, cur.minutes ? cur.minutes + ' min' : '', cur.marks ? cur.marks + ' marks' : '', cur.by].filter(Boolean).map(core.esc).join(' · ') + '</p>' +
        (cur.note ? '<p class="sv-note">' + core.esc(cur.note) + '</p>' : '') +
        '<div class="subview-acts">' +
        '<button type="button" class="btn pri" data-act="labs-pp-exam">Sit timed mock' + (cur.minutes ? ' (' + cur.minutes + ' min)' : '') + '</button>' +
        (doneN ? '<button type="button" class="btn ghost" data-act="labs-pp-reset">' + (ppResetArm ? 'Tap again to reset' : 'Reset answers (' + fmtScore(rightSum) + '/' + qs.length + ')') + '</button>' : '') +
        '</div>' +
        '</header>' +
        '<div class="pp-qs">' +
        qs.map((q, idx) => questionCardHTML(q, null, { pos: idx + 1, total: qs.length, showDetails: true })).join('') +
        '</div>'
      );
    }

    return subviewShell('pp-page',
      '<header class="subview-head">' +
      subviewBack('labs-exam-back', 'Practise') +
      '<h1>' + core.esc(papersLabel()) + '</h1>' +
      '<p class="sv-note">' + secIntro(C().papers, 'Sit past papers timed in mock mode or check question by question.') + '</p>' +
      '</header>' +
      '<div class="pp-list">' +
      papers.map(p => {
        const qs = p.qs.map(id => findQuestion(id)).filter(Boolean);
        const cov = coverageFromIds(qs.map(q => q.id));
        const meta = [p.date, qs.length + ' Qs', p.minutes ? p.minutes + ' min' : '', p.marks ? p.marks + ' marks' : ''].filter(Boolean).join(' · ');
        return (
          '<div class="examdoor pp-row">' +
          '<div class="pp-info">' +
          '<h2>' + core.esc((p.group ? p.group + ' — ' : '') + p.title) + '</h2>' +
          '<p class="pp-meta">' + core.esc(meta) + (cov.done ? ' · ' + cov.done + '/' + qs.length + ' answered' : '') + '</p>' +
          '</div>' +
          '<div class="pp-acts">' +
          '<button type="button" class="btn sm" data-act="labs-pp-open" data-id="' + core.esc(p.id) + '">Open</button>' +
          '<button type="button" class="btn sm pri" data-act="labs-pp-sit" data-id="' + core.esc(p.id) + '">Sit timed</button>' +
          '</div>' +
          '</div>'
        );
      }).join('') +
      '</div>'
    );
  }

  function renderFrameworksPage() {
    const items = getFrameworks();
    if (!items.length) return renderExamPage();
    const u = core.U();
    const cur = u.fw ? items.find(f => f.id === u.fw) : null;
    const mode = u.fwMode === 'cue' ? 'cue' : 'learn';

    if (cur) {
      return subviewShell('fw-page',
        '<header class="subview-head">' +
        subviewBack('labs-fw-back', frameworksLabel()) +
        '<h1>' + core.esc(cur.title) + '</h1>' +
        (cur.summary ? '<p class="sv-note">' + core.esc(cur.summary) + '</p>' : '') +
        '</header>' +
        '<article class="fcard fw-card">' +
        (cur.cue ? '<p class="fw-cue"><b>Exam cue:</b> ' + core.esc(cur.cue) + '</p>' : '') +
        (cur.body ? '<div class="prose">' + (core.linkifyQids ? core.linkifyQids(cur.body) : cur.body) + '</div>' : '') +
        '</article>'
      );
    }

    return subviewShell('fw-page',
      '<header class="subview-head">' +
      subviewBack('labs-exam-back', 'Practise') +
      '<h1>' + core.esc(frameworksLabel()) + '</h1>' +
      '<p class="sv-note">' + secIntro(C().frameworks, 'Decision rules, comparison tables, and structured revision cues.') + '</p>' +
      '<div class="seg">' +
      '<button type="button" data-act="labs-fw-mode" data-v="learn" aria-pressed="' + (mode === 'learn' ? 'true' : 'false') + '">' + core.esc(frameworksLabel()) + '</button>' +
      '<button type="button" data-act="labs-fw-mode" data-v="cue" aria-pressed="' + (mode === 'cue' ? 'true' : 'false') + '">Exam cues</button>' +
      '</div>' +
      '</header>' +
      '<div class="fw-list">' +
      items.map(f => (
        '<button type="button" class="examdoor fw-row" data-act="labs-fw-open" data-id="' + core.esc(f.id) + '">' +
        '<h2>' + core.esc(f.title) + '</h2>' +
        '<p class="fw-meta">' + core.esc(mode === 'cue' && f.cue ? ('Cue: ' + f.cue) : (f.summary || f.cue || '')) + '</p>' +
        '</button>'
      )).join('') +
      '</div>'
    );
  }

  function renderEssayPage() {
    const { ess, prompts, parts, ok } = getEssay();
    if (!ok) return renderExamPage();
    const u = core.U();
    u.es = u.es || { mode: parts[0].id };
    let mode = u.es.mode;
    if (!parts.some(p => p.id === mode)) mode = parts[0].id;
    const pq = core.P().q || {};

    let body = '';
    if (mode === 'prompts') {
      body = prompts.map(p => {
        const rec = pq['es:' + p.id];
        const open = u.es.open === p.id;
        const badge = rec && rec.r != null
          ? '<span class="pill ' + (rec.r === 1 ? 'good' : (rec.r === 0.5 ? 'warn' : 'bad')) + '">' + (rec.r === 1 ? 'Full' : (rec.r === 0.5 ? 'Partial' : 'None')) + '</span>'
          : '';
        return (
          '<article class="fcard es-card" id="ep-' + core.esc(p.id) + '">' +
          '<div class="es-top"><p class="qstem">' + p.prompt + '</p>' + badge + '</div>' +
          '<div class="qactions">' +
          '<button type="button" class="btn sm" data-act="labs-es-open" data-id="' + core.esc(p.id) + '">' + (open ? 'Hide plan' : 'Show plan & points') + '</button>' +
          '</div>' +
          (open
            ? '<div class="qfb">' +
              (p.plan ? '<p class="qfb-why"><b>Plan:</b> ' + p.plan + '</p>' : '') +
              (p.points && p.points.length ? '<ul class="es-pts">' + p.points.map(pt => '<li>' + pt + '</li>').join('') + '</ul>' : '') +
              '<div class="qactions">' +
              '<button type="button" class="btn sm pri" data-act="labs-es-mark" data-id="' + core.esc(p.id) + '" data-r="1">Full</button>' +
              '<button type="button" class="btn sm" data-act="labs-es-mark" data-id="' + core.esc(p.id) + '" data-r="0.5">Partial</button>' +
              '<button type="button" class="btn sm" data-act="labs-es-mark" data-id="' + core.esc(p.id) + '" data-r="0">None</button>' +
              '</div></div>'
            : '') +
          '</article>'
        );
      }).join('');
    } else if (mode === 'drill') {
      if (!u.es.drill || !prompts.some(p => p.id === u.es.drill.id)) {
        const unmarked = prompts.filter(p => !pq['es:' + p.id] || pq['es:' + p.id].r == null);
        const pick = (unmarked.length ? unmarked : prompts)[Math.floor(Math.random() * (unmarked.length || prompts.length))];
        u.es.drill = pick ? { id: pick.id, reveal: false } : null;
      }
      const p = u.es.drill && prompts.find(x => x.id === u.es.drill.id);
      if (p) {
        const rev = !!u.es.drill.reveal;
        body =
          '<article class="fcard es-card">' +
          '<p class="qstem">' + p.prompt + '</p>' +
          (!rev
            ? '<div class="qactions"><button type="button" class="btn pri" data-act="labs-es-reveal">Reveal plan</button><button type="button" class="btn ghost" data-act="labs-es-new">Different prompt</button></div>'
            : '<div class="qfb">' +
              (p.plan ? '<p class="qfb-why"><b>Plan:</b> ' + p.plan + '</p>' : '') +
              (p.points && p.points.length ? '<ul class="es-pts">' + p.points.map(pt => '<li>' + pt + '</li>').join('') + '</ul>' : '') +
              '<div class="qactions">' +
              '<button type="button" class="btn sm pri" data-act="labs-es-mark" data-id="' + core.esc(p.id) + '" data-r="1">Full</button>' +
              '<button type="button" class="btn sm" data-act="labs-es-mark" data-id="' + core.esc(p.id) + '" data-r="0.5">Partial</button>' +
              '<button type="button" class="btn sm" data-act="labs-es-mark" data-id="' + core.esc(p.id) + '" data-r="0">None</button>' +
              '<button type="button" class="btn sm ghost" data-act="labs-es-new">Next ' + ICON.arrowR + '</button>' +
              '</div></div>') +
          '</article>';
      }
    } else if (mode === 'blueprint') {
      body = '<div class="es-grid">' + (ess.blueprint || []).map((b, i) => '<article class="fcard es-card"><h2>' + (i + 1) + '. ' + core.esc(b.t) + '</h2><p class="es-say">' + core.esc(b.d || '') + '</p></article>').join('') + '</div>';
    } else if (mode === 'verbs') {
      body = '<div class="es-grid">' + (ess.verbs || []).map(v => '<article class="fcard es-card"><h2>' + core.esc(v.verb) + '</h2><p class="es-say">' + core.esc(v.means || '') + '</p>' + (v.how ? '<p class="es-meta">' + core.esc(v.how) + '</p>' : '') + '</article>').join('') + '</div>';
    } else if (mode === 'mistakes') {
      body = '<div class="es-grid">' + (ess.mistakes || []).map(m => '<article class="fcard es-card"><h2>' + core.esc(m.t) + '</h2><p class="es-say">' + core.esc(m.d || '') + '</p></article>').join('') + '</div>';
    } else if (mode === 'routine') {
      body =
        (ess.routine && ess.routine.length ? '<section class="es-sec"><h2>Routine</h2><div class="es-grid">' + ess.routine.map(r => '<article class="fcard es-card"><p>' + core.esc(r.t) + '</p></article>').join('') + '</div></section>' : '') +
        (ess.rubric && ess.rubric.length ? '<section class="es-sec"><h2>Rubric</h2><div class="es-grid">' + ess.rubric.map(r => '<article class="fcard es-card"><h2>' + core.esc(r.level) + '</h2><p class="es-say">' + core.esc(r.d || '') + '</p></article>').join('') + '</div></section>' : '');
    }

    return subviewShell('es-page',
      '<header class="subview-head">' +
      subviewBack('labs-exam-back', 'Practise') +
      '<h1>' + core.esc(ess.label || 'Essay drill') + '</h1>' +
      (ess.intro ? '<p class="sv-note">' + core.esc(ess.intro) + '</p>' : '') +
      '<div class="es-parts">' +
      parts.map(pt => '<button type="button" class="chip" data-act="labs-es-mode" data-v="' + core.esc(pt.id) + '" aria-pressed="' + (mode === pt.id ? 'true' : 'false') + '">' + core.esc(pt.label) + '</button>').join('') +
      '</div>' +
      '</header>' +
      '<div class="es-wrap">' + body + '</div>'
    );
  }

  /* ---------- C6 Settings (summary rows, phone drill-in, desktop two-col, real engine) ---------- */
  function clearLabsStaleCaches() {
    [REVEALED, DRAFT, WRITTEN_REV, PEEK_OPEN, RETRY_Q, UNSURE_Q, GUESS_UNDO, OPEN_MISTAKE, KSTACK].forEach(obj => {
      if (!obj || typeof obj !== 'object') return;
      Object.keys(obj).forEach(k => { delete obj[k]; });
    });
    pract.knownSig = null;
    pract.f = null;
  }

  function syncResetState() {
    const p = core.P && core.P();
    const rAt = (p && p.resetAt) || 0;
    if (rAt !== lastResetAt) {
      lastResetAt = rAt;
      clearLabsStaleCaches();
    }
  }

  function fmtAgo(ts) {
    if (!ts) return 'not yet';
    const m = Math.max(0, Math.round((core.now() - ts) / 60000));
    if (m < 1) return 'just now';
    if (m < 60) return m + 'm ago';
    const h = Math.round(m / 60);
    if (h < 24) return h + 'h ago';
    return Math.round(h / 24) + 'd ago';
  }

  function syncModeAndCopy() {
    const u = core.U();
    const st = core.Sync && core.Sync.state ? core.Sync.state() : { can: false, ep: false, busy: false, gone: false, last: { state: '', msg: '' } };
    const code = (u.sync && u.sync.code) || '';
    const at = (u.sync && u.sync.at) || 0;
    const msg = (st.last && st.last.msg) || '';
    const lstate = (st.last && st.last.state) || '';

    if (!st.ep || !st.can) {
      return {
        mode: 'unavail',
        badge: 'Unavailable',
        title: 'Sync unavailable here',
        copy: st.ep ? 'Open this course over HTTP or HTTPS to enable cross-device sync.' : 'No sync endpoint is configured for this course.',
        code: '',
        at: 0,
        st
      };
    }
    if (st.gone) {
      return {
        mode: 'gone',
        badge: 'Code gone',
        title: 'This sync code no longer exists',
        copy: msg || 'Create a new sync code or enter another code to keep syncing.',
        code,
        at,
        st
      };
    }
    if (lstate === 'busy') {
      return {
        mode: 'syncing',
        badge: 'Syncing',
        title: code ? 'Syncing with server…' : 'Creating sync code…',
        copy: msg || 'Checking for newer progress with the server.',
        code,
        at,
        st
      };
    }
    if (code) {
      if (lstate === 'err') {
        return {
          mode: 'err',
          badge: 'Error',
          title: 'Could not reach sync server',
          copy: msg || 'Changes stay saved on this device and will sync next time.',
          code,
          at,
          st
        };
      }
      return {
        mode: 'on',
        badge: 'On · ' + code,
        title: 'Synced across devices',
        copy: msg || (at ? 'Last synced ' + fmtAgo(at) + ' on this device.' : 'Progress syncs automatically after changes.'),
        code,
        at,
        st
      };
    }
    if (lstate === 'err') {
      return {
        mode: 'err',
        badge: 'Error',
        title: 'Sync request failed',
        copy: msg || 'Could not reach sync server.',
        code: '',
        at: 0,
        st
      };
    }
    return {
      mode: 'off',
      badge: 'Off',
      title: 'Sync is off',
      copy: 'Keep your progress in step across devices with a private 12-character code.',
      code: '',
      at: 0,
      st
    };
  }

  function syncDotClass(mode) {
    if (mode === 'on') return 'on';
    if (mode === 'syncing') return 'syncing';
    if (mode === 'err') return 'error';
    if (mode === 'gone') return 'gone';
    return '';
  }

  function examSummaryShort() {
    const mode = datesMode();
    if (mode === 'off') return 'Dates off';
    if (mode === 'empty') return 'No exam dates yet';
    if (mode === 'past') return 'Nothing coming up';
    const info = examInfo();
    const tgt = core.dailyTarget ? core.dailyTarget().t : 20;
    return info.label + ' ' + evWhen(info.days) + ' · ' + tgt + '/day';
  }

  /* ---------- Colour, theme and text size: the same controls in Settings and in setup step 2 ---------- */
  const THEMES = [['light', 'Warm Paper', 'sun', ''], ['dark', 'Warm Espresso', 'moon', ' f-dk'], ['auto', 'Match Device', 'monitor', ' f-au']];
  const themeLabel = () => THEMES.find(t => t[0] === core.Settings.theme())[1];
  const colourChoices = () => [['Course colour', '', core.Settings.courseAccent()]].concat(core.Settings.palette.map(p => [p[0], p[1], p[1]]));
  const colourName = () => colourChoices().find(c => c[1] === (core.Settings.accent() || ''))[0];
  const pressed = on => ' aria-pressed="' + (on ? 'true' : 'false') + '"';
  const LOOK = {
    colour: cue => {
      const cur = core.Settings.accent() || '';
      return '<h3>' + ic('sparkle', 'f-warm') + 'App colour<span class="f-end">' + colourName() + '</span></h3><div class="f-sws" role="group" aria-label="App colour">' +
        colourChoices().map(([n, v, hex], i) => '<button type="button" class="f-sw1" data-act="set-accent" data-v="' + v + '"' + pressed(cur === v) + ' style="--c:' + core.esc(hex) + '"><span' + (cue && i === 1 ? ' class="f-cue"' : '') + '>' + ic('check') + '</span><span>' + n + '</span></button>').join('') + '</div>';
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
  function scopeTotals() {
    const u = core.U();
    const chs = (C().chapters || []).filter(c => (u.off || []).indexOf(c.id) < 0);
    const ids = new Set(chs.map(c => c.id));
    const secs = sectionsList().filter(s => ids.has(s.ch));
    return { n: chs.length, all: (C().chapters || []).length, q: scopedQuestions('').length, min: secs.reduce((a, s) => a + (+s.minutes || 0), 0), secs: secs.length };
  }
  function planRows() {
    const t = scopeTotals();
    const ev = core.Events.next();
    const per = core.dailyTarget().t;
    const code = (core.U().sync && core.U().sync.code) || '';
    const cw = n => pl(n, chPl(1), chPl(2));
    return [
      ['stack', 'Scope', cw(t.n) + ' · ' + pl(t.q, 'question'), 1],
      [ev ? 'calendar-blank' : 'calendar-x', 'Exam and pace', (ev ? core.Events.name(ev) + ' ' + evWhen(core.Events.days(ev)) : 'No exam date') + ' · ' + per + ' a day', 3],
      code ? ['cloud-check', 'Sync', 'Code ' + code, 4] : ['shield-check', 'Backup', 'On this device only', 4]
    ];
  }
  function settingsTopHTML() {
    return (
      '<div class="f-settop f-scope">' +
      '<section>' + LOOK.colour(false) + '</section><section>' + LOOK.theme() + '</section><section>' + LOOK.size() + '</section>' +
      '<section><h3>' + ic('list-bullets', 'f-warm') + 'Your plan</h3><ul class="f-pref">' +
      planRows().map(r => '<li>' + ic(r[0], 'f-warm') + '<div><div class="f-l">' + r[1] + '</div><div class="f-v">' + core.esc(r[2]) + '</div></div>' +
        '<button type="button" class="f-btn f-sm" data-act="labs-plan-edit" data-step="' + r[3] + '" aria-label="Change ' + r[1].toLowerCase() + '">Change</button></li>').join('') +
      '</ul>' +
      '<button type="button" class="f-btn" data-act="tour">' + ic('arrows-clockwise') + 'Replay setup tour</button></section>' +
      '</div>'
    );
  }

  function settingsGroups() {
    const u = core.U();
    const s = core.Settings;
    const syncInfo = syncModeAndCopy();
    const chs = s ? s.chapters() : [];
    const onCh = chs.filter(x => x.on).length;
    const types = s ? s.types() : [];
    const onT = types.filter(x => x.on).length;
    const scopeParts = [onCh + '/' + chs.length + ' ch'];
    if (types.length > 1) scopeParts.push(onT + '/' + types.length + ' types');

    const scopes = s ? s.resetScopes() : [];
    const pqCount = Object.values((core.P().q) || {}).filter(r => r && (r.k != null || r.r != null || r.f)).length;
    const pcCount = Object.keys((core.P().cards) || {}).length;
    const totalMarks = pqCount + pcCount;
    const shufParts = [];
    if (u.shufO !== false) shufParts.push('options');
    if (u.pr && u.pr.shuf) shufParts.push('practice');
    const shufLbl = shufParts.length ? 'Shuffle ' + shufParts.join(' & ') : 'No shuffle';

    const standalone = !!(u.inst && u.inst.done) || (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches);
    const ver = (s && s.version) || '';

    return [
      {
        id: 'sync',
        title: 'Sync, offline & backup',
        sub: syncInfo.badge + ' · Export / import',
        icon: ICON.sync,
        dot: syncDotClass(syncInfo.mode)
      },
      {
        id: 'exam',
        title: 'Exam dates & daily goal',
        sub: examSummaryShort(),
        icon: ICON.calendar
      },
      {
        id: 'study',
        title: 'Study & shuffle',
        sub: shufLbl + (u.back === true ? ' · Solid back on' : ''),
        icon: ICON.sliders
      },
      {
        id: 'scope',
        title: 'Content scope',
        sub: scopeParts.join(' · '),
        icon: ICON.filter
      },
      {
        id: 'about',
        title: 'About & course info',
        sub: 'Engine v' + ver + (standalone ? ' · Installed' : ''),
        icon: ICON.info
      },
      {
        id: 'reset',
        title: 'Reset progress',
        sub: (totalMarks ? (totalMarks === 1 ? '1 item saved' : totalMarks + ' items saved') : 'No progress saved') + (scopes.length ? ' · Scoped clears' : ''),
        icon: ICON.del,
        danger: true
      }
    ];
  }

  function syncSubHTML() {
    const info = syncModeAndCopy();
    const boxCls = info.mode === 'on' ? 'state-on' : (info.mode === 'err' ? 'state-error' : (info.mode === 'gone' ? 'state-gone' : ''));
    const dotCls = info.mode === 'on' ? 'ok' : (info.mode === 'syncing' ? 'busy' : ((info.mode === 'err' || info.mode === 'gone') ? 'err' : ''));
    const busy = info.mode === 'syncing';
    const canSync = info.st.can && info.st.ep;
    const msg = (info.st.last && info.st.last.msg) || '';
    const msgBad = info.mode === 'err' || info.mode === 'gone';

    let syncBody = (
      '<div class="syncbox ' + boxCls + '" data-sync-mode="' + info.mode + '">' +
      '<div class="syncbox-h">' +
      '<span class="syncdot ' + dotCls + '" aria-hidden="true"></span>' +
      '<div class="grow">' +
      '<div class="sbt">' + core.esc(info.title) + '</div>' +
      '<div class="sbd">' + core.esc(info.copy) + '</div>' +
      '</div>' +
      '</div>'
    );

    if (info.code) {
      syncBody += (
        '<div class="synccoderow">' +
        '<span class="synccode">' + core.esc(info.code) + '</span>' +
        '<button type="button" class="btn sm" data-act="sync-copy">' + ICON.dup + ' Copy</button>' +
        '<button type="button" class="btn sm" data-act="sync-now"' + (busy ? ' disabled' : '') + '>Sync now</button>' +
        '<button type="button" class="btn sm ghost" data-act="sync-off">Turn off</button>' +
        '</div>'
      );
    }

    if (canSync && (!info.code || info.mode === 'gone')) {
      syncBody += (
        '<div class="syncacts">' +
        '<button type="button" class="btn sm pri" data-act="sync-new"' + (busy ? ' disabled' : '') + '>Create sync code</button>' +
        '</div>'
      );
    }

    if (canSync) {
      syncBody += (
        '<div class="syncjoin">' +
        '<label class="sjl" for="syncIn">' + (info.code ? 'Or switch to another sync code:' : 'Already have a code? Enter it on this device:') + '</label>' +
        '<div class="exrow">' +
        '<input id="syncIn" class="input" type="text" maxlength="20" autocomplete="off" autocapitalize="characters" placeholder="ABCD-EFGH-JKMN" value="">' +
        '<button type="button" class="btn sm" data-act="sync-use"' + (busy ? ' disabled' : '') + '>Use code</button>' +
        '</div>' +
        '</div>'
      );
    }

    syncBody += '<div id="syncMsg" class="syncmsg' + (msgBad ? ' bad' : '') + '" role="status" aria-live="polite">' + core.esc(msg) + '</div>';
    syncBody += '</div>';

    const instHTML = core.Install && core.Install.settingsRow ? core.Install.settingsRow() : '';

    return (
      '<div class="setsub" style="margin-top:0">Cross-device sync</div>' +
      syncBody +
      (instHTML ? '<div class="setsub">Install app</div>' + instHTML : '') +
      '<div class="setsub">Export &amp; import</div>' +
      '<div class="setrow">' +
      '<div class="grow"><div class="st">Export progress</div><div class="sd">One .json file with your answers, flags, cards, mocks and settings. Your sync code is never in it.</div></div>' +
      '<button type="button" class="btn sm" data-act="export">' + ICON.download + ' Export</button>' +
      '</div>' +
      '<div class="setrow">' +
      '<div class="grow"><div class="st">Import progress</div><div class="sd">Merge a backup into what is here, or replace what is here with it.</div></div>' +
      '<button type="button" class="btn sm" data-act="import">' + ICON.upload + ' Import</button>' +
      '</div>' + core.Backup.ask()
    );
  }

  /* ---- Settings → Exam dates: add / edit / delete events ---- */
  let evEdit = null;   /* null | 'new' | event id */
  let evDraft = null;  /* { kind, label, date, chapters: null | [ids] } */
  let evErr = '';

  function evChapterName(id) {
    const c = (C().chapters || []).find(x => x.id === id);
    return c ? (c.n ? chAb() + ' ' + c.n : (c.short || c.title)) : id;
  }

  function evDateLabel(iso) {
    const d = new Date(iso + 'T00:00:00');
    return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' });
  }

  function evRowHTML(ev, past) {
    const E = core.Events;
    const name = E.name(ev);
    const days = E.days(ev);
    const chTxt = ev.chapters ? ev.chapters.map(evChapterName).join(', ') : 'All ' + chPl(2);
    return (
      '<li class="evrow' + (past ? ' ev-past' : '') + '">' +
      '<span class="ev-ic" aria-hidden="true">' + ICON.calendar + '</span>' +
      '<div class="ev-main"><div class="ev-t">' + core.esc(name) + (past ? '' : ' <span class="ev-when">' + evWhen(days) + '</span>') + '</div>' +
      '<div class="ev-m">' + core.esc(evDateLabel(ev.date)) + ' · ' + core.esc(chTxt) + '</div></div>' +
      '<button type="button" class="iconbtn" data-act="labs-ev-edit" data-id="' + core.esc(ev.id) + '" aria-label="Edit ' + core.esc(name) + '" title="Edit">' + ICON.edit + '</button>' +
      '<button type="button" class="iconbtn" data-act="labs-ev-del" data-id="' + core.esc(ev.id) + '" aria-label="Delete ' + core.esc(name) + '" title="Delete">' + ICON.del + '</button>' +
      '</li>'
    );
  }

  function evFormHTML() {
    const d = evDraft;
    const chs = C().chapters || [];
    const kinds = core.Events.kinds;
    const all = !d.chapters;
    return (
      '<div class="evform" role="group" aria-label="' + (evEdit === 'new' ? 'New exam event' : 'Edit exam event') + '">' +
      '<div class="evf"><span class="evl" id="evKindL">Kind</span>' +
      '<div class="seg" role="group" aria-labelledby="evKindL">' +
      Object.keys(kinds).map(k => '<button type="button" data-act="labs-ev-kind" data-kind="' + k + '" aria-pressed="' + (d.kind === k ? 'true' : 'false') + '">' + (k === 'other' ? 'Other' : kinds[k]) + '</button>').join('') +
      '</div></div>' +
      '<div class="evf evf2">' +
      '<label class="evfl"><span class="evl">Name <span class="evopt">optional</span></span><input type="text" class="input" id="evLabel" data-act="labs-ev-label" maxlength="40" value="' + core.esc(d.label) + '" placeholder="e.g. Quiz 2" autocomplete="off"></label>' +
      '<label class="evfl"><span class="evl">Date</span><input type="date" class="input" id="evDate" data-act="labs-ev-date" value="' + core.esc(d.date) + '"' + (evErr ? ' aria-invalid="true" aria-describedby="evErr"' : '') + '></label>' +
      '</div>' +
      (evErr ? '<p class="evmsg" id="evErr" role="alert">' + core.esc(evErr) + '</p>' : '') +
      (chs.length
        ? '<div class="evf"><span class="evl" id="evChL">Chapters <span class="evopt">optional</span></span>' +
          '<div class="chips" role="group" aria-labelledby="evChL">' +
          '<button type="button" class="chip" data-act="labs-ev-all" aria-pressed="' + (all ? 'true' : 'false') + '">All ' + chPl(2) + '</button>' +
          chs.map(c => '<button type="button" class="chip" data-act="labs-ev-ch" data-ch="' + core.esc(c.id) + '" aria-pressed="' + (!all && d.chapters.indexOf(c.id) >= 0 ? 'true' : 'false') + '">' + core.esc(c.n ? chAb() + ' ' + c.n : (c.short || c.title)) + '</button>').join('') +
          '</div><p class="evh">The mock, Weak spots and Home’s next step lean on the ' + chPl(2) + ' you pick.</p></div>'
        : '') +
      '<div class="evact"><button type="button" class="btn pri" data-act="labs-ev-save">' + ICON.tick + ' ' + (evEdit === 'new' ? 'Add event' : 'Save') + '</button>' +
      '<button type="button" class="btn ghost" data-act="labs-ev-cancel">Cancel</button></div>' +
      '</div>'
    );
  }

  function examSubHTML() {
    const E = core.Events;
    const off = E.off();
    const all = E.list();
    const upcoming = all.filter(e => E.days(e) >= 0);
    const past = all.filter(e => E.days(e) < 0).reverse();
    const info = examInfo();
    const tgt = core.dailyTarget ? core.dailyTarget().t : 20;

    const sw =
      '<div class="setrow">' +
      '<div class="grow"><div class="st">No exam dates</div><div class="sd">' + (off
        ? 'Countdowns, exam chips and the date-based daily goal are hidden everywhere.' + (all.length ? ' Your ' + all.length + (all.length === 1 ? ' event is' : ' events are') + ' kept and come back when you switch this off.' : '')
        : 'Switch on to hide every countdown, exam chip and date-based daily goal.') + '</div></div>' +
      '<button type="button" class="tgl' + (off ? ' on' : '') + '" role="switch" aria-checked="' + (off ? 'true' : 'false') + '" data-act="labs-ev-off" aria-label="No exam dates"></button>' +
      '</div>';
    if (off) return '<div class="setsub" style="margin-top:0">Exam dates</div>' + sw;

    let plan = '';
    if (info) {
      plan = '<div class="planline">' + ICON.calendar + '<div><div class="pl-main">' + core.esc(info.label + ' ' + evWhen(info.days)) + ' · ' + core.esc(evDateLabel(info.ev.date)) + '</div>' +
        '<div class="pl-sub">' + (core.Pace.goal().mode === 'auto' ? 'Daily goal, sized to the time left: ' : 'Your daily goal: ') + tgt + ' questions a day.</div></div></div>';
    } else if (all.length) {
      plan = '<p class="setnote">Every event so far is in the past. Add the next one, or leave it — nothing is shown while there is nothing coming up.</p>';
    } else {
      plan = '<p class="setnote">No events yet. Add a quiz, midterm or final to get a countdown and a daily goal that fits the time left.</p>';
    }

    return (
      '<div class="setsub" style="margin-top:0">Exam dates</div>' +
      sw + plan +
      '<div class="evhead"><div class="setsub" style="margin:0">Events</div>' +
      (evEdit ? '' : '<button type="button" class="btn sm" data-act="labs-ev-new">' + ICON.plus + ' Add event</button>') + '</div>' +
      (evEdit === 'new' ? evFormHTML() : '') +
      (upcoming.length ? '<ul class="evlist">' + upcoming.map(e => evEdit === e.id ? '<li class="evrow ev-editing-wrap">' + evFormHTML() + '</li>' : evRowHTML(e, false)).join('') + '</ul>' : '') +
      (past.length ? '<div class="setsub evpast">Past</div><ul class="evlist">' + past.map(e => evEdit === e.id ? '<li class="evrow ev-editing-wrap">' + evFormHTML() + '</li>' : evRowHTML(e, true)).join('') + '</ul>' : '') +
      (!all.length && !evEdit ? '' : '') +
      '<p class="setnote">Dates stay on this device. They travel in a backup file, not in sync.</p>'
    );
  }

  function studySubHTML() {
    const u = core.U();
    const prShuf = !!(u.pr && u.pr.shuf);
    const backOn = u.back === true;
    const shufO = u.shufO !== false;
    const vibOn = u.vib !== false;

    return (
      '<div class="setsub" style="margin-top:0">Review cadence</div>' +
      '<div class="setrow">' +
      '<div class="grow"><div class="st">Bring solid questions back</div><div class="sd">Solid questions come back after 3, 7, 16, then 35 days and join today\'s set.</div></div>' +
      '<button type="button" class="tgl' + (backOn ? ' on' : '') + '" role="switch" aria-checked="' + (backOn ? 'true' : 'false') + '" data-act="set-back" aria-label="Bring solid questions back"></button>' +
      '</div>' +
      '<div class="setsub">Shuffling</div>' +
      '<div class="setrow">' +
      '<div class="grow"><div class="st">Shuffle answer options</div><div class="sd">Randomise A/B/C/D order consistently per session so you learn the idea, not the letter.</div></div>' +
      '<button type="button" class="tgl' + (shufO ? ' on' : '') + '" role="switch" aria-checked="' + (shufO ? 'true' : 'false') + '" data-act="set-shufo" aria-label="Shuffle answer options"></button>' +
      '</div>' +
      '<div class="setrow">' +
      '<div class="grow"><div class="st">Shuffle practice questions</div><div class="sd">Mix questions within each priority tier rather than following chapter order.</div></div>' +
      '<button type="button" class="tgl' + (prShuf ? ' on' : '') + '" role="switch" aria-checked="' + (prShuf ? 'true' : 'false') + '" data-act="labs-pr-shuf" aria-label="Shuffle practice questions"></button>' +
      '</div>' +
      '<div class="setrow">' +
      '<div class="grow"><div class="st">Shuffle order now</div><div class="sd">Generate a fresh question seed (' + (u.prSeed || 1) + ') and re-order your Practice queue.</div></div>' +
      '<button type="button" class="btn sm" data-act="labs-pr-reseed">Shuffle again</button>' +
      '</div>' +
      '<div class="setsub">Touch feedback</div>' +
      '<div class="setrow">' +
      '<div class="grow"><div class="st">Vibration on check</div><div class="sd">Subtle haptic pulse when grading answers on supported mobile devices.</div></div>' +
      '<button type="button" class="tgl' + (vibOn ? ' on' : '') + '" role="switch" aria-checked="' + (vibOn ? 'true' : 'false') + '" data-act="set-vib" aria-label="Vibration on check"></button>' +
      '</div>'
    );
  }

  function scopeSubHTML() {
    const s = core.Settings;
    const chs = s ? s.chapters() : [];
    const types = s ? s.types() : [];
    const srcs = s ? s.sources() : [];

    let html = '<div class="setsub" style="margin-top:0">Chapters</div>';
    if (chs.length) {
      html += '<p class="setnote">Off chapters stay out of Today, Practice, Mock and Flashcards. Keep at least one on.</p>';
      html += chs.map(ch => (
        '<div class="setrow' + (ch.on ? '' : ' off') + '">' +
        '<div class="grow"><div class="st">Ch ' + core.esc(ch.n) + ' · ' + core.esc(ch.title) + '</div>' +
        '<div class="sd">' + (ch.qCount ? ch.qCount + ' questions' : 'Notes only') + (ch.pages ? ' · pp. ' + core.esc(ch.pages) : '') + '</div></div>' +
        '<button type="button" class="tgl' + (ch.on ? ' on' : '') + '" role="switch" aria-checked="' + (ch.on ? 'true' : 'false') + '" data-act="set-ch" data-ch="' + core.esc(ch.id) + '" aria-label="Include Chapter ' + core.esc(ch.n) + '"></button>' +
        '</div>'
      )).join('');
    } else {
      html += '<p class="setnote">No chapters found in this course.</p>';
    }

    if (types.length > 1) {
      html += '<div class="setsub">Question types</div>';
      html += types.map(t => (
        '<div class="setrow' + (t.on ? '' : ' off') + '">' +
        '<div class="grow"><div class="st">' + core.esc(t.label) + '</div><div class="sd">' + t.n + ' in active chapters</div></div>' +
        '<button type="button" class="tgl' + (t.on ? ' on' : '') + '" role="switch" aria-checked="' + (t.on ? 'true' : 'false') + '" data-act="set-type" data-v="' + core.esc(t.id) + '" aria-label="Include ' + core.esc(t.label) + '"></button>' +
        '</div>'
      )).join('');
    } else if (types.length === 1) {
      html += '<div class="setsub">Question types</div><p class="setnote">This course contains ' + core.esc(types[0].label) + ' checks only.</p>';
    }

    if (srcs.length > 1) {
      html += '<div class="setsub">Sources</div>';
      html += srcs.map(src => (
        '<div class="setrow' + (src.on ? '' : ' off') + '">' +
        '<div class="grow"><div class="st">' + core.esc(src.label) + '</div><div class="sd">' + (src.desc ? core.esc(src.desc) + ' · ' : '') + src.done + '/' + src.n + ' done' + (src.acc != null ? ' · ' + src.acc + '% acc' : '') + '</div></div>' +
        '<button type="button" class="tgl' + (src.on ? ' on' : '') + '" role="switch" aria-checked="' + (src.on ? 'true' : 'false') + '" data-act="set-src" data-v="' + core.esc(src.id) + '" aria-label="Include ' + core.esc(src.label) + '"></button>' +
        '</div>'
      )).join('');
    }

    return html;
  }

  function aboutSubHTML() {
    const c = C();
    const u = core.U();
    const s = core.Settings;
    const syncInfo = syncModeAndCopy();
    const rows = [
      ['Course', c.title || c.id || 'Revision'],
      ['Code', c.code || c.id || '—'],
      ['Engine', 'v' + ((s && s.version) || '')],
      ['Questions', String((c.questions || []).length)],
      [c.sections && c.sections.length ? 'Sections' : 'Chapters', String(sectionsList().length)],
      ['Exam dates', datesMode() === 'off' ? 'Off' : (examInfo() ? examInfo().label + ' · ' + examInfo().ev.date : 'None coming up')],
      ['Sync server', syncInfo.st.ep ? 'Configured' : 'Not configured']
    ];
    if (c.updated || c.build) rows.push(['Build', [c.updated, c.build].filter(Boolean).join(' · ')]);

    return (
      '<div class="setsub" style="margin-top:0">Course &amp; engine</div>' +
      '<div class="aboutmeta">' +
      rows.map(r => '<div><span>' + core.esc(r[0]) + '</span><b>' + core.esc(r[1]) + '</b></div>').join('') +
      '</div>' +
      (creditsInfo().any ? '<div class="setsub">Course credits</div><div class="f-scope f-about">' + creditsListHTML() + '</div>' : '') +
      (showKit() ? '<div class="setsub">Revision Kit</div><div class="setrow"><div class="grow"><div class="st">Built with Revision Kit</div><div class="sd">Free and open source. Give your AI agent your slides, notes and past papers, and it builds an app like this one.</div></div>' + kitLink('btn sm') + core.ICO['github-logo'] + ' GitHub</a></div>' : '') +
      '<p class="set-foot-note">All study progress is saved locally in this browser first. Cross-device sync and JSON export are optional and never send data to third parties.</p>'
    );
  }

  function resetSubHTML() {
    const s = core.Settings;
    const scopes = s ? s.resetScopes() : [];
    const armed = s && s.resetArm ? s.resetArm() : false;

    const scopeRows = scopes.map(sc => {
      const isArmed = armed === sc.k;
      return (
        '<div class="setrow">' +
        '<div class="grow"><div class="st">' + core.esc(sc.t) + '</div><div class="sd">' + (sc.n ? sc.n + ' recorded' : 'Nothing recorded') + '</div></div>' +
        '<div class="row">' +
        (isArmed ? '<button type="button" class="btn sm ghost" data-act="labs-reset-cancel">Cancel</button>' : '') +
        '<button type="button" class="btn sm' + (isArmed ? ' primary' : '') + '" data-act="reset-one" data-k="' + core.esc(sc.k) + '"' + (sc.n ? '' : ' disabled') + '>' + (isArmed ? 'Confirm' : 'Clear') + '</button>' +
        '</div>' +
        '</div>'
      );
    }).join('');

    const allArmed = armed === true;
    return (
      '<div class="setsub" style="margin-top:0">Scoped resets</div>' +
      '<p class="setnote">Clear one category without touching the rest of your progress. Each action requires two taps.</p>' +
      (scopeRows || '<p class="setnote">No progress recorded yet.</p>') +
      '<div class="dangerbox">' +
      '<div class="st danger">Erase all progress</div>' +
      '<div class="sd">Clears every answer, flag, flashcard rating, reading mark and mock result for this course' + (core.U().sync && core.U().sync.code ? ', on every synced device' : '') + '. Your exam dates, settings and sync code stay.</div>' +
      '<div class="row" style="margin-top:0.625rem">' +
      '<button type="button" class="btn sm danger" data-act="reset">' + (allArmed ? 'Tap again to erase everything' : 'Erase all progress') + '</button>' +
      (allArmed ? '<button type="button" class="btn sm ghost" data-act="labs-reset-cancel">Cancel</button>' : '') +
      '</div>' +
      '</div>'
    );
  }

  function settingsDetailHTML(id) {
    if (id === 'sync') return syncSubHTML();
    if (id === 'exam') return examSubHTML();
    if (id === 'study') return studySubHTML();
    if (id === 'scope') return scopeSubHTML();
    if (id === 'about') return aboutSubHTML();
    if (id === 'reset') return resetSubHTML();
    return syncSubHTML();
  }

  function bindSheetDrag(body) {
    if (!body || body.dataset.dragBound === '1') return;
    body.dataset.dragBound = '1';
    let sy = 0;
    let dy = 0;
    let tracking = false;

    const finishDrag = () => {
      if (!tracking) return;
      tracking = false;
      body.style.transition = '';
      body.style.transform = '';
      if (dy > 75 && core.closeOv) core.closeOv();
      dy = 0;
    };

    body.addEventListener('pointerdown', e => {
      if (window.innerWidth >= 700) return;
      if (e.target.closest('button,input,select,textarea,a,label')) return;
      const hd = e.target.closest('.sheet-h,.sheetgrab');
      if (!hd) return;
      sy = e.clientY;
      dy = 0;
      tracking = true;
      body.style.transition = 'none';
      try { body.setPointerCapture(e.pointerId); } catch (_) {}
    }, { passive: true });

    body.addEventListener('pointermove', e => {
      if (!tracking) return;
      dy = Math.max(0, e.clientY - sy);
      body.style.transform = dy ? 'translateY(' + dy + 'px)' : '';
    }, { passive: true });

    body.addEventListener('pointerup', finishDrag);
    body.addEventListener('pointercancel', finishDrag);
    body.addEventListener('lostpointercapture', finishDrag);
    window.addEventListener('blur', finishDrag);
  }

  function drawSettings() {
    const body = document.getElementById('setBody');
    if (setSub === 'appearance') setSub = '';      /* colour, theme and size sit at the top of Settings now */
    if (!enabled() || !hasSections()) {
      if (body) {
        body.classList.remove('setp', 'labs-setp');
        delete body.dataset.sub;
        body.style.transform = '';
      }
      return false;
    }
    if (!body || !core.Settings) return false;

    syncResetState();

    const ov = document.getElementById('ovSet');
    const activeEl = document.activeElement;
    const preserveSyncIn = activeEl && activeEl.id === 'syncIn' ? {
      val: activeEl.value,
      ss: activeEl.selectionStart,
      se: activeEl.selectionEnd
    } : null;

    /* a redraw keeps the student's place: scroll position and the control they just used */
    const place = body.dataset.sub === setSub && body.querySelector('.set-cols') ? {
      y: (body.querySelector(setSub ? '.setbody' : '.set-scroll') || {}).scrollTop || 0,
      key: activeEl && body.contains(activeEl) && activeEl.dataset ? JSON.stringify(Object.assign({}, activeEl.dataset)) : ''
    } : null;
    body.classList.add('setp', 'labs-setp');
    body.dataset.sub = setSub;

    const groups = settingsGroups();
    if (!groups.some(g => g.id === setGroup)) setGroup = 'sync';
    if (setSub && !groups.some(g => g.id === setSub)) setSub = body.dataset.sub = '';
    const curId = setSub || setGroup;
    const curGroup = groups.find(g => g.id === curId) || groups[0];
    const classicOn = typeof core.U().classic === 'boolean' ? core.U().classic : (C().layout === 'classic');

    const railCls = 'set-rail' + (setSlideDir === 'back' ? ' slide-back' : '');
    const detCls = 'set-detail' + (setSlideDir === 'fwd' ? ' slide-fwd' : '');
    setSlideDir = '';

    const labsRow = (
      '<div class="setsep"></div>' +
      '<div class="setsep-lbl">Layout</div>' +
      '<div class="setrow labs-set-labs labs-set-classic">' +
      '<div class="grow"><div class="st">Classic layout</div><div class="sd">Use the older layout.</div></div>' +
      '<button type="button" class="tgl' + (classicOn ? ' on' : '') + '" role="switch" aria-checked="' + (classicOn ? 'true' : 'false') + '" data-act="set-classic" aria-label="Classic layout"></button>' +
      '</div>'
    );

    const railHTML = (
      '<div class="' + railCls + '">' +
      '<div class="sheet-h set-head">' +
      '<div class="sh"><h2>Settings</h2></div>' +
      '<button type="button" class="iconbtn" data-act="close" aria-label="Close">' + ICON.close + '</button>' +
      '</div>' +
      '<div class="set-scroll">' + settingsTopHTML() +
      '<div class="setlist">' +
      groups.map(g => (
        '<button type="button" class="setitem' + (g.danger ? ' is-danger' : '') + '" data-act="labs-set-go" data-id="' + core.esc(g.id) + '">' +
        '<span class="setitem-ic">' + g.icon + '</span>' +
        '<span class="setitem-tx">' +
        '<span class="setitem-t"><span>' + core.esc(g.title) + '</span>' + (g.dot ? '<span class="setitem-dot ' + g.dot + '" aria-hidden="true"></span>' : '') + '</span>' +
        '<span class="setitem-s">' + core.esc(g.sub) + '</span>' +
        '</span>' +
        '<span class="setitem-arw">' + ICON.more + '</span>' +
        '</button>'
      )).join('') +
      labsRow +
      '</div></div>' +
      '</div>'
    );

    const detHTML = (
      '<div class="' + detCls + '">' +
      '<div class="sheet-h set-head set-subhead">' +
      '<button type="button" class="btn ghost sm setback" data-act="labs-set-back">' + ICON.arrowL + '<span>Back</span></button>' +
      '<div class="sh"><h2 id="setTitle">' + core.esc(curGroup.title) + '</h2></div>' +
      '<button type="button" class="iconbtn" data-act="close" aria-label="Close">' + ICON.close + '</button>' +
      '</div>' +
      '<div class="setbody">' + settingsDetailHTML(curGroup.id) + '</div>' +
      '</div>'
    );

    body.innerHTML = '<div class="sheetgrab" aria-hidden="true"></div><div class="set-cols">' + (setSub ? detHTML : railHTML) + '</div>';
    bindSheetDrag(body);
    if (place) {
      const sc = body.querySelector(setSub ? '.setbody' : '.set-scroll');
      if (sc) sc.scrollTop = place.y;
      const same = place.key && Array.from(body.querySelectorAll('[data-act]')).find(x => JSON.stringify(Object.assign({}, x.dataset)) === place.key);
      if (same && !same.disabled) same.focus({ preventScroll: true });
    }

    if (preserveSyncIn && (!ov || ov.classList.contains('on'))) {
      const sin = document.getElementById('syncIn');
      if (sin) {
        sin.value = preserveSyncIn.val;
        try {
          sin.focus({ preventScroll: true });
          if (preserveSyncIn.ss != null) sin.setSelectionRange(preserveSyncIn.ss, preserveSyncIn.se);
        } catch (_) {}
      }
    }
    return true;
  }

  function onSync() {
    if (!enabled() || !hasSections()) return;
    const ov = document.getElementById('ovSet');
    /* redraw only the parts that show sync; the rest of Settings has nothing to say about it */
    if (ov && ov.classList.contains('on') && (!setSub || setSub === 'sync' || setSub === 'about')) drawSettings();
  }

  function ensureBindings() {
    if (listenersBound) return;
    listenersBound = true;

    /* Capture Classic clicks so switching tabs clears Sections mode and Settings initializes subpage cleanly */
    document.addEventListener('click', e => {
      const g = e.target.closest('[data-act="gonotes"]');
      if (g && g.dataset.sec) pendingSecId = secCanon(g.dataset.sec);
      const sb = e.target.closest('[data-act="settings"],[data-act="exam-add"]');
      if (sb && enabled() && hasSections()) {
        const sub = sb.dataset.act === 'exam-add' ? 'exam' : (sb.dataset.sub || '');
        if (sub) {
          setGroup = sub;
          setSub = sub;
        } else {
          setSub = '';
        }
        setSlideDir = '';
        if (core.Settings) core.Settings.clearResetArm();
      }
      if (e.target.closest('#ovSet [data-act="close"], #ovSet .bd') || (e.target && e.target.id === 'ovSet')) {
        if (core.Settings) core.Settings.clearResetArm();
      }
      const tb = e.target.closest('[data-tab]');
      if (tb) {
        sectionsMode = false;
        quick5.open = false;
        if (tb.dataset.tab === 'mock') examSub = null;
        const u = core.U();
        if (enabled() && !u.labsStarted) {
          u.labsStarted = true;
          core.save();
        }
      }
    }, true);

    window.addEventListener('popstate', e => {
      if (!enabled() || !hasSections() || Setup.isOpen()) return;
      if (location.hash === '#sections' || (e.state && e.state.labsView === 'sections')) {
        sectionsMode = true;
        examSub = null;
        core.U().tab = 'home';
        render();
        e.stopImmediatePropagation();
      } else {
        sectionsMode = false;
        if (!location.hash || location.hash === '#') {
          examSub = null;
          pendingSecId = null;
        }
      }
    }, true);

    document.addEventListener('click', e => {
      if (!enabled() || !hasSections()) return;
      const b = e.target.closest('[data-act]');
      if (!b) return;
      const act = b.dataset.act;
      if (!act || !act.startsWith('labs-')) return;

      const qid = b.dataset.qid;
      const cid = b.dataset.cid;

      if (act === 'labs-sections') {
        openSectionsMap();
        return;
      }
      /* --- C6 Settings modal actions --- */
      if (act === 'labs-plan-edit') {
        /* the sheet hands over its history slot, so Back and Done both return to it */
        if (core.closeOv) core.closeOv(true);
        Setup.open({ edit: +b.dataset.step || 1, from: b.dataset.from });
        return;
      }
      if (act === 'labs-set-go' && b.dataset.id) {
        setGroup = b.dataset.id;
        setSub = b.dataset.id;
        setSlideDir = 'fwd';
        if (core.Settings) core.Settings.clearResetArm();
        drawSettings();
        { const t = document.querySelector('#setBody .setback'); if (t) t.focus({ preventScroll: true }); }
        return;
      }
      if (act === 'labs-set-back') {
        const was = setSub;
        setSub = '';
        setSlideDir = 'back';
        if (core.Settings) core.Settings.clearResetArm();
        drawSettings();
        const it = document.querySelector('#setBody .setitem[data-id="' + CSS.escape(was) + '"]');
        if (it) it.focus();
        return;
      }
      if (act && act.indexOf('labs-ev-') === 0) {
        const E = core.Events;
        const redraw = () => { drawSettings(); render(); };
        if (act === 'labs-ev-off') { E.setOff(!E.off()); evEdit = null; evDraft = null; evErr = ''; redraw(); return; }
        if (act === 'labs-ev-new') { evEdit = 'new'; evDraft = { kind: 'quiz', label: '', date: '', chapters: null }; evErr = ''; drawSettings(); return; }
        if (act === 'labs-ev-edit') {
          const ev = E.list().find(x => x.id === b.dataset.id);
          if (!ev) return;
          evEdit = ev.id; evDraft = { kind: ev.kind, label: ev.label, date: ev.date, chapters: ev.chapters ? ev.chapters.slice() : null }; evErr = '';
          drawSettings(); return;
        }
        if (act === 'labs-ev-cancel') { evEdit = null; evDraft = null; evErr = ''; drawSettings(); return; }
        if (act === 'labs-ev-del') {
          const ev = E.list().find(x => x.id === b.dataset.id);
          if (ev) E.remove(ev.id);
          if (evEdit === b.dataset.id) { evEdit = null; evDraft = null; }
          redraw();
          if (ev && core.toast) core.toast(E.name(ev) + ' removed');
          return;
        }
        if (!evDraft) return;
        if (act === 'labs-ev-kind') { evDraft.kind = b.dataset.kind; drawSettings(); return; }
        if (act === 'labs-ev-all') { evDraft.chapters = null; drawSettings(); return; }
        if (act === 'labs-ev-ch') {
          const cur = evDraft.chapters ? evDraft.chapters.slice() : [];
          const i = cur.indexOf(b.dataset.ch);
          if (i >= 0) cur.splice(i, 1); else cur.push(b.dataset.ch);
          const order = (C().chapters || []).map(c => c.id);
          cur.sort((a, c) => order.indexOf(a) - order.indexOf(c));
          evDraft.chapters = (cur.length && cur.length < order.length) ? cur : null;
          drawSettings(); return;
        }
        if (act === 'labs-ev-save') {
          if (!/^\d{4}-\d{2}-\d{2}$/.test(evDraft.date || '')) { evErr = 'Pick a date for this event.'; drawSettings(); const f = document.getElementById('evDate'); if (f) f.focus(); return; }
          if (evEdit === 'new') E.add(evDraft); else E.update(evEdit, evDraft);
          evEdit = null; evDraft = null; evErr = '';
          redraw();
          return;
        }
        return;
      }
      if (act === 'labs-pr-shuf') {
        const u = core.U();
        u.pr = u.pr || {};
        u.pr.shuf = !u.pr.shuf;
        if (core.Settings) core.Settings.reseedPr();
        else core.save();
        drawSettings();
        render();
        return;
      }
      if (act === 'labs-pr-reseed') {
        const u = core.U();
        u.pr = u.pr || {};
        u.pr.shuf = true;
        if (core.Settings) core.Settings.reseedPr();
        else core.save();
        core.toast('Practice order shuffled');
        drawSettings();
        render();
        return;
      }
      if (act === 'labs-reset-cancel') {
        if (core.Settings) core.Settings.clearResetArm();
        drawSettings();
        return;
      }
      if (!activeView) return;
      if (act === 'labs-dismiss-notice') {
        core.U().labsNoticeDismissed = true;
        core.save(true);
        render();
        return;
      }
      if (act === 'labs-resume') {
        core.U().labsStarted = true;
        switchSection(b.dataset.sec, { restoreResume: true });
        return;
      }
      if (act === 'labs-quick-start') {
        core.U().labsStarted = true;
        core.U().tab = 'home';
        sectionsMode = false;
        quick5.open = true;
        ensureQuick5Selection(true);
        core.save(true);
        render();
        window.scrollTo(0, 0);
        try { if (!location.hash || location.hash === '#') history.pushState({ tab: 'home', hash: '#home' }, '', '#home'); } catch (e) {}
        return;
      }
      if (act === 'labs-quick-close') {
        quick5.open = false;
        core.U().tab = 'home';
        sectionsMode = false;
        render();
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-q5-step') {
        const dir = parseInt(b.dataset.dir, 10) || 0;
        const nextIdx = quick5.idx + dir;
        if (nextIdx >= 0 && nextIdx <= quick5.qids.length) {
          quick5.idx = nextIdx;
          render();
          window.scrollTo(0, 0);
        }
        return;
      }
      if (act === 'labs-q5-fresh') {
        ensureQuick5Selection(true);
        render();
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-home') {
        quick5.open = false;
        const homeBtn = document.querySelector('.bnav [data-tab="home"], .rail [data-tab="home"], #spine [data-tab="home"]');
        if (homeBtn) homeBtn.click();
        return;
      }
      if (act === 'labs-tab') {
        quick5.open = false;
        const tabTarget = b.dataset.tabTarget;
        const tabBtn = tabTarget && document.querySelector('#spine [data-tab="' + CSS.escape(tabTarget) + '"], .bnav [data-tab="' + CSS.escape(tabTarget) + '"], .rail [data-tab="' + CSS.escape(tabTarget) + '"]');
        if (tabBtn) tabBtn.click();
        return;
      }
      if (act === 'labs-theme-toggle') {
        const railThemeBtn = document.querySelector('.rail [data-act="theme"]');
        if (railThemeBtn) railThemeBtn.click();
        refreshSpine();
        return;
      }
      if (act === 'labs-drawer-toggle') {
        setDrawerOpen(!drawerIsOpen());
        window.dispatchEvent(new Event('resize'));
        return;
      }
      if (act === 'labs-drawer-close') {
        setDrawerOpen(false);
        window.dispatchEvent(new Event('resize'));
        const db = document.getElementById('labs-drawer-btn');
        if (db && db.offsetParent) db.focus();
        return;
      }
      if (act === 'labs-sec') {
        const fromSpine = !!b.closest('#spine');
        switchSection(b.dataset.sec, { focus: fromSpine ? 'spine' : 'page' });
        return;
      }
      if (act === 'labs-jump') {
        jumpToZone(b.dataset.to);
        return;
      }
      if (act === 'labs-jump-beat') {
        jumpToBeat(b.dataset.beat);
        return;
      }
      if (act === 'labs-done') {
        markDone();
        return;
      }
      if (act === 'labs-pick' && qid) {
        const q = findQuestion(qid);
        if (!q) return;
        const oi = parseInt(b.dataset.oi, 10);
        if (activeView === 'mock') {
          const m = activeMock();
          if (!m || m.done) return;
          if (m.resp[qid] === oi) delete m.resp[qid];
          else m.resp[qid] = oi;
          core.save();
          refreshQuestionCard(qid);
          return;
        }
        const pq = core.P().q && core.P().q[qid];
        if (pq && pq.r != null && !RETRY_Q[qid]) return;
        const r = core.grade(q, oi);
        submitResult(q, oi, r, false);
        return;
      }
      if (act === 'labs-tog' && qid) {
        const q = findQuestion(qid);
        if (!q) return;
        const oi = parseInt(b.dataset.oi, 10);
        if (activeView === 'mock') {
          const m = activeMock();
          if (!m || m.done) return;
          const cur = Array.isArray(m.resp[qid]) ? m.resp[qid].slice() : [];
          const ix = cur.indexOf(oi);
          if (ix >= 0) cur.splice(ix, 1);
          else cur.push(oi);
          cur.sort((a, b2) => a - b2);
          if (cur.length) m.resp[qid] = cur;
          else delete m.resp[qid];
          core.save();
          refreshQuestionCard(qid);
          return;
        }
        const pq = core.P().q && core.P().q[qid];
        if (pq && pq.r != null && !RETRY_Q[qid]) return;
        const cur = Array.isArray(DRAFT[qid]) ? DRAFT[qid].slice() : [];
        const ix = cur.indexOf(oi);
        if (ix >= 0) cur.splice(ix, 1);
        else cur.push(oi);
        cur.sort((a, b2) => a - b2);
        DRAFT[qid] = cur;
        refreshQuestionCard(qid);
        return;
      }
      if (act === 'labs-mv' && qid) {
        const q = findQuestion(qid);
        if (!q) return;
        const pos = parseInt(b.dataset.pos, 10);
        const dir = parseInt(b.dataset.dir, 10);
        const np = pos + dir;
        if (activeView === 'mock') {
          const m = activeMock();
          if (!m || m.done) return;
          const cur = Array.isArray(m.resp[qid]) ? m.resp[qid].slice() : defaultOrder(q);
          if (np >= 0 && np < cur.length) {
            const tmp = cur[pos]; cur[pos] = cur[np]; cur[np] = tmp;
            m.resp[qid] = cur;
            core.save();
            refreshQuestionCard(qid);
          }
          return;
        }
        const pq = core.P().q && core.P().q[qid];
        if (pq && pq.r != null && !RETRY_Q[qid]) return;
        const cur = Array.isArray(DRAFT[qid]) ? DRAFT[qid].slice() : defaultOrder(q);
        if (np >= 0 && np < cur.length) {
          const tmp = cur[pos]; cur[pos] = cur[np]; cur[np] = tmp;
          DRAFT[qid] = cur;
          refreshQuestionCard(qid);
        }
        return;
      }
      if (act === 'labs-check' && qid) {
        submitQuestion(qid);
        return;
      }
      if (act === 'labs-sol' && qid) {
        const q = findQuestion(qid);
        if (!q) return;
        submitResult(q, { sol: 1 }, 0, true);
        return;
      }
      if (act === 'labs-step' && qid) {
        const q = findQuestion(qid);
        if (!q || !Array.isArray(q.steps) || !q.steps.length) return;
        const pq = core.P().q && core.P().q[qid];
        if (pq && pq.r != null) return;
        const seen = Math.min((STEPS_OPEN[qid] || 0) + 1, q.steps.length);
        STEPS_OPEN[qid] = seen;
        const card = b.closest('.qcard');
        if (!card) return;
        let list = card.querySelector('.steps[data-steps-for="' + CSS.escape(qid) + '"]');
        if (!list) {
          list = document.createElement('ol');
          list.className = 'steps live';
          list.dataset.stepsFor = qid;
          const actRow = card.querySelector('.qact');
          if (actRow) actRow.after(list); else card.appendChild(list);
        }
        list.innerHTML = q.steps.slice(0, seen).map(s => '<li><span>' + s + '</span></li>').join('');
        if (seen >= q.steps.length) {
          b.remove();
          list.setAttribute('tabindex', '-1');
          list.focus();
        } else {
          b.textContent = 'Show a step (' + (seen + 1) + ' of ' + q.steps.length + ')';
        }
        return;
      }
      if (act === 'labs-wrev' && qid) {
        WRITTEN_REV[qid] = true;
        refreshQuestionCard(qid);
        return;
      }
      if (act === 'labs-wrate' && qid) {
        const q = findQuestion(qid);
        if (!q) return;
        const ta = document.querySelector('[data-act="labs-txt"][data-qid="' + CSS.escape(qid) + '"]');
        const txt = (ta ? ta.value : (DRAFT[qid] && DRAFT[qid].txt) || '').trim();
        const r = parseFloat(b.dataset.r);
        submitResult(q, { txt, r }, r, false);
        return;
      }
      if (act === 'labs-retry' && qid) {
        RETRY_Q[qid] = true;
        delete DRAFT[qid];
        delete WRITTEN_REV[qid];
        delete PEEK_OPEN[qid];
        delete STEPS_OPEN[qid];
        delete NUM_ERR[qid];
        refreshQuestionCard(qid);
        return;
      }
      if (act === 'labs-method-drill') {
        const mc = methodChoiceInfo();
        if (!mc) return;
        const f = practF();
        if (isMethodDrillActive(mc)) {
          f.skills = null;
        } else {
          f.skills = new Set(mc.skills);
          pract.door = 'continue';
        }
        practSave();
        practSanitize();
        practRefreshLive();
        return;
      }
      if (act === 'labs-door') {
        const door = b.dataset.door;
        if (door === 'continue' || door === 'weak' || door === 'mistakes') {
          const u = core.U();
          if (u.pr && u.pr.set) {
            u.pr.set = null;
            core.save();
          }
          pract.door = door;
          ensurePract(false, false);
          render();
        }
        return;
      }
      if (act === 'labs-f-open') {
        const wasOpen = !!document.querySelector('.fpop[data-kind="' + b.dataset.kind + '"]');
        if (wasOpen) fpopClose(); else fpopOpen(b.dataset.kind);
        return;
      }
      if (act === 'labs-f-done') {
        fpopClose();
        return;
      }
      if (act === 'labs-f-all' || act === 'labs-f-none') {
        if (!fpop) return;
        fpop.draft = new Set(act === 'labs-f-all' ? practAllKeys(fpop.kind) : []);
        document.querySelectorAll('.fpop input[data-act="labs-f-item"]').forEach(i => { i.checked = fpop.draft.has(i.dataset.key); });
        fpopApply();
        return;
      }
      if (act === 'labs-clear-filter') {
        fpopClose(true);
        FKINDS.forEach(k => { practF()[k] = null; });
        pract.filter = '';
        practSave();
        pract.idx[pract.door] = 0;
        ensurePract(true, false);
        render();
        return;
      }
      if (act === 'labs-prev-q') {
        stepPractise(-1);
        return;
      }
      if (act === 'labs-next-q') {
        stepPractise(1);
        return;
      }
      if (act === 'labs-rebuild-queue') {
        ensurePract(true, false);
        pract.idx[pract.door] = 0;
        render();
        return;
      }
      if (act === 'labs-back-pract') {
        const u = core.U();
        if (u.pr) u.pr.set = null;
        core.save();
        render();
        try { history.pushState({ tab: 'practice', hash: '#practice' }, '', '#practice'); } catch (e) {}
        return;
      }
      if (act === 'labs-open-sec' && b.dataset.sec) {
        const u = core.U();
        if (u.pr) u.pr.set = null;
        if (b.dataset.beat) pendingBeatId = b.dataset.beat;
        switchSection(b.dataset.sec, { focus: 'page' });
        return;
      }
      if (act === 'labs-pre-unsure' && qid) {
        const pf = core.P().q && core.P().q[qid];
        const on = !(UNSURE_Q[qid] || (pf && pf.f));
        if (on) UNSURE_Q[qid] = true; else delete UNSURE_Q[qid];
        setQuestionFlag(qid, on);
        core.save(true);
        refreshQuestionCard(qid);
        return;
      }
      if (act === 'labs-unsure' && qid) {
        const pq = core.P().q;
        if (pq && pq[qid] && pq[qid].r != null) {
          const x = pq[qid];
          const turnOn = !(x.g || x.f);
          if (!turnOn && !x.g) {
            /* only the review mark was set (an older Flag): clear it */
          } else if (turnOn && x.g) {
            /* already guessed */
          } else if (!x.g) {
            GUESS_UNDO[qid] = { k: x.k, l: x.l ? 1 : 0, lt: x.lt || 0, g: x.g || 0 };
            x.g = 1;
            if (x.r === 1) x.k = 1;
            delete x.l;
            delete x.lt;
            x.t = core.now();
          } else if (GUESS_UNDO[qid]) {
            const prev = GUESS_UNDO[qid];
            delete GUESS_UNDO[qid];
            x.g = prev.g;
            x.k = prev.k;
            if (prev.l) x.l = 1;
            else delete x.l;
            if (prev.lt) x.lt = prev.lt;
            else delete x.lt;
            x.t = core.now();
          } else {
            x.g = 0;
            x.t = core.now();
          }
          setQuestionFlag(qid, turnOn);
          core.save(true);
          refreshQuestionCard(qid);
        }
        return;
      }
      if (act === 'labs-flag' && qid) {
        if (activeView === 'mock') {
          const m = activeMock();
          if (m) {
            m.flags = m.flags || {};
            m.flags[qid] = !m.flags[qid];
            core.save();
            refreshQuestionCard(qid);
          }
          return;
        }
        setQuestionFlag(qid, !(core.P().q && core.P().q[qid] && core.P().q[qid].f));
        core.save(true);
        refreshQuestionCard(qid);
        return;
      }
      /* --- C5 Exam, Mock, Cram, Papers, Frameworks, Essay actions --- */
      if (act === 'labs-pract-ch' && b.dataset.ch) {
        const u = core.U();
        if (u.pr) u.pr.set = null;
        pract.door = 'continue';
        pract.filter = 'ch:' + b.dataset.ch;
        pract.idx.continue = 0;
        u.tab = 'practice';
        core.save();
        render();
        try { history.pushState({ tab: 'practice', hash: '#practice' }, '', '#practice'); } catch (e) {}
        return;
      }
      if (act === 'labs-exam-method') {
        const mc = methodChoiceInfo();
        if (!mc) return;
        const u = core.U();
        if (u.pr) u.pr.set = null;
        examSub = null;
        FKINDS.forEach(k => { practF()[k] = null; });
        practF().skills = new Set(mc.skills);
        pract.filter = '';
        pract.door = 'continue';
        pract.idx.continue = 0;
        practSave();
        practSanitize();
        u.tab = 'practice';
        core.save();
        render();
        try { history.pushState({ tab: 'practice', hash: '#practice' }, '', '#practice'); } catch (e) {}
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-exam-sub') {
        examSub = b.dataset.sub || null;
        const tabMap = { cram: 'formulas', papers: 'papers', frameworks: 'frameworks', essay: 'essay' };
        const nextTab = (examSub && tabMap[examSub]) || 'mock';
        const u = core.U();
        if (nextTab === 'papers') u.pp = null;
        if (nextTab === 'frameworks') u.fw = null;
        u.tab = nextTab;
        core.save();
        render();
        try { history.pushState({ tab: nextTab, hash: '#' + nextTab }, '', '#' + nextTab); } catch (e) {}
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-exam-back') {
        examSub = null;
        core.U().tab = 'mock';
        core.save();
        render();
        try { history.pushState({ tab: 'mock', hash: '#mock' }, '', '#mock'); } catch (e) {}
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-mk-ch') {
        const cfg = core.Mock.cfg();
        const id = b.dataset.ch;
        const nextCh = cfg.ch.slice();
        const ix = nextCh.indexOf(id);
        if (ix >= 0) {
          if (nextCh.length > 1) nextCh.splice(ix, 1);
        } else {
          nextCh.push(id);
        }
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { ch: nextCh });
        core.save();
        mockOptsChanged();
        return;
      }
      if (act === 'labs-mk-n') {
        const v = b.dataset.v;
        if (v === 'custom') {
          mockCustN = true;
          const cfg = core.Mock.cfg();
          const nextN = (cfg.n !== 'all' && [10, 20, 30, 50].indexOf(+cfg.n) < 0) ? Math.max(1, +cfg.n || 5) : 5;
          core.U().mockCfg = Object.assign({}, core.U().mockCfg, { n: nextN });
        } else {
          mockCustN = false;
          core.U().mockCfg = Object.assign({}, core.U().mockCfg, { n: v === 'all' ? 'all' : Math.max(1, parseInt(v, 10) || 20) });
        }
        core.save();
        mockOptsChanged();
        return;
      }
      if (act === 'labs-mk-time') {
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { time: b.dataset.v });
        core.save();
        mockOptsChanged();
        return;
      }
      if (act === 'labs-mk-w') {
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { written: b.dataset.v === '1' });
        core.save();
        mockOptsChanged();
        return;
      }
      if (act === 'labs-mk-dup') {
        const cfg = core.Mock.cfg();
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { skipDup: !cfg.skipDup });
        core.save();
        mockOptsChanged();
        return;
      }
      if (act === 'labs-mk-opts') {
        if (isPhoneW()) {
          mockOptsOpen = false;
          openMockSheet();
        } else {
          mockOptsOpen = !mockOptsOpen;
          render();
        }
        return;
      }
      if (act === 'labs-mk-start') {
        if (mkOptSheetOpen()) core.closeOv(true);
        mockOptsOpen = false;
        mockIdx = 0;
        mockShowAll = false;
        mockResFilter = 'all';
        mockReviewOpen = {};
        examSub = null;
        core.Mock.start();
        return;
      }
      if (act === 'labs-mk-step') {
        stepMock(parseInt(b.dataset.dir, 10) || 0);
        return;
      }
      if (act === 'labs-mk-grid') {
        openMockGrid();
        return;
      }
      if (act === 'labs-mk-jump') {
        const ix = parseInt(b.dataset.i, 10);
        if (!isNaN(ix)) mockIdx = ix;
        if (core.closeOv && document.querySelector('#ovMkGrid.on')) core.closeOv();
        render();
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-mk-quit') {
        if (!b.dataset.sure) {
          b.dataset.sure = '1';
          b.textContent = 'Tap to abandon';
          setTimeout(() => {
            if (b.isConnected) {
              delete b.dataset.sure;
              b.textContent = 'Abandon';
            }
          }, 4000);
          return;
        }
        clearMockTimer();
        if (core.closeOv && document.querySelector('#ovMkGrid.on')) core.closeOv();
        core.U().mock = null;
        mockIdx = 0;
        core.save();
        render();
        return;
      }
      if (act === 'labs-mk-submit') {
        const m = activeMock();
        if (!m || m.done) return;
        const qs = mockQuestions(m);
        const left = qs.filter(q => !core.answered(q, m.resp[q.id])).length;
        if (left && !b.dataset.sure) {
          b.dataset.sure = '1';
          b.textContent = 'Finish with ' + left + ' blank?';
          setTimeout(() => {
            if (b.isConnected) {
              delete b.dataset.sure;
              b.textContent = b.closest('.mockbar') ? 'Finish' : 'Finish exam';
            }
          }, 4000);
          return;
        }
        clearMockTimer();
        if (core.closeOv && document.querySelector('#ovMkGrid.on')) core.closeOv();
        mockShowAll = false;
        mockResFilter = 'all';
        mockReviewOpen = {};
        core.Mock.finish(false);
        render();
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-mk-new') {
        clearMockTimer();
        core.U().mock = null;
        examSub = null;
        mockIdx = 0;
        core.save();
        render();
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-mk-regrade') {
        regradeMock();
        return;
      }
      if (act === 'labs-mk-rfilt') {
        mockResFilter = b.dataset.v || 'all';
        render();
        return;
      }
      if (act === 'labs-mk-showall') {
        mockShowAll = !mockShowAll;
        render();
        return;
      }
      if (act === 'labs-mk-rrow' && qid) {
        mockReviewOpen[qid] = !mockReviewOpen[qid];
        render();
        return;
      }
      if (act === 'labs-mk-rjump' && qid) {
        mockResFilter = 'all';
        mockReviewOpen[qid] = true;
        render();
        const el = document.getElementById('labs-mk-rq-' + qid);
        if (el) el.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'start' });
        return;
      }
      if (act === 'labs-mk-wrate' && qid) {
        const m = activeMock();
        const q = findQuestion(qid);
        if (!m || !m.done || !q) return;
        const rv = parseFloat(b.dataset.r);
        const resp = Object.assign({}, m.resp[qid] || { txt: '' }, { r: rv });
        m.resp[qid] = resp;
        core.record(q, resp, rv, false);
        core.Mock.log();
        core.toast('Written mark updated');
        render();
        return;
      }
      if (act === 'labs-mk-guess' && qid) {
        const m = activeMock();
        const q = findQuestion(qid);
        if (!m || !m.done || !q) return;
        m.guess = m.guess || {};
        m.guess[qid] = !m.guess[qid];
        const pq = core.P().q && core.P().q[qid];
        if (pq) {
          if (m.guess[qid]) {
            mockGuessUndo[qid] = { k: pq.k, g: pq.g || 0 };
            pq.g = 1;
            if (pq.r === 1) pq.k = 1;
          } else if (mockGuessUndo[qid]) {
            pq.g = mockGuessUndo[qid].g;
            pq.k = mockGuessUndo[qid].k;
            delete mockGuessUndo[qid];
          } else {
            pq.g = 0;
          }
          pq.t = core.now();
        }
        core.save(true);
        refreshQuestionCard(qid);
        return;
      }
      if (act === 'labs-cram-ch') {
        cramWeak = false;
        cramCh = b.dataset.ch || 'all';
        render();
        return;
      }
      if (act === 'labs-cram-weak') {
        cramWeak = !cramWeak;
        render();
        return;
      }
      if (act === 'labs-cram-tab') {
        cramTab = b.dataset.ctab || 'formulas';
        cramRefreshList();
        cramMeasure();
        return;
      }
      if (act === 'labs-cram-symhide') {
        cramHideMean = !cramHideMean;
        Object.keys(SYM_SHOWN).forEach(k => { delete SYM_SHOWN[k]; });
        const host = document.getElementById('cram-list');
        if (host) host.innerHTML = cramPanelsHTML(cramData());
        const again = document.querySelector('#cp-symbols [data-act="labs-cram-symhide"]');
        if (again) again.focus();
        return;
      }
      if (act === 'labs-cram-sym') {
        const i = Number(b.dataset.i);
        const on = b.getAttribute('aria-expanded') !== 'true';
        SYM_SHOWN[i] = on;
        b.setAttribute('aria-expanded', String(on));
        const t = b.querySelector('.symt');
        if (t) t.textContent = on ? 'Hide' : 'Show';
        const rev = b.parentNode && b.parentNode.querySelector('.sy-rev');
        if (rev) rev.hidden = !on;
        return;
      }
      if (act === 'labs-pp-open') {
        const id = b.dataset.id;
        core.U().pp = id;
        core.U().tab = 'papers';
        examSub = 'papers';
        ppResetArm = false;
        core.save();
        render();
        try { history.pushState({ tab: 'papers', hash: '#papers/' + encodeURIComponent(id) }, '', '#papers/' + encodeURIComponent(id)); } catch (e) {}
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-pp-back') {
        core.U().pp = null;
        core.U().tab = 'papers';
        examSub = 'papers';
        ppResetArm = false;
        core.save();
        render();
        try { history.pushState({ tab: 'papers', hash: '#papers' }, '', '#papers'); } catch (e) {}
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-pp-sit') {
        const p = getPapers().find(x => x.id === b.dataset.id);
        if (p) {
          examSub = null;
          mockIdx = 0;
          core.Mock.startIds(p.qs, p.minutes, (p.group ? p.group + ' — ' : '') + p.title);
        }
        return;
      }
      if (act === 'labs-pp-exam') {
        const p = getPapers().find(x => x.id === core.U().pp);
        if (p) {
          examSub = null;
          mockIdx = 0;
          core.Mock.startIds(p.qs, p.minutes, (p.group ? p.group + ' — ' : '') + p.title);
        }
        return;
      }
      if (act === 'labs-pp-reset') {
        const p = getPapers().find(x => x.id === core.U().pp);
        if (!p) return;
        if (!ppResetArm) {
          ppResetArm = true;
          render();
          setTimeout(() => { if (ppResetArm) { ppResetArm = false; if (activeView === 'exam') render(); } }, 4000);
          return;
        }
        ppResetArm = false;
        const pq = core.P().q || {};
        p.qs.forEach(id => {
          const prev = pq[id];
          if (prev && (prev.k != null || prev.r != null)) {
            pq[id] = { t: core.now(), f: prev.f || 0, ft: prev.ft || 0 };
          }
          delete DRAFT[id];
          delete RETRY_Q[id];
        });
        core.save(true);
        core.toast('Paper cleared');
        render();
        return;
      }
      if (act === 'labs-fw-open') {
        const id = b.dataset.id;
        core.U().fw = id;
        core.U().tab = 'frameworks';
        examSub = 'frameworks';
        core.save();
        render();
        try { history.pushState({ tab: 'frameworks', hash: '#frameworks/' + encodeURIComponent(id) }, '', '#frameworks/' + encodeURIComponent(id)); } catch (e) {}
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-fw-back') {
        core.U().fw = null;
        core.U().tab = 'frameworks';
        examSub = 'frameworks';
        core.save();
        render();
        try { history.pushState({ tab: 'frameworks', hash: '#frameworks' }, '', '#frameworks'); } catch (e) {}
        window.scrollTo(0, 0);
        return;
      }
      if (act === 'labs-fw-mode') {
        core.U().fwMode = b.dataset.v === 'cue' ? 'cue' : 'learn';
        core.save();
        render();
        return;
      }
      if (act === 'labs-es-mode') {
        core.U().es = Object.assign({}, core.U().es, { mode: b.dataset.v });
        core.save();
        render();
        return;
      }
      if (act === 'labs-es-open') {
        const u = core.U();
        u.es = u.es || {};
        u.es.open = u.es.open === b.dataset.id ? null : b.dataset.id;
        core.save();
        render();
        return;
      }
      if (act === 'labs-es-reveal') {
        const u = core.U();
        if (u.es && u.es.drill) u.es.drill.reveal = true;
        core.save();
        render();
        return;
      }
      if (act === 'labs-es-new') {
        const u = core.U();
        u.es = u.es || {};
        u.es.drill = null;
        core.save();
        render();
        return;
      }
      if (act === 'labs-es-mark') {
        const id = b.dataset.id;
        const r = parseFloat(b.dataset.r);
        const pq = core.P().q = core.P().q || {};
        const prev = pq['es:' + id];
        pq['es:' + id] = { r, k: r === 1 ? 2 : (r === 0.5 ? 1 : 0), t: core.now(), n: ((prev && prev.n) || 0) + 1 };
        const u = core.U();
        if (u.es && u.es.mode === 'drill') u.es.drill = null;
        core.save(true);
        core.toast('Marked');
        render();
        return;
      }
      if (act === 'labs-peek' && qid) {
        const next = !PEEK_OPEN[qid];
        if (next) PEEK_OPEN[qid] = true;
        else delete PEEK_OPEN[qid];
        const peekEl = b.closest('.peek');
        if (peekEl) {
          peekEl.classList.toggle('open', next);
          b.setAttribute('aria-expanded', next ? 'true' : 'false');
        }
        window.dispatchEvent(new Event('resize'));
        return;
      }
      if (act === 'labs-keep-more') {
        const sid = b.dataset.sec || (activeSec && activeSec.id);
        if (!sid) return;
        EXPANDED_KEEP[sid] = !EXPANDED_KEEP[sid];
        const keepEl = document.getElementById('keep');
        if (keepEl && activeModel) {
          keepEl.outerHTML = keepHTML(activeModel);
        }
        window.dispatchEvent(new Event('resize'));
        return;
      }
      if (act === 'labs-krev' && cid) {
        REVEALED[cid] = !REVEALED[cid];
        document.querySelectorAll('.kcard[data-cid="' + CSS.escape(cid) + '"]').forEach(el => flipCardEl(el, REVEALED[cid]));
        window.dispatchEvent(new Event('resize'));
        return;
      }
      if (act === 'labs-keep-mode') {
        const v = b.dataset.v === 'grid' ? 'grid' : 'stack';
        core.U().keepMode = v;
        core.save();
        const keepEl = document.getElementById('keep');
        if (keepEl && activeModel) keepEl.outerHTML = keepHTML(activeModel);
        window.dispatchEvent(new Event('resize'));
        return;
      }
      if (act === 'labs-kagain') {
        const st = KSTACK[b.dataset.key];
        if (!st) return;
        const pc = core.P().cards || {};
        const only = b.dataset.only === '1';
        const ids = only ? st.ids.filter(id => pc[id] && pc[id].k === 0) : st.src.slice();
        st.ids = ids.length ? ids : st.src.slice();
        st.pos = 0;
        st.ids.forEach(id => { delete REVEALED[id]; });
        const host = b.closest('.kstack');
        if (host && activeModel) {
          host.outerHTML = kstackHTML(activeModel.keep.cards, b.dataset.key);
          const nh = document.querySelector('.kstack[data-key="' + CSS.escape(b.dataset.key) + '"] .kstage');
          if (nh) nh.focus({ preventScroll: true });
        }
        return;
      }
      if (act === 'labs-krate' && cid) {
        const k = parseInt(b.dataset.k, 10) ? 1 : 0;
        const p = core.P();
        p.cards = p.cards || {};
        p.cards[cid] = { k, t: core.now() };
        core.save(true);
        if (b.dataset.stack) {
          kstackAdvance(b.dataset.stack, cid, k);
          return;
        }
        REVEALED[cid] = true;
        const cardObj = (activeModel.keep.cards || []).find(c => c.id === cid);
        if (cardObj) {
          const html = kcardHTML(cardObj);
          document.querySelectorAll('.kcard[data-cid="' + CSS.escape(cid) + '"]:not([data-stack])').forEach(el => {
            el.outerHTML = html;
          });
        }
        refreshChrome();
      }
    });

    /* Exam dates form: keep the draft in step with the fields (no redraw, so focus stays) */
    ['input', 'change'].forEach(evt => document.addEventListener(evt, e => {
      const el = e.target;
      if (!evDraft || !(el && el.dataset)) return;
      if (el.dataset.act === 'labs-ev-label') evDraft.label = el.value;
      else if (el.dataset.act === 'labs-ev-date') { evDraft.date = el.value; if (evErr && el.value) { evErr = ''; const m = document.getElementById('evErr'); if (m) m.remove(); el.removeAttribute('aria-invalid'); } }
    }));

    /* Formulas page: live search over formulas, key ideas and traps */
    document.addEventListener('input', e => {
      const el = e.target;
      if (!(el && el.dataset && el.dataset.act === 'labs-cram-q')) return;
      cramQ = el.value || '';
      cramRefreshList();
    });
    /* Print the whole sheet: open every row, then restore */
    window.addEventListener('beforeprint', () => {
      document.querySelectorAll('.cram-page details:not([open])').forEach(d => { d.setAttribute('open', ''); d.dataset.wasClosed = '1'; });
    });
    window.addEventListener('afterprint', () => {
      document.querySelectorAll('.cram-page details[data-was-closed]').forEach(d => { d.removeAttribute('open'); delete d.dataset.wasClosed; });
    });
    window.addEventListener('resize', cramMeasure);

    /* Practise filter popover: live search, ticks apply to the queue straight away, outside click / Escape closes */
    document.addEventListener('input', e => {
      const el = e.target;
      if (!(el && el.dataset && el.dataset.act === 'labs-f-search')) return;
      const qs = el.value.trim().toLowerCase();
      const pop = el.closest('.fpop');
      if (!pop) return;
      let any = false;
      pop.querySelectorAll('.fitm').forEach(l => {
        const hit = !qs || l.dataset.s.indexOf(qs) >= 0;
        l.hidden = !hit;
        if (hit) any = true;
      });
      pop.querySelectorAll('.fgroup').forEach(g => { g.hidden = !g.querySelector('.fitm:not([hidden])'); });
      const none = pop.querySelector('.fpop-none');
      if (none) none.hidden = any;
    });
    document.addEventListener('change', e => {
      const el = e.target;
      const act = el && el.dataset && el.dataset.act;
      if (!fpop || !act) return;
      if (act === 'labs-f-item') {
        if (el.checked) fpop.draft.add(el.dataset.key); else fpop.draft.delete(el.dataset.key);
        fpopApply();
      } else if (act === 'labs-f-group') {
        const g = el.closest('.fgroup');
        if (!g) return;
        g.querySelectorAll('input[data-act="labs-f-item"]').forEach(i => {
          i.checked = el.checked;
          if (el.checked) fpop.draft.add(i.dataset.key); else fpop.draft.delete(i.dataset.key);
        });
        fpopApply();
      }
    });
    document.addEventListener('click', e => {
      if (fpop && !(e.target.closest && e.target.closest('.fdd, .fpop-layer'))) fpopClose(true);
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && fpop) {
        e.preventDefault();
        fpopClose();
        return;
      }
      if (e.key === 'Tab' && fpop) {
        const pop = document.querySelector('.fpop');
        if (pop) core.modal.tab(e, pop);
      }
    }, true);

    /* Keep stack: swipe right = Knew it, left = Not yet (touch and mouse drag). A drag never counts as a tap. */
    let kdrag = null;
    let ksuppress = false;
    document.addEventListener('pointerdown', e => {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      const c = e.target && e.target.closest && e.target.closest('.kstage .kcard-stack');
      if (!c || c.closest('.kstack').dataset.busy) return;
      kdrag = { c, x: e.clientX, y: e.clientY, dx: 0, moved: false };
    });
    document.addEventListener('pointermove', e => {
      if (!kdrag) return;
      const dx = e.clientX - kdrag.x;
      const dy = e.clientY - kdrag.y;
      if (!kdrag.moved && Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy)) {
        kdrag.moved = true;
        kdrag.c.classList.add('dragging');
      }
      if (kdrag.moved) {
        kdrag.dx = dx;
        kdrag.c.style.transform = 'translateX(' + dx + 'px) rotate(' + (dx / 28) + 'deg)';
        kdrag.c.dataset.lean = dx > 0 ? 'r' : 'l';
      }
    });
    const endDrag = () => {
      if (!kdrag) return;
      const d = kdrag;
      kdrag = null;
      if (!d.moved) return;
      d.c.classList.remove('dragging');
      delete d.c.dataset.lean;
      const stackEl = d.c.closest('.kstack');
      const hit = Math.abs(d.dx) > 90 && stackEl;
      if (hit && !reducedMotion()) d.c.classList.add(d.dx > 0 ? 'fly-r' : 'fly-l');
      d.c.style.transform = '';
      if (hit) {
        const rb = stackEl.querySelector('.kstack-acts [data-k="' + (d.dx > 0 ? 1 : 0) + '"]');
        if (rb) rb.click();
      }
      /* the browser's own click after the drag must not flip or rate again */
      ksuppress = true;
      setTimeout(() => { ksuppress = false; }, 60);
    };
    document.addEventListener('pointerup', endDrag);
    document.addEventListener('pointercancel', endDrag);
    document.addEventListener('click', e => {
      if (ksuppress) { e.stopPropagation(); e.preventDefault(); }
    }, true);
    /* Tapping the answer side of a card (not a link or button) turns it back over */
    document.addEventListener('click', e => {
      const f = e.target && e.target.closest && e.target.closest('.kcard .fb2');
      if (!f || e.target.closest('a,button,summary,input')) return;
      const fb = f.querySelector('.kflipback');
      if (fb) fb.click();
    });

    document.addEventListener('toggle', e => {
      if (!activeSec) return;
      const det = e.target;
      if (!det || !det.classList || !det.classList.contains('mistake-item')) return;
      const qid = det.dataset.qid;
      if (!qid) return;
      if (det.open) {
        OPEN_MISTAKE[qid] = true;
      } else {
        delete OPEN_MISTAKE[qid];
        const pq = core.P().q && core.P().q[qid];
        if (!pq || pq.r !== 0) refreshDrawer();
      }
    }, true);

    document.addEventListener('input', e => {
      if (!activeView) return;
      const el = e.target;
      const act = el && el.dataset && el.dataset.act;
      if (!act || !act.startsWith('labs-')) return;

      if (act === 'labs-mk-n-custom') {
        const pool = core.Mock.pool(core.Mock.cfg());
        const v = Math.max(1, Math.min(Math.max(1, pool.length), parseInt(el.value, 10) || 1));
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { n: v });
        core.save();
        refreshMockMeta();
        return;
      }
      if (act === 'labs-mk-min') {
        const mins = Math.max(1, Math.min(600, parseInt(el.value, 10) || 30));
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { minutes: mins });
        core.save();
        refreshMockMeta();
        return;
      }

      const qid = el.dataset.qid;
      const q = findQuestion(qid);
      if (!q) return;

      if (activeView === 'mock') {
        const m = activeMock();
        if (!m || m.done) return;
        if (act === 'labs-num' || act === 'labs-cloze') {
          const len = act === 'labs-num' ? (q.parts || []).length : (q.a || []).length;
          const arr = Array.isArray(m.resp[qid]) ? m.resp[qid].slice() : Array(len).fill('');
          arr[parseInt(el.dataset.pi, 10)] = el.value;
          m.resp[qid] = arr;
          core.save();
          updateMockChrome();
        } else if (act === 'labs-txt') {
          if (el.value.trim()) m.resp[qid] = { txt: el.value };
          else delete m.resp[qid];
          core.save();
          updateMockChrome();
        }
        return;
      }

      if (act === 'labs-num' || act === 'labs-cloze') {
        const len = act === 'labs-num' ? (q.parts || []).length : (q.a || []).length;
        const arr = Array.isArray(DRAFT[qid]) ? DRAFT[qid].slice() : Array(len).fill('');
        arr[parseInt(el.dataset.pi, 10)] = el.value;
        DRAFT[qid] = arr;
        if (act === 'labs-num' && NUM_ERR[qid]) {
          delete NUM_ERR[qid];
          const card = el.closest('.qcard');
          if (card) {
            card.querySelectorAll('.numrow .input[aria-invalid="true"]').forEach(inp => inp.removeAttribute('aria-invalid'));
            card.querySelectorAll('.qerr').forEach(err => err.remove());
          }
        }
        const dis = !core.answered(q, arr);
        document.querySelectorAll('[data-act="labs-check"][data-qid="' + CSS.escape(qid) + '"]').forEach(btn => {
          btn.disabled = dis;
        });
      } else if (act === 'labs-txt') {
        DRAFT[qid] = { txt: el.value };
      }
    });

    document.addEventListener('change', e => {
      if (!activeView) return;
      const el = e.target;
      const act = el && el.dataset && el.dataset.act;
      if (act === 'labs-mk-n-custom') {
        const pool = core.Mock.pool(core.Mock.cfg());
        const v = Math.max(1, Math.min(Math.max(1, pool.length), parseInt(el.value, 10) || 1));
        el.value = String(v);
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { n: v });
        core.save();
        refreshMockMeta();
        return;
      }
      if (act === 'labs-mk-min') {
        const mins = Math.max(1, Math.min(600, parseInt(el.value, 10) || 30));
        el.value = String(mins);
        core.U().mockCfg = Object.assign({}, core.U().mockCfg, { minutes: mins });
        core.save();
        refreshMockMeta();
        return;
      }
      if (act !== 'labs-match') return;
      const qid = el.dataset.qid;
      const q = findQuestion(qid);
      if (!q) return;
      const len = (q.pairs || []).length;
      if (activeView === 'mock') {
        const m = activeMock();
        if (!m || m.done) return;
        const arr = Array.isArray(m.resp[qid]) ? m.resp[qid].slice() : Array(len).fill(-1);
        arr[parseInt(el.dataset.pi, 10)] = parseInt(el.value, 10);
        m.resp[qid] = arr;
        core.save();
        updateMockChrome();
        return;
      }
      const arr = Array.isArray(DRAFT[qid]) ? DRAFT[qid].slice() : Array(len).fill(-1);
      arr[parseInt(el.dataset.pi, 10)] = parseInt(el.value, 10);
      DRAFT[qid] = arr;
      const dis = !core.answered(q, arr);
      document.querySelectorAll('[data-act="labs-check"][data-qid="' + CSS.escape(qid) + '"]').forEach(btn => {
        btn.disabled = dis;
      });
    });

    document.addEventListener('keydown', e => {
      if (!enabled() || !hasSections()) return;
      if (e.key === 'Enter' && e.target && e.target.id === 'syncIn') {
        const useBtn = document.querySelector('#ovSet [data-act="sync-use"]');
        if (useBtn && !useBtn.disabled) {
          e.preventDefault();
          useBtn.click();
        }
        return;
      }
      if (Setup.isOpen() || document.querySelector('.ov.on, #tourOv.on')) return;
      const tgt = e.target;
      if (tgt && (tgt.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/i.test(tgt.tagName))) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;

      /* Keep stack: ← Not yet, → Knew it, Space flips (only while focus is inside the deck) */
      const kst = tgt && tgt.closest && tgt.closest('.kstack:not(.kdone)');
      if (kst) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          const rb = kst.querySelector('.kstack-acts [data-k="' + (e.key === 'ArrowRight' ? 1 : 0) + '"]');
          if (rb) rb.click();
          return;
        }
        if ((e.key === ' ' || e.key === 'Spacebar') && tgt.classList.contains('kstage')) {
          e.preventDefault();
          const fb = kst.querySelector('.kcard-stack .kreveal:not([tabindex="-1"])') || kst.querySelector('.kcard-stack .kreveal');
          if (fb) fb.click();
          return;
        }
      }

      if (activeView === 'mock') {
        const m = activeMock();
        if (!m || m.done) return;
        const qwrap = document.getElementById('labs-mk-qwrap');
        const qid = qwrap && qwrap.dataset.qid;
        if (e.key === 'ArrowRight') {
          e.preventDefault();
          stepMock(1);
          return;
        }
        if (e.key === 'ArrowLeft') {
          e.preventDefault();
          stepMock(-1);
          return;
        }
        if (qid && (e.key === 'f' || e.key === 'F')) {
          const fbtn = qwrap.querySelector('[data-act="labs-flag"]');
          if (fbtn) { e.preventDefault(); fbtn.click(); }
          return;
        }
        if (qid && /^[1-9]$/.test(e.key)) {
          const opts = qwrap.querySelectorAll('.opt');
          const ix = parseInt(e.key, 10) - 1;
          if (opts[ix] && !opts[ix].disabled) {
            e.preventDefault();
            opts[ix].click();
          }
          return;
        }
        return;
      }

      if (activeView === 'practice') {
        const qwrap = document.getElementById('labs-pract-qwrap');
        const qid = qwrap && qwrap.dataset.qid;
        if (e.key === 'ArrowRight') {
          e.preventDefault();
          stepPractise(1);
          return;
        }
        if (e.key === 'ArrowLeft') {
          e.preventDefault();
          stepPractise(-1);
          return;
        }
        if (qid && (e.key === 'f' || e.key === 'F' || e.key === 'g' || e.key === 'G')) {
          const gbtn = qwrap.querySelector('[data-act="labs-unsure"], [data-act="labs-pre-unsure"]');
          if (gbtn) { e.preventDefault(); gbtn.click(); }
          return;
        }
        if (qid && /^[1-9]$/.test(e.key)) {
          const opts = qwrap.querySelectorAll('.opt');
          const ix = parseInt(e.key, 10) - 1;
          if (opts[ix] && !opts[ix].disabled) {
            e.preventDefault();
            opts[ix].click();
          }
          return;
        }
        return;
      }

      if (!activeSec || core.U().tab !== 'notes') return;

      if (e.key === 'Escape' && document.body.classList.contains('drawer-open') && (window.innerWidth < 1440 || (tgt && tgt.closest && tgt.closest('#drawer')))) {
        const fromDrawer = !!(tgt && tgt.closest && tgt.closest('#drawer'));
        setDrawerOpen(false);
        const db = document.querySelector('#drawer .drawer-toggle');
        if (fromDrawer && db && window.innerWidth >= 1440) db.focus();
        return;
      }

      if (e.key !== 'j' && e.key !== 'J' && e.key !== 'k' && e.key !== 'K') return;

      const secs = sectionsList();
      const idx = secs.findIndex(s => s.id === activeSec.id);
      if (idx < 0) return;
      const nextIdx = (e.key === 'j' || e.key === 'J') ? idx + 1 : idx - 1;
      if (nextIdx >= 0 && nextIdx < secs.length) {
        e.preventDefault();
        switchSection(secs[nextIdx].id, { focus: 'page' });
      }
    });

    let lastHashStamp = { h: '', t: 0 };
    function markHashHandled() {
      lastHashStamp = { h: location.hash || '', t: Date.now() };
    }

    window.addEventListener('hashchange', () => {
      if (!enabled() || !hasSections()) return;
      const h = location.hash || '';
      if (lastHashStamp.h === h && Date.now() - lastHashStamp.t < 80) return;
      markHashHandled();
      if (h === '#sections') {
        openSectionsMap({ fromPop: true });
        return;
      }
      if (h && h !== '#' && core.applyHash) {
        core.applyHash(h, false);
        render();
      }
    });
  }

  /* ---------- Search, deep links & FAB obstacle integration (C7) ---------- */
  function clearEphemPrLocal(u) {
    if (u.pr && u.pr.set && (u.pr.set.label === 'Search result' || u.pr.set.label === 'Linked question' || u.pr.set.label === 'Check yourself')) {
      const m = u.pr.set.mode0;
      u.pr.set = null;
      if (m) u.pr.mode = m;
    }
  }

  function applyHash(clean, onBoot) {
    if (!enabled() || !hasSections()) return false;
    const parts = String(clean || '').split('/').map(s => { try { return decodeURIComponent(s); } catch (e) { return s; } });
    const head = parts[0];
    const u = core.U();

    if (head === 'sections') {
      if (!onBoot) clearEphemPrLocal(u);
      sectionsMode = true;
      examSub = null;
      pendingSecId = null;
      u.labsStarted = true;
      u.tab = 'home';
      core.save();
      return true;
    }

    if (head === 's' && parts[1]) {
      const s = findSection(parts[1]);
      if (!s) return false;
      if (!onBoot) clearEphemPrLocal(u);
      sectionsMode = false;
      examSub = null;
      u.labsStarted = true;
      u.notes = s.ch;
      u.tab = 'notes';
      pendingSecId = s.id;
      skipRestoreScroll = true;
      core.save();
      return true;
    }

    if (head === 'revisit') {
      if (!onBoot) clearEphemPrLocal(u);
      sectionsMode = false;
      examSub = null;
      pract.door = 'mistakes';
      if (parts[1] && chMap()[parts[1]]) pract.filter = 'ch:' + parts[1];
      u.labsStarted = true;
      u.tab = 'practice';
      core.save();
      return true;
    }

    if (head === 'keys') {
      if (!onBoot) clearEphemPrLocal(u);
      sectionsMode = false;
      examSub = 'cram';
      cramWeak = false;
      cramCh = (parts[1] && chMap()[parts[1]]) ? parts[1] : 'all';
      u.labsStarted = true;
      u.tab = 'formulas';
      core.save();
      return true;
    }

    if (head === 'exam') {
      if (!onBoot) clearEphemPrLocal(u);
      sectionsMode = false;
      examSub = null;
      u.labsStarted = true;
      u.tab = 'mock';
      core.save();
      return true;
    }

    return false;
  }

  function onHash(clean, _onBoot) {
    if (!enabled() || !hasSections()) return;
    const parts = String(clean || '').split('/').map(s => { try { return decodeURIComponent(s); } catch (e) { return s; } });
    const head = parts[0];
    const u = core.U();
    sectionsMode = false;
    u.labsStarted = true;
    if (head === 'q') {
      examSub = null;
      pract.linkedIdx = 0;
    } else if (head === 'revisit') {
      examSub = null;
      pract.door = 'mistakes';
      if (parts[1] && chMap()[parts[1]]) pract.filter = 'ch:' + parts[1];
    } else if (head === 'keys') {
      examSub = 'cram';
      cramWeak = false;
      cramCh = (parts[1] && chMap()[parts[1]]) ? parts[1] : 'all';
    } else if (head === 'notes') {
      examSub = null;
      if (parts[2]) {
        const s = findSection(parts[2]);
        if (s) {
          u.notes = s.ch;
          pendingSecId = s.id;
          skipRestoreScroll = true;
        }
      }
    } else if (head === 'papers') {
      examSub = 'papers';
    } else if (head === 'frameworks') {
      examSub = 'frameworks';
    } else if (head === 'formulas') {
      examSub = 'cram';
    } else if (head === 'essay') {
      examSub = 'essay';
    } else if (head === 'exam') {
      examSub = null;
    } else {
      examSub = null;
    }
  }

  function resolveSearchNoteTarget(x) {
    const c = C();
    const secs = sectionsList();
    let sec = x.anchor ? findSection(x.anchor) : null;
    if (!sec && x.title) {
      const lead = String(x.title).split(' › ')[0].trim();
      sec = secs.find(s => (!x.ch || s.ch === x.ch) && s.title === lead) || null;
    }
    if (!sec && x.ch) {
      sec = secs.find(s => s.ch === x.ch) || null;
    }
    if (!sec) return null;

    let h4Id = null;
    let h4Title = null;
    const chHtml = c.notes && c.notes[x.ch || sec.ch];
    if (chHtml && x.pi != null && core.Search && core.Search.blocks) {
      const box = document.createElement('div');
      box.innerHTML = chHtml;
      const all = core.Search.blocks(box);
      for (let i = Math.min(x.pi, all.length - 1); i >= 0; i--) {
        const tag = all[i].tagName;
        if (!sec._virtual && tag === 'H3') break;
        if (tag === 'H4' || (sec._virtual && tag === 'H3')) {
          h4Id = all[i].id || null;
          h4Title = all[i].textContent.trim();
          break;
        }
      }
    }

    const sliced = sliceSection(sec);
    const beats = sliced.beats || [];
    let beatId = null;
    if (h4Id || h4Title) {
      const m = beats.find(b => (h4Id && b.id === h4Id) || (h4Title && b.title === h4Title));
      if (m) beatId = m.id;
    }
    if (!beatId && x.title && String(x.title).includes(' › ')) {
      const sub = String(x.title).split(' › ').slice(1).join(' › ').trim();
      const m = beats.find(b => b.title === sub);
      if (m) beatId = m.id;
    }
    if (!beatId && beats[0]) beatId = beats[0].id;
    return { sec, beatId };
  }

  function searchGo(x, nav) {
    if (!enabled() || !hasSections() || !x) return false;
    const u = core.U();
    sectionsMode = false;
    u.labsStarted = true;

    if (x.k === 'q') {
      const q = findQuestion(x.id);
      if (!q) {
        nav.closeOv();
        return true;
      }
      if (Array.isArray(u.off)) u.off = u.off.filter(ch => ch !== q.ch);
      if (q.type && Array.isArray(u.offT)) u.offT = u.offT.filter(t => t !== q.type);
      if (q.origin && Array.isArray(u.offS)) u.offS = u.offS.filter(s => s !== q.origin);
      u.pr = u.pr || {};
      u.pr.set = { ids: [q.id], label: 'Search result', note: '', mode0: (u.pr.set && u.pr.set.mode0) || u.pr.mode || 'focus' };
      u.pr.mode = 'focus';
      u.pr.idx = 0;
      pract.linkedIdx = 0;
      examSub = null;
      nav.setTab('practice', { hash: '#q/' + encodeURIComponent(q.id) });
      return true;
    }

    if (x.k === 'note') {
      const target = resolveSearchNoteTarget(x);
      if (!target) return false;
      if (Array.isArray(u.off)) u.off = u.off.filter(ch => ch !== target.sec.ch);
      u.notes = target.sec.ch;
      pendingSecId = target.sec.id;
      pendingBeatId = target.beatId;
      skipRestoreScroll = true;
      examSub = null;
      nav.setTab('notes', { hash: sectionUrlHash(target.sec) });
      return true;
    }

    if (x.k === 'card') {
      const card = (C().cards || []).find(k => k.id === x.id);
      const s = card && card.sec ? findSection(card.sec) : (card && card.ch ? findSection(card.ch) : null);
      if (s) {
        if (Array.isArray(u.off)) u.off = u.off.filter(ch => ch !== s.ch);
        u.notes = s.ch;
        pendingSecId = s.id;
        pendingCardId = card.id;
        skipRestoreScroll = true;
        examSub = null;
        nav.setTab('notes', { hash: sectionUrlHash(s) });
        return true;
      }
      examSub = 'cram';
      cramCh = 'all';
      cramWeak = false;
      cramTab = 'ideas';
      cramQ = '';
      pendingFlashSel = '.ideacard[data-cid="' + CSS.escape(x.id) + '"]';
      nav.setTab('formulas', { hash: '#formulas' });
      return true;
    }

    if (x.k === 'mod' && typeof x.go === 'function') {
      examSub = null;
      cramCh = 'all';
      cramWeak = false;
      core.save();
      x.go();
      return true;
    }

    return false;
  }

  function fabObstacles() {
    if (!enabled() || !hasSections()) return [];
    const rects = [];
    const upd = document.querySelector('#updBar.on');
    if (upd) rects.push(upd.getBoundingClientRect());
    const bn = document.querySelector('.bnav');
    if (bn && getComputedStyle(bn).display !== 'none') rects.push(bn.getBoundingClientRect());
    const sh = document.querySelector('.sechead');
    if (sh) rects.push(sh.getBoundingClientRect());
    const mb = document.querySelector('.mockbar');
    if (mb) rects.push(mb.getBoundingClientRect());
    if (document.body.classList.contains('drawer-open') && window.innerWidth < 1440 && window.innerWidth >= 1024) {
      const dr = document.getElementById('drawer');
      if (dr) rects.push(dr.getBoundingClientRect());
    }
    return rects;
  }

  function consumePendingFlash() {
    if (!pendingFlashSel) return;
    const sel = pendingFlashSel;
    pendingFlashSel = null;
    const el = document.querySelector(sel);
    if (!el) return;
    if (el.scrollIntoView) el.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'center' });
    el.classList.remove('flashhit');
    void el.offsetWidth;
    el.classList.add('flashhit');
  }

  /* ==========================================================================
     SETUP — the Cover and five short steps (DESIGN.md §10). First visit only, or replayed from Settings.
     It has its own root above the app, so a sync, an update or a redraw of #view can never move the student
     out of it. Everything it changes is the app's own state (U.off, Events, U.dailyGoal, theme …); only
     U.setup = {v, done, step} belongs to it. Class names carry f- so they never meet the app's own.
     ========================================================================== */
  const Setup = (function () {
    const NAMES = ['Scope', 'Appearance', 'Exam and pace', 'Backup', 'Rhythm'];
    const HINTS = ['Chapters and question sources', 'Theme, colour and text size', 'Dates and daily goal', 'Keep your progress safe', 'How to study, and who made this'];
    const HEAD = [
      ['Choose what’s in.', 'Everything starts switched on. Turn off anything your exam leaves out.'],
      ['Make it yours to read.', 'Pick a theme, a colour and a size. The page changes as you go.'],
      ['Set the date. See the days.', 'Your questions spread evenly, with free days held back before the exam.'],
      ['Keep a copy.', 'Your answers live in this browser. Here is how they survive a lost phone.'],
      ['One section, three beats.', 'This is the whole routine. Try each part, then begin.']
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
      syncDrawerState();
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
      root.addEventListener('scroll', () => { if (root) Tilt.scroll(); }, { passive: true });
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
      if (from) render();
      if (from === 'settings') { setSub = ''; core.openSettings(); return; }
      if (!from) {
        sectionsMode = false; quick5.open = false; examSub = null;
        core.setTab('home');
      }
      const h = document.getElementById('hm-h1');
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
      return '<div class="f-bento f-b1' + (n > 6 ? ' f-many' : '') + '"><div class="f-chs" style="--cols:' + cols + '">' +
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
      const s = sectionsList()[0] || {};
      const f = (C().formulas && (Array.isArray(C().formulas) ? C().formulas : C().formulas.items) || [])[0];
      const lede = core.strip(s.lede || '') || 'Read a section, answer its checks, then keep the ideas you want to remember.';
      return '<article class="f-read"><h3>' + esc(s.title || C().title || 'Reading') + '</h3><p>' + esc(lede) + '</p>' +
        (f && f.f ? '<div class="f-formula">' + f.f + '</div>' : '') +
        (f && f.trap ? '<div class="f-trap">' + ic('warning') + '<span><b>Exam trap.</b> ' + f.trap + '</span></div>' : '') + '</article>';
    }

    /* step 3 */
    function paceHTML() {
      return '<div class="f-bento f-b3"><div class="f-tile"><h3>' + ic('calendar-blank', 'f-warm') + 'Dates</h3><div id="f-dates"></div><p class="f-err" id="f-dateerr" role="alert"></p>' +
        '<button type="button" class="f-tgl" role="switch" data-act="noexam">' + ic('calendar-x') + '<span>No exam date</span><span class="f-trk"></span></button></div>' +
        '<div class="f-tile" style="--i:1"><h3>' + ic('target', 'f-warm') + 'Questions a day</h3><div class="f-goals" role="group" aria-label="Daily goal">' +
        [['light', 'Light'], ['auto', 'Auto-paced'], ['sprint', 'Sprint']].map(([v, l]) => '<button type="button" class="f-opt' + (v === 'auto' ? ' f-cue' : '') + '" data-act="goal" data-v="' + v + '">' + mark('rd') + '<b></b><span>' + l + '</span></button>').join('') + '</div>' +
        '<div class="f-opt f-cust"><button type="button" data-act="goal" data-v="custom">' + mark('rd') + '<span>Custom</span></button><button type="button" class="f-stp" data-act="dec" aria-label="Fewer questions a day">' + ic('minus') + '</button><output aria-live="polite"></output><button type="button" class="f-stp" data-act="inc" aria-label="More questions a day">' + ic('plus') + '</button></div></div>' +
        '<div class="f-tile f-paper f-pace" style="--i:2" id="f-pace">' + paceShell + '</div></div>';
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
      const row = e => '<div class="f-exam">' + ic('graduation-cap', 'f-warm') + '<b>' + esc(E.name(e)) + '<span>' + evWhen(E.days(e)) + '</span></b>' +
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
        server: ['Sync isn’t answering on this site.', 'Save a backup file instead, or try again in a moment.']
      }[net];
      const nd = (icon, label, on) => '<div class="f-nd' + (on ? '' : ' f-idle') + '">' + ic(icon, on ? 'f-warm' : '') + '<span>' + label + '</span></div>';
      const bar = on => '<hr' + (on ? ' class="f-go"' : '') + '>';
      const linked = !!code;
      const path = net === 'ok' || linked
        ? nd('device-mobile', 'This device', true) + bar(linked) + nd(linked ? 'cloud-check' : 'cloud-slash', linked ? 'Synced' : 'No code yet', linked) + bar(linked) + nd('monitor', 'Other devices', linked)
        : nd('device-mobile', 'This device', true) + bar(!!saved) + nd('file-arrow-down', saved ? 'Saved ' + saved : 'Backup file', !!saved) + bar(false) + nd('monitor', 'Other device', false);
      const backup =
        '<div class="f-tile f-act2">' + ic('file-arrow-down', 'f-warm') + '<h3>Save a backup</h3><p class="f-fine">One <span class="mono">.json</span> file with your answers, cards and these choices. Keep it anywhere you trust.</p><div class="f-push">' + (saved ? '<p class="f-ok">' + ic('check-circle') + 'Saved to your downloads</p>' : '') +
        '<div class="f-row"><button type="button" class="f-btn' + (net === 'ok' || linked ? '' : ' f-pri') + '" data-act="export">' + ic('download-simple') + 'Save backup</button></div></div></div>' +
        '<div class="f-tile f-act2">' + ic('file-arrow-up', 'f-warm') + '<h3>Bring one back</h3>' + (pend ? askHTML() : '<p class="f-fine">Open a backup you saved before, on this device or another.</p><div class="f-push">' + (imported ? '<p class="f-ok" role="status">' + ic('check-circle') + esc(imported) + '</p>' : '') + '<div class="f-row"><button type="button" class="f-btn" data-act="import">' + ic('upload-simple') + 'Choose a file</button></div></div>') + '</div>';
      const sync = linked
        ? '<div class="f-tile f-act2 f-wide">' + ic('cloud-check', 'f-warm') + '<h3>Your sync code</h3><p class="f-fine">Type it on your other device. Keep it private: anyone with it can open your progress.</p><div class="f-push"><span class="f-code">' + esc(code) + '</span><div class="f-row"><button type="button" class="f-btn f-pri" data-act="copy">' + ic('copy') + 'Copy code</button></div></div></div>'
        : net !== 'ok' ? '' :
          '<div class="f-tile f-act2">' + ic('cloud-check', 'f-warm') + '<h3>Start a sync code</h3><p class="f-fine">Makes a private code for this course. You type it on your other device.</p><div class="f-push"><div class="f-row"><button type="button" class="f-btn f-pri f-cue" data-act="code"' + (busyNet ? ' disabled' : '') + '>' + ic('sparkle') + (busyNet === 'new' ? 'Creating…' : 'Create my code') + '</button></div></div></div>' +
          '<div class="f-tile f-act2">' + ic('key', 'f-warm') + '<h3>Already have a code?</h3><p class="f-fine">Type the one shown on your other device.</p><div class="f-push"><form class="f-join" novalidate><label class="sr" for="f-join">Sync code</label><input class="f-inp" id="f-join" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="20" placeholder="ABCD-EFGH-JKMN"' + (busyNet ? ' disabled' : '') + '><button type="submit" class="f-btn"' + (busyNet ? ' disabled' : '') + '>' + (busyNet === 'join' ? 'Checking…' : 'Connect') + '</button></form></div></div>';
      box.className = 'f-bento f-b4';
      box.innerHTML =
        '<div class="f-tile f-paper f-net"><div><h3 class="f-neth" role="status">' + (net === 'checking' ? '' : ic(net === 'ok' || linked ? 'cloud-check' : 'cloud-slash', 'f-warm')) + '<span>' + WHY[0] + '</span></h3><p class="f-fine">' + WHY[1] + '</p>' +
        (net === 'server' ? '<button type="button" class="f-btn" data-act="probe">' + ic('arrows-clockwise') + 'Try again</button>' : '') +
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
      render();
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
      const s = sectionsList()[0] || {};
      const cr = creditsInfo();
      const lede = core.strip(s.lede || '');
      const read = lede ? (lede.length > 150 ? lede.slice(0, 147).replace(/\s+\S*$/, '') + '…' : lede) : 'A section takes a few minutes. Read it in one go.';
      const k = sampleCard();
      return '<div class="f-bento f-b5">' +
        '<div class="f-tile f-beatt"><h3>' + ic('book-open-text', 'f-warm') + 'Read<span class="f-pill" data-tp="r"></span></h3><p class="f-q">' + esc(read) + '</p><div class="f-push"><button type="button" class="f-btn f-cue" data-act="tread">' + ic('eye') + '<span></span></button></div></div>' +
        '<div class="f-tile f-beatt" style="--i:1"><h3>' + ic('check-circle', 'f-warm') + 'Check<span class="f-pill" data-tp="c"></span></h3><p class="f-q">You guess an answer and it turns out right. Do you know it?</p><div class="f-duo" role="group" aria-label="Answer"><button type="button" class="f-opt" data-act="tpick" data-v="y">' + '<span class="f-mark f-rd"></span>Yes</button><button type="button" class="f-opt" data-act="tpick" data-v="n"><span class="f-mark f-rd"></span>Not yet</button></div>' +
        '<div class="f-row f-push"><button type="button" class="f-guess" data-act="tguess">' + ic('flag') + 'I guessed</button><p class="f-fine" id="f-tout" role="status"></p></div></div>' +
        '<div class="f-tile f-beatt f-keept" style="--i:2"><h3>' + ic('cards', 'f-warm') + 'Keep<span class="f-pill" data-tp="k"></span></h3>' + kcardHTML({ id: 'setup-sample', kind: k.kind, front: k.front, back: k.back }, { stack: true }) + '</div>' +
        '<div class="f-tile f-paper" style="--i:3" id="f-inst"></div>' +
        (cr.any ? '<div class="f-tile f-paper" style="--i:4"><h3>' + ic('users-three', 'f-warm') + 'Course credits</h3>' + creditsListHTML() + '</div>' : '') +
        (showKit() ? '<div class="f-tile f-slab f-kit" style="--i:5"><h3>' + ic('squares-four') + 'Built with Revision Kit</h3><p class="f-bigt">Want an app like this for another subject?</p><p>Give your AI agent your slides, notes and past papers with the Revision Kit link, and it builds one.</p>' + kitLink('f-btn') + ic('github-logo') + 'Revision Kit on GitHub</a></div>' : '') +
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
        { long: [ev ? core.Events.name(ev) + ' ' + evWhen(days) : 'No exam date', per + ' a day'], short: [ev ? core.Events.name(ev) : 'No exam', per + '/day'], say: per + ' a day' },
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
      b[0].textContent = 10; b[1].textContent = p.auto; b[2].textContent = 35;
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
      Tilt.scan();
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
      'labs-krev': () => { demo.flip = !demo.flip; flipCardEl($('.kcard'), demo.flip); paint(); }
    };
    function bump(d) { const g = core.Pace.goal(); core.Pace.setGoal('custom', (g.mode === 'custom' ? g.n : 20) + (g.mode === 'custom' ? d : 0)); paint(); }
    let fadeT = 0;
    function fade() { if (calm()) return; root.classList.add('f-theming'); clearTimeout(fadeT); fadeT = setTimeout(() => { if (root) root.classList.remove('f-theming'); }, 420); }
    function onClick(e) {
      e.stopPropagation();
      if (!root) return;
      retire(e);
      let b = e.target.closest('[data-act]');
      if (!b && e.target.closest('.kcard .fb2')) b = $('.kflipback');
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

  /* ---------- Flashcard tilt (DESIGN.md §10.7) ----------
     The lean sits on .ktilt, outside the element that flips. Mouse: up to 7° towards the pointer. Touch: up to 5° with the
     scroll, for cards on screen only, and one small peek the first time a card reaches the middle. Off under reduced motion. */
  const Tilt = (function () {
    const live = new Set();
    let watch = null;
    let cur = null;
    let raf = 0;
    let rest = 0;
    let last = null;
    const touch = () => { try { return !matchMedia('(hover:hover) and (pointer:fine)').matches; } catch (e) { return false; } };
    const lean = (el, x, y) => { el.style.setProperty('--rx', x.toFixed(2) + 'deg'); el.style.setProperty('--ry', y.toFixed(2) + 'deg'); };
    function flat(el) { if (!el) return; el.classList.remove('tilting'); lean(el, 0, 0); }
    function peek(el) {
      if (el.dataset.peeked || !touch() || reducedMotion() || !el.animate) return;
      el.dataset.peeked = '1';
      el.animate([{ transform: 'rotateY(0deg)' }, { transform: 'rotateY(9deg)', offset: 0.38 }, { transform: 'rotateY(-2.5deg)', offset: 0.72 }, { transform: 'rotateY(0deg)' }], { duration: 1300, delay: 120, easing: 'ease-in-out' });
    }
    function scan() {
      if (!touch() || reducedMotion() || !window.IntersectionObserver) return;
      if (!watch) watch = new IntersectionObserver(es => es.forEach(e => {
        const el = e.target;
        if (e.isIntersecting) live.add(el); else live.delete(el);
        if (e.intersectionRatio > 0.6 && Math.abs(e.boundingClientRect.top + e.boundingClientRect.height / 2 - innerHeight / 2) < innerHeight * 0.3) peek(el);
      }), { threshold: [0, 0.65, 1] });
      document.querySelectorAll('.ktilt:not([data-w])').forEach(el => { el.dataset.w = '1'; watch.observe(el); });
    }
    function onScroll() {
      if (raf || !touch() || reducedMotion()) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        scan();
        live.forEach(el => { if (!el.isConnected) { live.delete(el); if (watch) watch.unobserve(el); } });
        const h = innerHeight / 2;
        /* a card that is turned over holds still: its answer is being read */
        const at = Array.from(live).filter(el => !el.parentNode.classList.contains('revealed')).map(el => { const r = el.getBoundingClientRect(); return [el, Math.max(-1, Math.min(1, (r.top + r.height / 2 - h) / h))]; });
        at.forEach(([el, d]) => lean(el, -5 * d, 0));
        clearTimeout(rest);
        rest = setTimeout(() => live.forEach(flat), 180);
      });
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    document.addEventListener('pointermove', e => {
      if (e.pointerType === 'touch') return;
      last = e;
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        const t = last.target;
        const el = t && t.closest && !last.buttons && !reducedMotion() ? t.closest('.ktilt') : null;
        if (cur && cur !== el) flat(cur);
        cur = el;
        if (!el) return;
        const r = el.parentNode.getBoundingClientRect();      /* the card's own box: it doesn't move with the lean */
        if (!r.width || !r.height) return;
        const x = Math.max(0, Math.min(1, (last.clientX - r.left) / r.width));
        const y = Math.max(0, Math.min(1, (last.clientY - r.top) / r.height));
        el.classList.add('tilting');
        lean(el, (0.5 - y) * 14, (x - 0.5) * 14);
        el.style.setProperty('--mx', (x * 100).toFixed(1) + '%');
        el.style.setProperty('--my', (y * 100).toFixed(1) + '%');
      });
    }, { passive: true });
    document.documentElement.addEventListener('pointerleave', () => { flat(cur); cur = null; });
    return { scan, scroll: onScroll };
  })();

  /* Settings → Replay setup tour. Only U.setup starts again: progress, dates, scope and colour are untouched. */
  function startTour() {
    if (!enabled() || !hasSections()) return;
    if (core.closeOv) core.closeOv(true);
    Setup.open({ step: 0 });
  }

  /* ---------- Public render() called first by app.js render() ---------- */
  function render() {
    const ok = renderBody(activeView);
    if (!ok) return ok;
    if (activeView === 'home' && !quick5.open) drawHomePace();
    Tilt.scan();
    if (!setupChecked) { setupChecked = true; Setup.maybeOpen(); }
    else Setup.lock();
    return ok;
  }

  function renderBody(prevView) {
    syncResetState();
    if (!enabled() || !hasSections()) {
      sectionsMode = false;
      teardownLabsView(false);
      return false;
    }

    const u = core.U();
    ensureBindings();

    if (sectionsMode) {
      clearMockTimer();
      clearSectionListeners();
      activeSec = null;
      activeModel = null;
      activeView = 'sections';
      const dr = document.getElementById('drawer');
      if (dr) dr.remove();
      document.body.classList.remove('drawer-open', 'drawer-rail');
      const view = document.getElementById('view');
      if (!view) return false;
      view.innerHTML = renderSectionsPage();
      mountSpine(null);
      syncNavChrome('sections');
      if (prevView !== 'sections') window.scrollTo(0, 0);
      return true;
    }

    if (u.tab === 'home') {
      clearMockTimer();
      clearSectionListeners();
      activeSec = null;
      activeModel = null;
      const dr = document.getElementById('drawer');
      if (dr) dr.remove();
      document.body.classList.remove('drawer-open', 'drawer-rail');
      const view = document.getElementById('view');
      if (!view) return false;

      if (quick5.open) {
        activeView = 'home';
        view.innerHTML = renderQuickPage();
        if (core.Figs && core.Figs.decorate) core.Figs.decorate(view);
        mountSpine(null);
        syncNavChrome('home');
        if (prevView !== 'home') window.scrollTo(0, 0);
        return true;
      }

      activeView = 'home';
      view.innerHTML = renderHome();
      if (core.Install && core.Install.paint) core.Install.paint();
      mountSpine(null);
      syncNavChrome('home');
      if (prevView !== 'home') window.scrollTo(0, 0);
      return true;
    }

    if (u.tab === 'practice' || u.tab === 'revisit') {
      if (u.tab === 'revisit') pract.door = 'mistakes';
      clearMockTimer();
      clearSectionListeners();
      activeSec = null;
      activeModel = null;
      const dr = document.getElementById('drawer');
      if (dr) dr.remove();
      document.body.classList.remove('drawer-open', 'drawer-rail');
      const view = document.getElementById('view');
      if (!view) return false;
      activeView = 'practice';
      view.innerHTML = renderPractisePage();
      if (core.Figs && core.Figs.decorate) core.Figs.decorate(view);
      initPractiseSwipe();
      mountSpine(null);
      syncNavChrome('practice');
      if (prevView !== 'practice') window.scrollTo(0, 0);
      return true;
    }

    if (EXAM_TABS[u.tab]) {
      clearSectionListeners();
      clearMockTimer();
      activeSec = null;
      activeModel = null;
      const dr = document.getElementById('drawer');
      if (dr) dr.remove();
      document.body.classList.remove('drawer-open', 'drawer-rail');
      const view = document.getElementById('view');
      if (!view) return false;

      if (u.tab === 'formulas' || u.tab === 'keys' || (u.tab === 'mock' && examSub === 'cram')) {
        activeView = 'exam';
        view.innerHTML = renderCramPage();
        cramMeasure();
        requestAnimationFrame(cramMeasure);
        mountSpine(null);
        syncNavChrome('exam');
        consumePendingFlash();
        return true;
      }
      if (u.tab === 'papers' || (u.tab === 'mock' && examSub === 'papers')) {
        activeView = 'exam';
        view.innerHTML = renderPapersPage();
        if (core.Figs && core.Figs.decorate) core.Figs.decorate(view);
        mountSpine(null);
        syncNavChrome('exam');
        if (prevView !== 'exam') window.scrollTo(0, 0);
        return true;
      }
      if (u.tab === 'frameworks' || (u.tab === 'mock' && examSub === 'frameworks')) {
        activeView = 'exam';
        view.innerHTML = renderFrameworksPage();
        if (core.Figs && core.Figs.decorate) core.Figs.decorate(view);
        mountSpine(null);
        syncNavChrome('exam');
        if (prevView !== 'exam') window.scrollTo(0, 0);
        return true;
      }
      if (u.tab === 'essay' || (u.tab === 'mock' && examSub === 'essay')) {
        activeView = 'exam';
        view.innerHTML = renderEssayPage();
        if (core.Figs && core.Figs.decorate) core.Figs.decorate(view);
        mountSpine(null);
        syncNavChrome('exam');
        if (prevView !== 'exam') window.scrollTo(0, 0);
        return true;
      }

      const activeM = activeMock();
      if (activeM && activeM.ids && activeM.ids.length) {
        activeView = 'mock';
        view.innerHTML = renderMockPage();
        if (core.Figs && core.Figs.decorate) core.Figs.decorate(view);
        mountSpine(null);
        syncNavChrome('mock');
        if (prevView !== 'mock') window.scrollTo(0, 0);
        const postM = activeMock();
        if (postM && !postM.done) startMockTimer();
        return true;
      }

      activeView = 'exam';
      view.innerHTML = renderExamPage();
      if (core.Install && core.Install.paint) core.Install.paint();
      mountSpine(null);
      syncNavChrome('exam');
      if (prevView !== 'exam') window.scrollTo(0, 0);
      return true;
    }

    if (u.tab !== 'notes') {
      teardownLabsView(true);
      ensureLabsBnav();
      return false;
    }
    clearMockTimer();

    const sec = resolveTargetSection();
    if (!sec) {
      teardownLabsView(true);
      ensureLabsBnav();
      return false;
    }

    const prevResume = u.resume;
    const sameResume = prevResume && (!prevResume.view || prevResume.view === 'section') && prevResume.sec === sec.id && (prevResume.y > 20 || !!prevResume.beat);
    const restoreY = !skipRestoreScroll && sameResume && prevResume.y > 20 ? prevResume.y : 0;
    const restoreBeat = !skipRestoreScroll && sameResume && !restoreY && prevResume.beat ? prevResume.beat : null;
    skipRestoreScroll = false;

    u.notes = sec.ch;
    const sliced = sliceSection(sec);
    const keep = buildKeep(sec, sliced);
    activeSec = sec;
    activeView = 'section';
    activeModel = {
      sec,
      sliced,
      keep,
      qById: qMap()
    };
    curBeatId = (sliced.beats[0] && sliced.beats[0].id) || null;

    syncNavChrome('section');

    const view = document.getElementById('view');
    if (!view) return false;
    view.innerHTML = renderSectionPage(activeModel);
    if (core.Figs && core.Figs.decorate) core.Figs.decorate(view);

    setupSection(u, restoreY, restoreBeat);
    syncNavChrome('section');
    return true;
  }

  /* Support booting directly into #s/<sec>, #notes/<ch>/<sec>, #q/<id>, #papers/<id>, etc. */
  (function syncInitialHash() {
    if (!enabled() || !hasSections()) return;
    const clean = String(location.hash || '').replace(/^#\/?/, '');
    if (!clean) return;
    if (!applyHash(clean, true)) {
      onHash(clean, true);
      if (/^s\//.test(clean)) {
        const u = core.U();
        u.tab = 'home';
        core.save();
        if (core.toast) setTimeout(() => core.toast('Linked section wasn’t found'), 0);
      }
    }
  })();

  window.REVISION_LABS = {
    enabled,
    render,
    drawSettings,
    onSync,
    applyHash,
    onHash,
    searchGo,
    fabObstacles,
    startTour,
    softRefresh,
    setupBack: Setup.back,
    /* for updates: typed answers cross the reload; a half-done Quick 5 or a date being edited waits */
    drafts: () => DRAFT,
    busy: () => !!evDraft || (quick5.open && quick5.idx < quick5.qids.length) || Object.values(DRAFT).some(hasText)
  };
})();
