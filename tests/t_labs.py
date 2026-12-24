"""Labs shell and plan-08 proof for any built app (plan 09 B1-B5).

Course-agnostic: everything is read from REVISION.course, so run_all.py can point it at
the template or any other build. Checks the frozen REVISION._core surface, that
engine/labs.js loads and stays inert, ?labs=1 still renders Classic, and Settings has the
Labs switch and persists U.labs. Then, when the course has a section with checks: the
hash links (#notes/<ch>/s-<sec> and #notes/<ch>/<sec> plus a C.secAlias old id), the plan-08
notes styles, the derived section marks and the first paint (a stubbed Labs screen must take
it, not Classic). Courses without checks print SKIP for those parts.
"""
import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

from playwright.async_api import async_playwright

CORE_KEYS = {
    "C", "P", "U", "save", "now", "record", "status", "grade", "numOK", "answered", "parseNum",
    "optOrder", "todaySet", "dailyTarget", "examDate", "Search", "Viewer", "Figs", "Sync",
    "Upd", "Install", "toast", "openOv", "closeOv", "hashFor", "applyHash", "buzz", "ICO",
    "esc", "strip", "Mock", "Settings", "Events", "modal", "guardAccent",
    "Tour", "linkifyQids", "chSg", "chPl",
    "Backup", "Pace", "navSlot", "openSettings", "setTab", "stash",
}


async def _classic(pg):
    return await pg.evaluate(
        """() => ({
            view: document.body.dataset.view,
            hero: !!document.querySelector('#view .hero'),
            cards: document.querySelectorAll('#view .card').length
        })"""
    )


async def _heading_on_screen(pg, sid):
    """The <h3 id="s-<sid>"> exists and is revealed in the viewport (not folded away)."""
    return await pg.evaluate(
        """(sid) => {
            const el = document.getElementById('s-' + sid);
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return {top: r.top, bottom: r.bottom, vh: innerHeight, shown: el.offsetParent !== null};
        }""",
        sid,
    )


async def run(app: Path):
    errs = []
    url = (app / "index.html").resolve().as_uri()

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            ctx = await browser.new_context(viewport={"width": 375, "height": 780})
            await ctx.add_init_script("localStorage.setItem('rev-tour-v1','done')")
            pg = await ctx.new_page()
            await route_fonts(pg)
            pg.on("pageerror", lambda e: errs.append(str(e)))

            await pg.goto(url + "?classic=1")
            await pg.wait_for_timeout(300)

            core = await pg.evaluate(
                "() => ({keys: Object.keys(REVISION._core).sort(), frozen: Object.isFrozen(REVISION._core),"
                " p: typeof REVISION._core.P, u: typeof REVISION._core.U})"
            )
            assert core["frozen"], "REVISION._core is not frozen"
            assert set(core["keys"]) == CORE_KEYS, (
                f"_core keys differ: extra={set(core['keys']) - CORE_KEYS} missing={CORE_KEYS - set(core['keys'])}"
            )
            assert core["p"] == "function" and core["u"] == "function", "P/U must be getters"

            fields = await pg.evaluate(
                "() => ({seen: REVISION._core.P().seen, classic: REVISION._core.U().classic,"
                " resume: REVISION._core.U().resume, prSeed: REVISION._core.U().prSeed, migr: REVISION._core.P().migr})"
            )
            assert isinstance(fields["seen"], dict), "P.seen missing"
            resume = fields["resume"]
            assert fields["classic"] is None and isinstance(resume, dict) and set(resume) == {"view", "sec", "beat", "y"}, \
                f"U defaults wrong: {fields}"
            assert fields["prSeed"], "U.prSeed must be a persisted seed"
            assert fields["migr"] == 35, f"P.migr should be 35, got {fields['migr']}"

            labs = await pg.evaluate("() => ({has: !!window.REVISION_LABS, enabled: REVISION_LABS.enabled(), render: REVISION_LABS.render()})")
            assert labs["has"], "engine/labs.js did not load"
            assert labs["enabled"] is False and labs["render"] is False, f"?classic=1 must render Classic: {labs}"
            classic = await _classic(pg)
            assert classic["view"] == "home" and classic["hero"] and classic["cards"] > 0, f"Classic did not render: {classic}"

            # Engine 4.0: plain index.html activates the new layout by default when sections/chapters exist.
            has_secs = await pg.evaluate("() => !!(REVISION.course.sections && REVISION.course.sections.length && REVISION.course.notes)")
            await pg.goto(url)
            await pg.wait_for_timeout(300)
            on = await pg.evaluate("() => ({enabled: REVISION_LABS.enabled(), render: REVISION_LABS.render()})")
            assert on["enabled"] is True and on["render"] is True, f"4.0 default wrong: {on}"
            assert await pg.evaluate("() => document.body.classList.contains('labs-on')"), "4.0 did not activate new layout on home"

            # Settings has the Classic layout switch and it persists in U.classic.
            set_btn = '[data-act="settings"]:not([data-sub]):visible'
            await pg.click(set_btn)
            await pg.wait_for_selector("#ovSet.on", timeout=3000)
            row = await pg.evaluate(
                """() => {
                    const b = document.querySelector('[data-act="set-classic"]');
                    return b ? {checked: b.getAttribute('aria-checked'), text: b.closest('.setrow').innerText} : null;
                }"""
            )
            assert row and "Classic layout" in row["text"], f"Classic layout row missing in Settings: {row}"
            await pg.click('[data-act="set-classic"]')
            assert await pg.evaluate("() => REVISION._core.U().classic === true"), "switch did not set U.classic"
            assert (await _classic(pg))["hero"], "Turning Classic layout on did not restore Classic immediately"

            # Device-local and sticky: U.classic survives a reload.
            await pg.keyboard.press("Escape")
            # settings save on a 150 ms debounce; flush before reloading
            await pg.evaluate("() => window.dispatchEvent(new Event('pagehide'))")
            await pg.wait_for_function("() => (localStorage.getItem('rev:' + REVISION.course.id + ':ui') || '').includes('\"classic\":true')", timeout=4000)
            await pg.reload()
            await pg.wait_for_timeout(300)
            assert await pg.evaluate("() => REVISION._core.U().classic === true"), "U.classic did not persist"
            assert (await _classic(pg))["hero"], "Reloading with U.classic=true did not keep Classic"

            await pg.click('.top [data-act="settings"]:not([data-sub])')
            await pg.wait_for_selector("#ovSet.on", timeout=3000)
            await pg.click('[data-act="set-classic"]')
            assert await pg.evaluate("() => REVISION._core.U().classic === false"), "switch did not clear U.classic"
            await pg.goto(url)
            await pg.wait_for_timeout(250)
            assert await pg.evaluate("() => document.body.classList.contains('labs-on')"), "Turning Classic off did not restore new layout"

            assert not errs, f"Page errors: {errs}"
            print(f"PASS t_labs ({app.name}: core frozen, 4.0 default + Classic switch + Classic unchanged)")

            # Everything below runs on a local copy of the app so the course file can be adjusted.
            with copy_app(app) as tmp, http_server(tmp) as (_port, base):
                cj = tmp / "course" / "course.js"

                async def no_sw(route):
                    # the service worker would serve the unpatched course.js from its cache
                    await route.abort()

                ctx2 = await browser.new_context(viewport={"width": 375, "height": 780})
                await ctx2.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                await ctx2.route("**/sw.js", no_sw)
                pg2 = await ctx2.new_page()
                await route_fonts(pg2)
                pg2.on("pageerror", lambda e: errs.append(str(e)))
                await pg2.goto(f"{base}/index.html?classic=1")
                await pg2.wait_for_timeout(250)

                info = await pg2.evaluate(
                    """() => {
                        const c = REVISION.course || {};
                        return {
                            sections: (c.sections || []).map(s => ({id: s.id, ch: s.ch, checks: s.checks || []})),
                            secAlias: c.secAlias || {}
                        };
                    }"""
                )
                anchored = await pg2.evaluate(
                    """() => {
                        const c = REVISION.course || {}, notes = c.notes || {};
                        const byCh = {};
                        (c.sections || []).forEach(s => {
                            if (String(notes[s.ch] || '').indexOf('id="s-' + s.id + '"') >= 0)
                                (byCh[s.ch] = byCh[s.ch] || []).push(s);
                        });
                        const groups = Object.keys(byCh).map(ch => byCh[ch]);
                        if (!groups.length) return [];
                        const g = groups.find(l => l.length > 1) || groups[0];
                        return [{id: g[g.length - 1].id, ch: g[g.length - 1].ch, deep: g.length > 1}];
                    }"""
                )
                hash_sec = anchored[0] if anchored else None
                section_ids = {s["id"] for s in info["sections"]}

                # C.secAlias: use a real one, or add one to the copy mapping an old id onto this section.
                alias = next(((o, n) for o, n in info["secAlias"].items() if o not in section_ids), None)
                if not alias and hash_sec:
                    alias = ("legacy-" + hash_sec["id"], hash_sec["id"])
                    src = cj.read_text(encoding="utf-8")
                    m = re.search(r"window\.COURSE\s*=\s*\{", src)
                    assert m, "course.js must assign window.COURSE = {...}"
                    src = src[:m.end()] + '\n  secAlias: {"%s": "%s"},' % alias + src[m.end():]
                    cj.write_text(src, encoding="utf-8")

                if hash_sec:
                    # Regression: a copied/TOC link carries s-<sec>; a bare id and an old alias must
                    # work too. Pick a section below the fold so "revealed" means it really scrolled.
                    async def revealed(sid, label):
                        h = await _heading_on_screen(pg2, sid)
                        y = await pg2.evaluate("() => window.scrollY")
                        assert h and h["shown"] and -8 <= h["top"] < h["vh"] * 0.8 and h["bottom"] > 0, \
                            f"{label} did not reveal #s-{sid}: {h}"
                        if hash_sec["deep"]:
                            assert y > 50, f"{label} did not scroll to #s-{sid} (scrollY={y})"

                    for frag in (f"?classic=1#notes/{hash_sec['ch']}/s-{hash_sec['id']}",
                                 f"?classic=1#notes/{hash_sec['ch']}/{hash_sec['id']}"):
                        await pg2.goto(f"{base}/index.html{frag}")
                        await pg2.wait_for_timeout(400)
                        await revealed(hash_sec["id"], frag)
                    if alias:
                        old, new = alias
                        ch = next((s["ch"] for s in info["sections"] if s["id"] == new), hash_sec["ch"])
                        await pg2.goto(f"{base}/index.html?classic=1#notes/{ch}/{old}")
                        await pg2.wait_for_timeout(400)
                        await revealed(new, f"alias {old}")
                    print(f"PASS t_labs hash links ({app.name}: s-<sec>, <sec>, alias)")
                else:
                    print(f"SKIP t_labs hash links ({app.name}: no section anchor in the notes)")

                # Plan 08 markup in Classic Notes (B5): lede, beat heading, details.try,
                # footer.src and a qcheck link into Practice.
                sec = next((s for s in info["sections"] if s["checks"]), None)
                if not sec:
                    print(f"SKIP t_labs plan-08 markup ({app.name}: no section with checks)")
                else:
                    sid, ch, qid = sec["id"], sec["ch"], sec["checks"][0]
                    has_qcheck = await pg2.evaluate(
                        "(ch) => String((REVISION.course.notes || {})[ch] || '').indexOf('class=\"qcheck\"') >= 0", ch
                    )
                    patched = False
                    if not has_qcheck:
                        patched = True
                        # older build: plant one of each piece after the real section heading.
                        # Blank out comments first so a mention in the schema comment cannot match.
                        src = cj.read_text(encoding="utf-8")
                        clean = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group(0)), src, flags=re.S)
                        head = re.search(r'<h3\b[^>]*\bid="s-' + re.escape(sid) + r'"[^>]*>', clean)
                        assert head, f"no <h3 id='s-{sid}'> in course.js to plant plan-08 markup after"
                        end = clean.find("</h3>", head.end())
                        assert end >= 0, f"unclosed <h3 id='s-{sid}'> in course.js"
                        end += len("</h3>")
                        markup = (
                            '\n<p class="lede">A short lede for the section.</p>'
                            f'\n<h4 id="b-{sid}-1">Beat one</h4>'
                            f'\n<div class="qcheck" data-q="{qid}"></div>'
                            '\n<details class="try"><summary>Predict: what happens first?</summary><div>Then check.</div></details>'
                            '\n<footer class="src">Slides 1–2</footer>'
                        )
                        cj.write_text(src[:end] + markup + src[end:], encoding="utf-8")

                    await pg2.goto(f"{base}/index.html?classic=1#notes/{ch}")
                    if patched:
                        # a hash-only goto is same-document; reload so the patched course.js is read
                        await pg2.reload()
                    await pg2.wait_for_selector("#notesBody .qcheckb", timeout=5000)
                    styles = await pg2.evaluate(
                        """() => {
                            const q = s => document.querySelector('#notesBody ' + s);
                            const cs = el => getComputedStyle(el);
                            const lede = q('p.lede'), beat = q('h4[id^="b-"]'), tryd = q('details.try'), foot = q('footer.src');
                            return {
                                lede: lede ? /Literata/.test(cs(lede).fontFamily) : null,
                                beat: beat ? /Archivo/.test(cs(beat).fontFamily) : null,
                                tryFlex: tryd ? cs(tryd.querySelector('summary')).display : null,
                                footPx: foot ? parseFloat(cs(foot).fontSize) : null,
                                qcheck: !!q('.qcheckb')
                            };
                        }"""
                    )
                    assert styles["qcheck"], f"qcheck did not render a Check yourself link: {styles}"
                    if styles["lede"] is not None:
                        assert styles["lede"], f"p.lede not styled: {styles}"
                    if styles["beat"] is not None:
                        assert styles["beat"], f"h4[id^=b-] not styled: {styles}"
                    if styles["tryFlex"] is not None:
                        assert styles["tryFlex"] == "flex", f"details.try has no summary chevron row: {styles}"
                    if styles["footPx"] is not None:
                        assert styles["footPx"] < 12, f"footer.src is not small and muted: {styles}"

                    # B3: marks are derived; finishing a section's checks writes P.seen.
                    marks = await pg2.evaluate(
                        "(sid) => ({seen: REVISION.marks.seen(sid), checked: REVISION.marks.checked(sid),"
                        " solid: REVISION.marks.solid(sid)})", sid
                    )
                    assert marks == {"seen": False, "checked": False, "solid": False}, f"fresh marks wrong: {marks}"
                    typed = await pg2.evaluate(
                        """(sid) => {
                            const c = REVISION._core;
                            const sec = (c.C.sections || []).find(s => s.id === sid);
                            const right = q => {
                                const t = q.type || 'mcq';
                                if (t === 'tf') return q.a ? 0 : 1;
                                if (t === 'mcq' || t === 'multi') return q.a;
                                if (t === 'num') return (q.parts || []).map(p => String(p.a));
                                if (t === 'cloze') return (q.a || []).map(a => String([].concat(a)[0]));
                                if (t === 'match') return (q.pairs || []).map((_, i) => i);
                                if (t === 'order') return (q.items || []).map((_, i) => i);
                                return {txt: 'x'};
                            };
                            const missing = [];
                            (sec.checks || []).forEach(id => {
                                const q = (c.C.questions || []).find(x => x.id === id);
                                if (!q) { missing.push(id); return; }
                                const resp = right(q);
                                let r = c.grade(q, resp);
                                if (r == null) r = 1;
                                c.record(q, resp, r, false);
                            });
                            return {seen: REVISION.marks.seen(sid), checked: REVISION.marks.checked(sid),
                                    stored: !!REVISION._core.P().seen[sid], missing};
                        }""",
                        sid,
                    )
                    assert not typed["missing"], f"section {sid} lists unknown checks: {typed['missing']}"
                    assert typed["checked"] and typed["seen"] and typed["stored"], \
                        f"finishing the checks did not mark the section seen: {typed}"

                    qid = await pg2.get_attribute("#notesBody .qcheckb", "data-q")
                    await pg2.click("#notesBody .qcheckb")
                    await pg2.wait_for_selector(f'#view article.q[data-qid="{qid}"]', timeout=4000)
                    assert await pg2.evaluate("() => location.hash") == f"#q/{qid}", "qcheck did not open Practice"
                    print(f"PASS t_labs plan-08 markup ({app.name}: lede, beats, try, src, qcheck)")

                # A Labs screen must be able to take the first paint: app.js defers its first
                # render to DOMContentLoaded, after engine/labs.js has executed.
                async def labs_stub(route):
                    await route.fulfill(
                        status=200,
                        content_type="application/javascript",
                        body="window.REVISION_LABS={render(){document.body.dataset.labsStub='1';return true;}};",
                    )

                ctx3 = await browser.new_context(viewport={"width": 375, "height": 780})
                await ctx3.add_init_script("localStorage.setItem('rev-tour-v1','done')")
                await ctx3.route("**/sw.js", no_sw)
                await ctx3.route("**/engine/labs.js*", labs_stub)
                pg3 = await ctx3.new_page()
                await route_fonts(pg3)
                pg3.on("pageerror", lambda e: errs.append(str(e)))
                await pg3.goto(f"{base}/index.html?labs=1")
                await pg3.wait_for_selector('body[data-labs-stub="1"]', timeout=4000)
                assert await pg3.evaluate("() => document.querySelectorAll('#view .card').length") == 0, \
                    "Classic painted before the Labs shell could take the first render"

                assert not errs, f"Page errors: {errs}"
                print(f"PASS t_labs first paint ({app.name}: deferred render lets Labs take it)")
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(run(resolve_app(sys.argv)))
