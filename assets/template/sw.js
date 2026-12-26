/* Revision app service worker: offline copy of the app, plus update notices.
   App files (the page, engine and course) are served from the cache. The app asks this worker
   to "check" on start and when it comes back to the screen: the worker fetches those files from
   the network, bypassing the browser's HTTP cache, and compares them with the cached copies.
   If any changed, it stores the new copies and tells the page, which offers "Update" (a reload).
   Everything else same-origin (figures, icons) is stale-while-revalidate. Sync (POST) is never cached.
   The cache name carries the engine version and this course's folder, so courses that share a site
   never touch each other's copy. A new engine becomes active only once every app file is stored:
   if a download fails, the old engine and its cache stay exactly as they were. */
const VERSION = '5.3.0';
const SCOPE = new URL('./', self.registration.scope);
const SCOPE_ID = (() => { let h = 2166136261; for (const c of SCOPE.pathname) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); })();
const CACHE = 'rev-v' + VERSION + '-' + SCOPE_ID;
const LEGACY = 'rev-app-';     /* up to 4.2 one cache per version was shared by every course on the site */
const APP = ['./', 'index.html', 'engine/app.css', 'engine/app.js', 'engine/labs.css', 'engine/labs.js', 'course/course.js', 'manifest.webmanifest'];
const APP_PATHS = new Set(APP.map(u => new URL(u, SCOPE).pathname));
/* files of this course only: a course at the site root must not claim one in a subfolder */
const mine = u => u.origin === SCOPE.origin && (APP_PATHS.has(u.pathname) || ['engine/', 'course/', 'icons/'].some(d => u.pathname.startsWith(SCOPE.pathname + d)));

function appKey(u) {
  const url = u instanceof URL ? u : new URL(u, self.registration.scope);
  return new Request(url.origin + url.pathname);
}

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await caches.open(CACHE);
    try {
      /* cache:'reload' skips the browser's HTTP cache so the new engine is really fetched */
      await c.addAll(APP.map(u => new Request(u, { cache: 'reload' })));
    } catch (err) {
      if (!(await c.keys()).length) await caches.delete(CACHE);
      throw err;                       /* this worker is dropped; the browser tries again on the next visit */
    }
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter(k => /^rev-v[\d.]+-/.test(k) && k.endsWith('-' + SCOPE_ID) && k !== CACHE).map(k => caches.delete(k)));
    let from3 = false;
    for (const k of names.filter(n => n.startsWith(LEGACY))) {
      const old = await caches.open(k);
      let left = 0;
      for (const req of await old.keys()) {
        const u = new URL(req.url);
        if (mine(u)) { await old.delete(req); if (/^rev-app-[0-3]\./.test(k)) from3 = true; }
        else if (u.origin === SCOPE.origin) left++;      /* another course still lives here */
      }
      if (!left) await caches.delete(k);
    }
    const c = await caches.open(CACHE);
    await Promise.all((await c.keys()).filter(req => req.url.includes('?') && mine(new URL(req.url)) && APP_PATHS.has(new URL(req.url).pathname)).map(req => c.delete(req)));
    await self.clients.claim();
    /* one-off bridge from engine 3.x: those pages only offer an "Update" bar, so reload them onto 4.x */
    if (from3) {
      const cs = await self.clients.matchAll({ type: 'window' });
      await Promise.all(cs.map(w => w.navigate(w.url).catch(() => {})));
    }
  })());
});

async function digest(res) {
  const buf = await res.arrayBuffer();
  const h = await crypto.subtle.digest('SHA-256', buf);
  return Array.from(new Uint8Array(h)).join(',');
}
let checking = null;
async function check() {
  const c = await caches.open(CACHE);
  const fresh = [];
  try {
    for (const u of APP) {
      const net = await fetch(new Request(u, { cache: 'no-store' }));
      if (net && net.ok) fresh.push([appKey(u), net]);
    }
  } catch (e) { return 0; }            /* offline, or a download broke off: never store half an update */
  let changed = 0;
  for (const [key, net] of fresh) {
    const old = await c.match(key);
    if (old && await digest(old.clone()) === await digest(net.clone())) continue;
    await c.put(key, net);
    if (old) changed++;                /* first fill is not an "update" */
  }
  return changed;
}
self.addEventListener('message', e => {
  if (!e.data || e.data.type !== 'check') return;
  if (!checking) checking = check().finally(() => { checking = null; });
  const src = e.source;
  e.waitUntil(checking.then(n => { if (n && src) src.postMessage({ type: 'update-ready', files: n }); }));
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || r.url.includes('sync.php')) return;
  const url = new URL(r.url);
  const fonts = /fonts\.(googleapis|gstatic)\.com$/.test(url.hostname);
  if (url.origin !== location.origin && !fonts) return;
  const isAppPath = url.origin === location.origin && APP_PATHS.has(url.pathname);
  const appFile = isAppPath || (url.origin === location.origin && r.mode === 'navigate');
  const key = appFile ? appKey(isAppPath ? url : './') : r;
  e.respondWith(caches.open(CACHE).then(async c => {
    const hit = appFile ? await c.match(key) : await c.match(key, { ignoreSearch: url.origin === location.origin });
    if (appFile && hit) return hit;  /* app files change only through check(), so the page can say so */
    const net = fetch(r).then(res => {
      if (res && (res.ok || res.type === 'opaque')) c.put(key, res.clone());
      return res;
    }).catch(async () => hit || (appFile && r.mode === 'navigate' ? (await c.match(appKey('./')) || await c.match(appKey('index.html'))) : undefined));
    return hit || net;
  }));
});
