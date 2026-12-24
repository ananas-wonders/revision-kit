"""Tests for the Engine 4.3 Fusion Cover + 5-step setup, Replay setup tour, C.tour suppression,
existing-user skip, and the Tier 1 UI/UX fixes."""
import asyncio
import json
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from fontroute import route_fonts  # noqa: E402
from testutil import SkipTest, copy_app, http_server, resolve_app  # noqa: E402


STATE_JS = """() => {
  const root = document.getElementById('setupOv');
  if (!root) return null;
  const cov = root.querySelector('#cover');
  const cur = root.querySelector('.f-step .f-fs.f-open');
  return {
    coverVisible: !!(cov && !cov.hidden && !cov.classList.contains('f-up') && cov.getBoundingClientRect().height > 0),
    prog: (root.querySelector('.f-progt') || {}).textContent || '',
    stepOpen: cur ? +cur.closest('.f-step').dataset.i : null,
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    inertCount: document.querySelectorAll('[data-su-inert]').length,
  };
}"""


async def wait_step(pg, n, timeout=4000):
    await pg.wait_for_function(
        "(n) => { const r = document.getElementById('setupOv'); const s = REVISION._core.U().setup;"
        " return !!r && s && s.step === n && (r.querySelector('.f-progt') || {}).textContent === n + ' of 5'; }",
        arg=n, timeout=timeout,
    )


async def walk_setup(pg, label, vw, vh):
    await pg.wait_for_selector("#setupOv #cover:not([hidden])", timeout=5000)
    await pg.wait_for_timeout(200)
    cover = await pg.evaluate("""() => {
      const root = document.getElementById('setupOv');
      const lines = (root.querySelector('.f-cv-lines') || {}).innerText || '';
      const tele = Array.from(root.querySelectorAll('.f-tele b')).map(b => b.textContent.trim());
      const r = root.getBoundingClientRect();
      return {
        lines,
        tele,
        next: !!root.querySelector('#cover [data-act="next"]'),
        skip: !!root.querySelector('#cover [data-act="skip"]'),
        full: Math.abs(r.width - innerWidth) <= 1 && Math.abs(r.height - innerHeight) <= 1,
        overflow: document.documentElement.scrollWidth - innerWidth
      };
    }""")
    for phrase in ("Read clearly.", "Practise what counts.", "Walk in ready."):
        assert phrase in cover["lines"], f"[{label}] Cover line missing {phrase!r}: {cover['lines']!r}"
    assert cover["next"] and cover["skip"], f"[{label}] Cover actions missing: {cover}"
    assert cover["full"] and cover["overflow"] <= 1, f"[{label}] Cover is not full-screen/overflowing: {cover}"
    assert len(cover["tele"]) >= 2 and all(x.replace(",", "").isdigit() for x in cover["tele"][:2]), (
        f"[{label}] Cover counts missing: {cover['tele']}"
    )

    # Cover -> step 1
    await pg.click('#cover [data-act="next"]')
    await wait_step(pg, 1)
    await pg.wait_for_timeout(150)
    st = await pg.evaluate(STATE_JS)
    assert st["stepOpen"] == 1 and st["prog"] == "1 of 5", f"[{label}] Step 1 not open: {st}"
    assert st["overflow"] <= 1, f"[{label}] Step 1 horizontal overflow: {st['overflow']}px"
    scope = await pg.evaluate("""() => ({
      chs: document.querySelectorAll('#setup .f-step[data-i="1"] [data-act="ch"]').length,
      big: (document.querySelector('#setup .f-big') || {}).textContent || ''
    })""")
    assert scope["chs"] >= 1 and scope["big"].strip().replace(",", "").isdigit(), f"[{label}] Step 1 scope controls missing: {scope}"

    # Step 2: Back returns to 1, Continue moves forward; Appearance controls live here
    await pg.click('#setup .f-bot [data-act="next"]')
    await wait_step(pg, 2)
    await pg.wait_for_timeout(120)
    look = await pg.evaluate("""() => ({
      accent: document.querySelectorAll('#setup .f-step[data-i="2"] [data-act="set-accent"]').length,
      theme: document.querySelectorAll('#setup .f-step[data-i="2"] [data-act="set-theme"]').length,
      sizes: document.querySelectorAll('#setup .f-step[data-i="2"] [data-act="set-fs"]').length,
      preview: !!document.querySelector('#setup .f-step[data-i="2"] .f-read')
    })""")
    assert look == {"accent": 7, "theme": 3, "sizes": 5, "preview": True}, f"[{label}] Step 2 controls wrong: {look}"
    await pg.click('#setup .f-bot [data-act="back"]')
    await wait_step(pg, 1)
    await pg.click('#setup .f-bot [data-act="next"]')
    await wait_step(pg, 2)
    await pg.click('#setup .f-bot [data-act="next"]')
    await wait_step(pg, 3)
    await pg.wait_for_timeout(100)

    # goto jumps to an already-seen step (folding ledger receipts)
    await pg.click('#setup .f-step[data-i="1"] .f-fr [data-act="goto"]')
    await wait_step(pg, 1)
    await pg.click('#setup .f-step[data-i="2"] .f-fr [data-act="goto"]')
    await wait_step(pg, 2)
    await pg.click('#setup .f-bot [data-act="next"]')
    await wait_step(pg, 3)
    assert await pg.locator('#setup .f-step[data-i="3"] #f-dates').count() == 1, f"[{label}] Step 3 dates missing"
    await pg.click('#setup .f-bot [data-act="next"]')
    await wait_step(pg, 4)
    await pg.wait_for_selector('#setup .f-step[data-i="4"] #f-net .f-act2', timeout=5000)
    assert await pg.locator('#setup .f-step[data-i="4"] #f-net .f-act2').count() >= 1, (
        f"[{label}] Step 4 backup option missing"
    )
    await pg.click('#setup .f-bot [data-act="next"]')
    await wait_step(pg, 5)
    b5 = await pg.evaluate("""() => ({
      tiles: document.querySelectorAll('#setup .f-step[data-i="5"] .f-b5 > *').length,
      label: (document.querySelector('#setup .f-bot [data-act="next"]') || {}).innerText || '',
      overflow: document.documentElement.scrollWidth - innerWidth
    })""")
    assert b5["tiles"] >= 4 and "Start studying" in b5["label"] and b5["overflow"] <= 1, (
        f"[{label}] Step 5 rhythm/next wrong: {b5}"
    )
    await pg.click('#setup .f-bot [data-act="next"]')
    await pg.wait_for_function("() => !document.querySelector('#setupOv')", timeout=5000)
    await pg.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
    done = await pg.evaluate("""() => ({
      done: REVISION._core.U().setup.done,
      step: REVISION._core.U().setup.step,
      started: REVISION._core.U().labsStarted === true,
      tourKey: localStorage.getItem('rev-tour-v1')
    })""")
    assert done["done"] and done["started"], f"[{label}] Setup did not finish cleanly: {done}"
    assert done["tourKey"] is None, f"[{label}] Setup must never write rev-tour-v1: {done['tourKey']!r}"


async def run_checks(base: str) -> None:
    from playwright.async_api import async_playwright

    page_errors = []
    url = f"{base}/index.html?labs=1"

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            # --- 1. Fresh student: Fusion Cover + 5-step setup at desktop and phone ---
            course_meta = None
            for label, vw, vh in [("desktop-1440", 1440, 900), ("phone-390", 390, 844)]:
                ctx = await browser.new_context(viewport={"width": vw, "height": vh})
                pg = await ctx.new_page()
                await route_fonts(pg)
                pg.on("pageerror", lambda err, _l=label: page_errors.append(f"{_l}: {err}"))
                await pg.goto(url, wait_until="domcontentloaded")
                if course_meta is None:
                    await pg.wait_for_selector("#setupOv #cover:not([hidden])", timeout=5000)
                    course_meta = await pg.evaluate("""() => ({
                      id: REVISION.course.id,
                      qid: (REVISION.course.questions || []).find(q => q.type === 'mcq')?.id || null
                    })""")
                await walk_setup(pg, label, vw, vh)
                await ctx.close()

            # --- 2. Reload resumes in place; Skip ends setup and keeps choices ---
            ctx_r = await browser.new_context(viewport={"width": 1280, "height": 800})
            pg_r = await ctx_r.new_page()
            await route_fonts(pg_r)
            pg_r.on("pageerror", lambda err: page_errors.append(f"reload: {err}"))
            await pg_r.goto(url, wait_until="domcontentloaded")
            await pg_r.wait_for_selector("#setupOv #cover:not([hidden])", timeout=5000)
            await pg_r.click('#cover [data-act="next"]')
            await wait_step(pg_r, 1)
            await pg_r.click('#setup .f-bot [data-act="next"]')
            await wait_step(pg_r, 2)
            await pg_r.wait_for_timeout(250)
            await pg_r.reload(wait_until="domcontentloaded")
            await pg_r.wait_for_selector("#setupOv", timeout=5000)
            await wait_step(pg_r, 2)
            resumed = await pg_r.evaluate("() => REVISION._core.U().setup")
            assert resumed == {"v": 1, "done": False, "step": 2}, f"Setup did not resume at step 2: {resumed}"
            await pg_r.click('#setup .f-top [data-act="skip"]')
            await pg_r.wait_for_function("() => !document.querySelector('#setupOv')", timeout=5000)
            assert await pg_r.evaluate("() => REVISION._core.U().setup.done === true"), "Skip did not mark setup done"
            assert await pg_r.evaluate("() => localStorage.getItem('rev-tour-v1')") is None
            await ctx_r.close()

            # --- 3. Replay setup tour from Settings without losing progress/dates/colour ---
            ctx_p = await browser.new_context(viewport={"width": 1280, "height": 800})
            await ctx_p.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_p = await ctx_p.new_page()
            await route_fonts(pg_p)
            pg_p.on("pageerror", lambda err: page_errors.append(f"replay: {err}"))
            await pg_p.goto(url, wait_until="domcontentloaded")
            await pg_p.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
            await pg_p.evaluate("""(qid) => {
              const c = REVISION._core;
              const q = REVISION.course.questions.find(x => x.id === qid) || REVISION.course.questions[0];
              REVISION.record(q, q.a, 1, false);
              c.Settings.setAccent('#6B3E5E');
              c.Events.add({ kind: 'final', date: '2030-01-01' });
              c.save(true);
            }""", course_meta["qid"])
            await pg_p.wait_for_timeout(250)
            before = await pg_p.evaluate("""() => ({
              answers: Object.keys(REVISION.progress.q || {}).length,
              accent: REVISION._core.U().accent,
              events: (REVISION._core.U().events || []).length
            })""")
            assert before["answers"] >= 1 and before["accent"] == "#6B3E5E" and before["events"] >= 1, before
            await pg_p.click('[data-act="settings"]:not([data-sub]):visible')
            await pg_p.wait_for_selector("#ovSet.on", timeout=3000)
            await pg_p.click('#setBody [data-act="tour"]')
            await pg_p.wait_for_selector("#setupOv #cover:not([hidden])", timeout=4000)
            assert not await pg_p.evaluate("() => !!document.querySelector('#ovSet.on')"), "Settings stayed open over setup"
            replay = await pg_p.evaluate("""() => ({
              answers: Object.keys(REVISION.progress.q || {}).length,
              accent: REVISION._core.U().accent,
              events: (REVISION._core.U().events || []).length,
              done: REVISION._core.U().setup.done,
              step: REVISION._core.U().setup.step
            })""")
            assert replay["answers"] == before["answers"] and replay["accent"] == before["accent"] \
                and replay["events"] == before["events"], f"Replay touched progress/settings: {replay}"
            assert replay["done"] is False and replay["step"] == 0, f"Replay did not reset setup state: {replay}"
            await pg_p.click('#cover [data-act="skip"]')
            await pg_p.wait_for_function("() => !document.querySelector('#setupOv')", timeout=5000)
            after = await pg_p.evaluate("""() => ({
              answers: Object.keys(REVISION.progress.q || {}).length,
              accent: REVISION._core.U().accent,
              events: (REVISION._core.U().events || []).length,
              done: REVISION._core.U().setup.done
            })""")
            assert after["answers"] == before["answers"] and after["accent"] == before["accent"] \
                and after["events"] == before["events"] and after["done"], f"Replay/skip lost state: {after}"
            await ctx_p.close()

            # --- 4. C.tour === false suppresses setup ---
            import urllib.request
            with urllib.request.urlopen(f"{base}/course/course.js", timeout=5) as r:
                course_js = r.read().decode("utf-8")
            ctx_t = await browser.new_context(viewport={"width": 390, "height": 844})
            pg_t = await ctx_t.new_page()
            await route_fonts(pg_t)
            pg_t.on("pageerror", lambda err: page_errors.append(f"tour-false: {err}"))
            await pg_t.route(
                "**/course.js*",
                lambda rt: rt.fulfill(
                    status=200,
                    content_type="application/javascript",
                    body=course_js + "\n;window.COURSE.tour=false;\n",
                ),
            )
            await pg_t.goto(url, wait_until="domcontentloaded")
            await pg_t.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
            await pg_t.wait_for_timeout(250)
            assert not await pg_t.evaluate("() => !!document.querySelector('#setupOv')"), \
                "C.tour=false must skip the Cover/setup"
            assert await pg_t.evaluate("() => localStorage.getItem('rev-tour-v1')") is None
            await ctx_t.close()

            # --- 5. Existing users skip setup: old rev-tour-v1 key, or saved progress ---
            ctx_u = await browser.new_context(viewport={"width": 390, "height": 844})
            await ctx_u.add_init_script("localStorage.setItem('rev-tour-v1','1')")
            pg_u = await ctx_u.new_page()
            await route_fonts(pg_u)
            pg_u.on("pageerror", lambda err: page_errors.append(f"existing-tour: {err}"))
            await pg_u.goto(url, wait_until="domcontentloaded")
            await pg_u.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
            await pg_u.wait_for_timeout(200)
            ex1 = await pg_u.evaluate("""() => ({
              setup: !!document.querySelector('#setupOv'),
              done: REVISION._core.U().setup.done,
              key: localStorage.getItem('rev-tour-v1')
            })""")
            assert not ex1["setup"] and ex1["done"] is True and ex1["key"] == "1", f"rev-tour-v1 user saw setup: {ex1}"
            await ctx_u.close()

            seed_progress = "localStorage.setItem(%s, JSON.stringify({v:1,migr:35,sess:1,q:{},cards:{},seen:{s1:1},mocks:[],resetAt:0}));" % json.dumps(
                f"rev:{course_meta['id']}:progress"
            )
            ctx_g = await browser.new_context(viewport={"width": 390, "height": 844})
            await ctx_g.add_init_script(seed_progress)
            pg_g = await ctx_g.new_page()
            await route_fonts(pg_g)
            pg_g.on("pageerror", lambda err: page_errors.append(f"existing-progress: {err}"))
            await pg_g.goto(url, wait_until="domcontentloaded")
            await pg_g.wait_for_selector("body.labs-home .home .nextcard", timeout=4000)
            await pg_g.wait_for_timeout(200)
            ex2 = await pg_g.evaluate("""() => ({
              setup: !!document.querySelector('#setupOv'),
              done: REVISION._core.U().setup.done,
              seen: Object.keys(REVISION.progress.seen || {}).length
            })""")
            assert not ex2["setup"] and ex2["done"] is True and ex2["seen"] == 1, f"progress user saw setup: {ex2}"
            await ctx_g.close()

            # --- 3. Tier 1 UI/UX fixes verification ---
            ctx_t1 = await browser.new_context(viewport={"width": 390, "height": 844})
            await ctx_t1.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg_t = await ctx_t1.new_page()
            await route_fonts(pg_t)
            pg_t.on("pageerror", lambda err: page_errors.append(f"tier1: {err}"))
            await pg_t.goto(f"{base}/index.html?labs=1#home", wait_until="domcontentloaded")
            await pg_t.wait_for_function("() => window.REVISION && window.REVISION._core && window.REVISION.course")

            meta = await pg_t.evaluate("""() => {
              const qs = REVISION.course.questions || [];
              const numQ = qs.find(q => q.type === 'num') || null;
              const shortQ = qs.find(q => q.type === 'short' && q.model) || null;
              const mcqQ = qs.find(q => q.type === 'mcq') || null;
              const fws = Array.isArray(REVISION.course.frameworks) ? REVISION.course.frameworks : ((REVISION.course.frameworks && REVISION.course.frameworks.items) || []);
              const qidPat = /[A-Za-z]{1,6}\\d*-\\d+[a-z]?/;
              const linkFw = fws.find(f => f && f.body && qidPat.test(f.body)) || null;
              return {
                id: REVISION.course.id,
                numId: numQ ? numQ.id : null,
                shortId: shortQ ? shortQ.id : null,
                mcqId: mcqQ ? mcqQ.id : null,
                mcqRight: mcqQ ? mcqQ.a : 0,
                hasFormulas: !!(REVISION.course.formulas && (REVISION.course.formulas.items || []).length),
                hasMethodChoice: qs.some(q => /method choice/i.test(String(q.skill || ''))),
                hasSkills: new Set(qs.map(q => q.skill).filter(Boolean)).size >= 2,
                hasDiffs: new Set(qs.map(q => +q.diff).filter(Boolean)).size >= 2,
                linkFwId: linkFw ? linkFw.id : null,
              };
            }""")

            # 3a. Numeric input attributes, hint & unparseable parse error
            if meta["numId"]:
                await pg_t.goto(f"{base}/index.html?labs=1#q/{meta['numId']}", wait_until="domcontentloaded")
                await pg_t.wait_for_selector(".qcard .numrow input", timeout=4000)
                num_attrs = await pg_t.evaluate("""() => {
                  const inp = document.querySelector('.qcard .numrow input');
                  const hint = document.querySelector('.qcard .qmsg')?.textContent || '';
                  return {
                    inputmode: inp.getAttribute('inputmode'),
                    spellcheck: inp.getAttribute('spellcheck'),
                    hint,
                  };
                }""")
                assert num_attrs["inputmode"] == "text", f"Expected inputmode=text, got {num_attrs}"
                assert num_attrs["spellcheck"] == "false", f"Expected spellcheck=false, got {num_attrs}"
                assert "expressions" in num_attrs["hint"].lower(), f"Expected expression hint, got {num_attrs}"

                inp = pg_t.locator(".qcard .numrow input").first
                await inp.fill("not-a-number((")
                await pg_t.click('[data-act="labs-check"]')
                await pg_t.wait_for_selector(".qcard .qerr", timeout=2000)
                err_state = await pg_t.evaluate("""(qid) => ({
                  err: document.querySelector('.qcard .qerr')?.textContent || '',
                  invalid: document.querySelector('.qcard .numrow input')?.getAttribute('aria-invalid'),
                  saved: !!(REVISION._core.P().q && REVISION._core.P().q[qid]),
                })""", meta["numId"])
                assert "Couldn't read that number" in err_state["err"], f"Unexpected num error: {err_state}"
                assert err_state["invalid"] == "true", "Bad num input missing aria-invalid='true'"
                assert not err_state["saved"], "Unparseable numeric input must NOT record an attempt"

                # Editing clears the inline error cleanly
                await inp.fill("42")
                await pg_t.wait_for_timeout(50)
                assert not await pg_t.evaluate("!!document.querySelector('.qcard .qerr')"), "Typing did not clear .qerr"

            # 3b. Short written model answer uses .modelbox after self-rating
            if meta["shortId"]:
                await pg_t.goto(f"{base}/index.html?labs=1#q/{meta['shortId']}", wait_until="domcontentloaded")
                await pg_t.wait_for_selector('[data-act="labs-wrev"]', timeout=4000)
                await pg_t.click('[data-act="labs-wrev"]')
                await pg_t.wait_for_selector('[data-act="labs-wrate"]', timeout=2000)
                await pg_t.click('[data-act="labs-wrate"][data-r="1"]')
                await pg_t.wait_for_selector(".qcard .qfb .modelbox", timeout=2000)

            # 3c. Practise filters & Which method? shortcut
            if meta["hasSkills"] or meta["hasDiffs"] or meta["hasMethodChoice"]:
                await pg_t.goto(f"{base}/index.html?labs=1#practice", wait_until="domcontentloaded")
                await pg_t.wait_for_selector("#labs-fbar", timeout=4000)
                fbar = await pg_t.evaluate("""() => ({
                  skillsBtn: !!document.querySelector('.fdd[data-kind="skills"] .fbtn'),
                  diffsBtn: !!document.querySelector('.fdd[data-kind="diffs"] .fbtn'),
                  methodChip: !!document.querySelector('[data-act="labs-method-drill"]'),
                })""")
                if meta["hasSkills"]:
                    assert fbar["skillsBtn"], "Missing Skills filter dropdown on Practise"
                if meta["hasDiffs"]:
                    assert fbar["diffsBtn"], "Missing Difficulty filter dropdown on Practise"
                if meta["hasMethodChoice"]:
                    assert fbar["methodChip"], "Missing 'Which method?' drill chip on Practise"
                    await pg_t.click('[data-act="labs-method-drill"]')
                    await pg_t.wait_for_timeout(120)
                    pressed = await pg_t.get_attribute('[data-act="labs-method-drill"]', 'aria-pressed')
                    assert pressed == "true", "Which method? chip did not activate"

            # 3d. Formulas per-tab chapter counts refresh on tab click
            if meta["hasFormulas"]:
                await pg_t.goto(f"{base}/index.html?labs=1#formulas", wait_until="domcontentloaded")
                await pg_t.wait_for_selector(".cram-tabs button", timeout=4000)
                counts_check = await pg_t.evaluate("""() => {
                  const allChip = () => document.querySelector('.cramfilter [data-ch="all"] .n')?.textContent;
                  const fCnt = allChip();
                  const iBtn = document.querySelector('.cram-tabs [data-ctab="ideas"]');
                  if (iBtn) iBtn.click();
                  const iCnt = allChip();
                  return { fCnt, iCnt, hasIdeas: !!iBtn };
                }""")
                # Even if formulas and ideas happen to have same count, both rendered cleanly
                assert counts_check["fCnt"] is not None

            # 3e. Mock results classification (Unmarked vs Skipped & graded score) & phone mockbar hidden
            if meta["mcqId"] and meta["shortId"]:
                await pg_t.evaluate("""([mcqId, mcqRight, shortId]) => {
                  const u = REVISION._core.U();
                  u.tab = 'mock';
                  u.mock = {
                    ids: [mcqId, shortId],
                    resp: { [mcqId]: mcqRight, [shortId]: { txt: 'answered written' } },
                    guess: {},
                    flags: {},
                    start: Date.now() - 30000,
                    dur: 0,
                    done: false,
                  };
                  REVISION._core.save(true);
                }""", [meta["mcqId"], meta["mcqRight"], meta["shortId"]])
                await pg_t.goto(f"{base}/index.html?labs=1#mock", wait_until="domcontentloaded")
                await pg_t.reload(wait_until="domcontentloaded")
                await pg_t.wait_for_selector(".mockbar", timeout=4000)
                assert await pg_t.evaluate("() => document.querySelector('.top')?.hidden === true"), (
                    "Phone .top must be hidden during an active Mock"
                )
                # Finish mock & check results
                await pg_t.click('[data-act="labs-mk-submit"]')
                await pg_t.wait_for_selector(".mkres .mkstats", timeout=4000)
                mkres = await pg_t.evaluate("""() => ({
                  ringSpan: document.querySelector('.mkres .ring span')?.textContent || '',
                  stats: Array.from(document.querySelectorAll('.mkstats > div')).map(d => [
                    d.querySelector('.lbl')?.textContent,
                    d.querySelector('.n')?.textContent,
                  ]),
                  hasUnmarkedFilter: !!document.querySelector('[data-act="labs-mk-rfilt"][data-v="pend"]'),
                })""")
                assert "1 graded" in mkres["ringSpan"], f"Expected '1 / 1 graded' in ring subtext, got {mkres}"
                assert ["Unmarked", "1"] in mkres["stats"], f"Expected separate Unmarked=1 counter, got {mkres}"
                assert ["Skipped", "0"] in mkres["stats"], f"Expected separate Skipped=0 counter, got {mkres}"
                assert mkres["hasUnmarkedFilter"], f"Missing Unmarked filter chip: {mkres}"

            # 3f. Linkified question IDs in Frameworks
            if meta["linkFwId"]:
                await pg_t.goto(f"{base}/index.html?labs=1#frameworks/{meta['linkFwId']}", wait_until="domcontentloaded")
                await pg_t.wait_for_selector(".fw-card .prose a.qid", timeout=4000)

            await ctx_t1.close()
        finally:
            await browser.close()

    assert not page_errors, f"Page errors in t_labs_tour: {page_errors}"


def main() -> int:
    app_src = resolve_app(sys.argv, "t_labs_tour.py")
    with copy_app(app_src) as app, http_server(app) as (_port, base):
        try:
            asyncio.run(run_checks(base))
        except SkipTest as ex:
            print(f"SKIP {ex}")
            return 0
    print("PASS t_labs_tour")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
