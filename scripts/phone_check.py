#!/usr/bin/env python3
"""Phone-width layout check for a built revision app.

Opens the app at phone widths, walks every tab, clicks through each mode
switch and action on each screen (no resets, no sync), opens search,
settings and the More sheet, and runs the guided tour. After each step it
reports anything that sticks out past the screen edge or would make a
phone browser zoom the whole page out, and checks across 5 scroll positions
that no visible FAB overlaps any visible tappable element.

Long unbroken text (file paths, URLs, formulas) is the usual cause:
one wide line makes the phone shrink every screen to fit it.

usage: python3 scripts/phone_check.py <app-folder> [--widths 320,375] [--shots DIR] [--scale 150] [--classic]
exit code 0 = clean, 1 = problems found.
Needs: pip install playwright && playwright install chromium
"""
import argparse
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from playwright.async_api import async_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'tests'))
from fontroute import route_fonts

SKIP = re.compile(r'reset|clear|sync|import|export|download|backup|close|tour|theme|set-|font|print|totop|zoom|pr-more|flag|erase|delete|qlink|nlink|copy')

PROBE = r"""()=>{const W=document.documentElement.clientWidth,o={};
for(const e of document.querySelectorAll('body *')){const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;
 if(e.closest('.fig-scroll'))continue; if(getComputedStyle(e).visibility==='hidden')continue;
 let p=e.parentElement,cl=false;while(p&&p!==document.body){if(getComputedStyle(p).overflowX!=='visible'){const pr=p.getBoundingClientRect();if(pr.right<=W+1&&pr.left>=-1){cl=true;break}}p=p.parentElement}
 if(cl)continue;
 if(r.right>W+1||(r.left<-1&&r.right>0)){const k=(e.tagName+'.'+[...e.classList].join('.')).slice(0,50)+' in .'+(e.parentElement.className+'').slice(0,30);o[k]=Math.max(o[k]||0,Math.round(r.right))}}
return {sw:document.scrollingElement.scrollWidth,W,over:Object.entries(o).sort((a,b)=>b[1]-a[1]).slice(0,5)}}"""

FAB_PROBE = r"""()=>{
if(document.querySelector('.ov.on, #tourOv.on'))return [];
const fabs=[...document.querySelectorAll('.fabs .fab')];
const visFabs=[];
for(const f of fabs){
  const cs=getComputedStyle(f);
  const wrap=f.closest('.fabs');
  const pcs=wrap?getComputedStyle(wrap):cs;
  if(cs.display==='none'||cs.visibility==='hidden'||parseFloat(cs.opacity)<0.05||cs.pointerEvents==='none')continue;
  if(pcs.display==='none'||pcs.visibility==='hidden'||parseFloat(pcs.opacity)<0.05||pcs.pointerEvents==='none')continue;
  const r=f.getBoundingClientRect();
  if(r.width<=0||r.height<=0||r.bottom<=0||r.top>=window.innerHeight)continue;
  visFabs.push({r,name:f.id||f.dataset.act||f.className});
}
if(!visFabs.length)return [];
const hits=[];
const targets=document.querySelectorAll('main .opt, main button, main a, main input, main textarea, main select, main [data-act]');
for(const t of targets){
  if(t.closest('.fabs'))continue;
  const cs=getComputedStyle(t);
  if(cs.display==='none'||cs.visibility==='hidden'||parseFloat(cs.opacity)<0.01)continue;
  const er=t.getBoundingClientRect();
  if(er.width<=0||er.height<=0||er.bottom<=0||er.top>=window.innerHeight||er.right<=0||er.left>=window.innerWidth)continue;
  let clipped=false,p=t.parentElement;
  while(p&&p!==document.body){
    const pcs=getComputedStyle(p);
    if(pcs.overflow==='hidden'||pcs.overflowY==='hidden'||pcs.overflowX==='hidden'||pcs.overflow==='clip'){
      const pr=p.getBoundingClientRect();
      if(pr.height<=1||pr.width<=1||er.bottom<=pr.top+1||er.top>=pr.bottom-1||er.right<=pr.left+1||er.left>=pr.right-1){clipped=true;break}
    }
    p=p.parentElement;
  }
  if(clipped)continue;
  for(const vf of visFabs){
    const ox=Math.min(vf.r.right,er.right)-Math.max(vf.r.left,er.left);
    const oy=Math.min(vf.r.bottom,er.bottom)-Math.max(vf.r.top,er.top);
    if(ox>1&&oy>1){
      hits.push({
        fab:vf.name,
        target:(t.tagName+(t.className?'.'+[...t.classList].join('.'):'')+(t.dataset.act?'['+t.dataset.act+']':'')).slice(0,60),
        text:(t.innerText||'').trim().slice(0,30),
        scrollY:Math.round(window.scrollY)
      });
    }
  }
}
return hits;
}"""

TOUR = r"""()=>{const c=document.querySelector('#tourOv.on .tour-card');if(!c)return null;const r=c.getBoundingClientRect();
return {t:(c.querySelector('h3')||{}).innerText,ok:r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight}}"""

SETUP_SEL = '#setup,.setup,#cover,.cover,.v-cover,.v-setup'


async def _reach_home(pg):
    """Dismiss a full-screen cover/setup flow if present, then go Home."""
    for _ in range(10):
        visible = await pg.evaluate("""(sel)=>{
            return [...document.querySelectorAll(sel)].some(e=>{
                const r=e.getBoundingClientRect();
                return r.width>0&&r.height>0&&getComputedStyle(e).display!=='none'&&!e.inert;
            });
        }""", SETUP_SEL)
        if not visible:
            break
        clicked = await pg.evaluate("""()=>{
            for (const sel of ['[data-act="next"]','[data-act="cta"]','[data-act="skip"]']) {
                const b=[...document.querySelectorAll(sel)].find(x=>x.offsetParent&&!x.disabled);
                if(b){b.click();return true;}
            }
            return false;
        }""")
        if not clicked:
            break
        await pg.wait_for_timeout(180)
    await pg.evaluate("()=>{ try{location.hash='#home';}catch(e){} window.scrollTo(0,0); }")
    await pg.wait_for_timeout(300)


def _course_id(app):
    cj = Path(app).resolve() / 'course' / 'course.js'
    if cj.is_file():
        m = re.search(r'\bid\s*:\s*["\']([^"\']+)["\']', cj.read_text(encoding='utf-8'))
        if m:
            return m.group(1)
    return ''


def _home_init_script(app, scale):
    cid = _course_id(app)
    js = ("try{localStorage.setItem('rev-tour-v1','done');"
          f"localStorage.setItem('rev-fs',{json.dumps(str(scale))});")
    if cid:
        key = json.dumps(f'rev:{cid}:ui')
        js += (f"var _k={key};var _u={{}};try{{_u=JSON.parse(localStorage.getItem(_k)||'{{}}')||{{}};}}catch(e){{}}"
               "_u.setup=Object.assign({v:1,step:0},_u.setup,{done:true});localStorage.setItem(_k,JSON.stringify(_u));")
    return js + '}catch(e){}'


async def run_home_scales(app, W, shots, scales=(100, 150)):
    """Check Home horizontal overflow at 100% and 150% text scale."""
    url = Path(app).resolve().joinpath('index.html').as_uri()
    bad, errs, n = [], [], 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for scale in scales:
            ctx = await b.new_context(viewport={'width': W, 'height': 760})
            await ctx.add_init_script(_home_init_script(app, scale))
            pg = await ctx.new_page()
            await route_fonts(pg)
            pg.on('pageerror', lambda e, s=scale: errs.append(f'home scale {s}%: {e}'))
            await pg.goto(url)
            await pg.evaluate("() => document.fonts.ready")
            await pg.wait_for_timeout(500)
            await _reach_home(pg)
            r = await pg.evaluate(PROBE)
            n += 1
            if r['sw'] > r['W'] or r['over']:
                bad.append((f'home @{W}px @{scale}% text', r))
                if shots:
                    await pg.screenshot(path=os.path.join(shots, f'phone_{W}_{scale}_home.png'))
            await ctx.close()
        await b.close()
    return n, bad, errs


async def run(app, W, shots, scale=None, classic=False, setup=False):
    url = Path(app).resolve().joinpath('index.html').as_uri() + ('?classic=1' if classic else '')
    bad, errs, n = [], [], 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        if classic:
            # 1. tour, with real phone emulation (Classic only)
            ctx = await b.new_context(viewport={'width': W, 'height': 760}, is_mobile=True, has_touch=True)
            if scale:
                await ctx.add_init_script(f"try{{localStorage.setItem('rev-fs',{json.dumps(str(scale))})}}catch(e){{}}")
            pg = await ctx.new_page()
            await route_fonts(pg)
            await pg.goto(url)
            await pg.evaluate("() => document.fonts.ready")
            await pg.wait_for_timeout(800)
            if not await pg.evaluate("!!document.querySelector('#tourOv.on')"):
                await pg.evaluate("window.REVISION&&REVISION.tour&&REVISION.tour.start()")
                await pg.wait_for_timeout(400)
            for k in range(20):
                t = await pg.evaluate(TOUR)
                if not t:
                    break
                if not t['ok']:
                    bad.append(('tour step %d "%s"' % (k + 1, t['t']), {'sw': 0, 'W': W, 'over': [['tour card off screen', 0]]}))
                await pg.evaluate("document.querySelector('[data-act=tour-next]').click()")
                await pg.wait_for_timeout(350)
            await ctx.close()

        # 2. every screen and its modes
        ctx = await b.new_context(viewport={'width': W, 'height': 760})
        init_js = "try{localStorage.setItem('rev-tour-v1','1');"
        if scale:
            init_js += f"localStorage.setItem('rev-fs',{json.dumps(str(scale))});"
        init_js += "}catch(e){}"
        await ctx.add_init_script(init_js)
        pg = await ctx.new_page()
        await route_fonts(pg)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(url)
        await pg.evaluate("() => document.fonts.ready")
        await pg.wait_for_timeout(600)

        async def check_fab_overlaps(label):
            is_ov = await pg.evaluate("!!document.querySelector('.ov.on, #tourOv.on')")
            if is_ov:
                return
            has_fabs = await pg.evaluate("!!document.querySelector('.fabs .fab')")
            if not has_fabs:
                return
            max_y = await pg.evaluate("Math.max(0, Math.round(document.scrollingElement.scrollHeight - window.innerHeight))")
            if max_y <= 2:
                hits = await pg.evaluate(FAB_PROBE)
                if hits:
                    bad.append((f"{label} [fab @y=0]", {'sw': W, 'W': W, 'over': [], 'fab': hits[:5]}))
                    if shots:
                        await pg.screenshot(path=os.path.join(shots, 'phone_%d_%d.png' % (W, len(bad))))
                return
            raw = [0, round(max_y * 0.5), round(max_y * 0.25), max_y, round(max_y * 0.75)]
            positions = []
            for y in raw:
                if not positions or y != positions[-1]:
                    positions.append(y)
            await pg.evaluate("""()=>{
                if(!document.getElementById('_pc_notrans')){
                    const s=document.createElement('style');
                    s.id='_pc_notrans';
                    s.textContent='.fabs,.fabs *{transition:none!important}';
                    document.head.appendChild(s);
                }
            }""")
            try:
                for y in positions:
                    await pg.evaluate("y => new Promise(r => { window.scrollTo(0, y); requestAnimationFrame(() => requestAnimationFrame(r)); })", y)
                    hits = await pg.evaluate(FAB_PROBE)
                    if hits:
                        bad.append((f"{label} [fab @y={y}]", {'sw': W, 'W': W, 'over': [], 'fab': hits[:5]}))
                        if shots:
                            await pg.screenshot(path=os.path.join(shots, 'phone_%d_%d.png' % (W, len(bad))))
                        break
            finally:
                await pg.evaluate("""()=>{const s=document.getElementById('_pc_notrans');if(s)s.remove();window.scrollTo(0,0);}""")

        async def probe(label):
            nonlocal n
            r = await pg.evaluate(PROBE)
            n += 1
            if r['sw'] > r['W'] or r['over']:
                bad.append((label, r))
                if shots:
                    await pg.screenshot(path=os.path.join(shots, 'phone_%d_%d.png' % (W, len(bad))))
            await check_fab_overlaps(label)

        is_new_layout = not classic and await pg.evaluate("document.body.classList.contains('labs-on')")

        if not is_new_layout:
            async def tab(t):
                await pg.evaluate("t=>document.querySelector('.rail [data-tab=\"'+t+'\"]').click()", t)
                await pg.wait_for_timeout(200)
                await pg.evaluate("scrollTo(0,0)")

            tabs = await pg.evaluate("[...new Set([...document.querySelectorAll('.rail [data-tab]')].map(b=>b.dataset.tab))]")
            keyjs = "b=>b.dataset.act+'|'+(b.dataset.v||b.dataset.id||b.dataset.ch||'')"
            for t in tabs:
                await tab(t)
                await probe(t)
                btns = await pg.evaluate("()=>{const k=" + keyjs + ",s=new Set(),o=[];document.querySelectorAll('main [data-act]').forEach((b,i)=>{const x=k(b);if(!s.has(x)){s.add(x);o.push([x,i])}});return o.slice(0,45)}")
                for key, i in btns:
                    if SKIP.search(key.split('|')[0]):
                        continue
                    ok = await pg.evaluate("([i,key])=>{const k=" + keyjs + ";const b=document.querySelectorAll('main [data-act]')[i];if(!b||k(b)!==key)return 0;b.click();return 1}", [i, key])
                    if not ok:
                        await tab(t)
                        continue
                    await pg.wait_for_timeout(160)
                    await probe(t + ' > ' + key)
                    for a in ['check', 'solution', 'check-all', 'next']:
                        if await pg.evaluate("a=>{const b=document.querySelector('main [data-act=\"'+a+'\"]');if(b){b.click();return 1}return 0}", a):
                            await pg.wait_for_timeout(120)
                            await probe(t + ' > ' + key + ' > ' + a)
                    if await pg.evaluate("!!document.querySelector('.ov.on')"):
                        await probe(t + ' > ' + key + ' (overlay)')
                        await pg.keyboard.press('Escape')
                    await tab(t)
            for a in ['search', 'settings', 'more']:
                if await pg.evaluate("a=>{const b=[...document.querySelectorAll('[data-act=\"'+a+'\"]')].find(x=>x.offsetParent);if(b){b.click();return 1}return 0}", a):
                    await pg.wait_for_timeout(280)
                    if a == 'search':
                        await pg.keyboard.type('the')
                        await pg.wait_for_timeout(280)
                    await probe('overlay ' + a)
                    await pg.keyboard.press('Escape')
                    await pg.wait_for_timeout(150)
        else:
            # Engine 5 layout: every page, every section and method, the longest question of each type, search and Settings
            async def go_hash(h, label):
                await pg.evaluate("(h)=>{ location.hash = h; scrollTo(0,0); }", h)
                await pg.wait_for_timeout(90)
                await probe(label)

            info = await pg.evaluate("""()=>{const K=REVISION_LABS._k,C=REVISION._core.C,t={};K.QS.forEach(q=>{const n=JSON.stringify([q.stem,q.o,q.parts,q.pairs,q.items]).length;if(!t[q.type]||n>t[q.type][1])t[q.type]=[q.id,n]});
                const img=K.QS.find(q=>q.ex&&C.exhibits&&C.exhibits[[].concat(q.ex)[0]]);return{rail:[...document.querySelectorAll('#rail nav button')].map(b=>b.dataset.v),secs:K.SECS.map(s=>s.id),qs:Object.values(t).map(x=>x[0]).concat(img?[img.id]:[]),methods:((C.frameworks||{}).items||[]).map(m=>m.id)}}""")
            for v in info['rail']:
                await go_hash('#/' + v, v)
            for t in ('symbols', 'ideas', 'traps'):
                await go_hash('#/formulas/' + t, 'reference > ' + t)
            for s in info['secs']:
                await go_hash('#/read/' + s, 'section ' + s)
            for m in info['methods']:
                await go_hash('#/methods/' + m, 'method ' + m)
            for q in info['qs']:
                await go_hash('#/one/' + q, 'question ' + q)
                await pg.evaluate("""()=>{const o=document.querySelector('[data-ctx=run] .opt');if(o)o.click();const i=document.querySelector('[data-ctx=run] input,[data-ctx=run] textarea');if(i){i.value='1';i.dispatchEvent(new Event('input',{bubbles:true}))}const s=document.querySelector('[data-ctx=run] select');if(s){s.selectedIndex=1;s.dispatchEvent(new Event('input',{bubbles:true}))}const c=document.querySelector('[data-a=check]');if(c)c.click()}""")
                await pg.wait_for_timeout(60)
                await probe('question ' + q + ' > checked')
            if 'practise' in info['rail']:
                await go_hash('#/practise', 'practise')
                for a in ('build', 'mock'):
                    await pg.evaluate("a=>{const b=document.querySelector('[data-a='+a+']');if(b&&!b.disabled)b.click()}", a)
                    await pg.wait_for_timeout(120)
                    await probe('practise > ' + a)
                    if a == 'build':
                        await pg.keyboard.press('Escape')
                await go_hash('#/home', 'home > open mock')
            for a in ('search', 'settings'):
                await pg.evaluate("a=>[...document.querySelectorAll('[data-a='+a+']')].find(b=>b.offsetParent).click()", a)
                await pg.wait_for_timeout(120)
                if a == 'search':
                    await pg.keyboard.type('the')
                    await pg.wait_for_timeout(120)
                await probe('overlay ' + a)
                if a == 'settings':
                    for g in await pg.evaluate("()=>[...document.querySelectorAll('#set [data-a=setgo]')].map(b=>b.dataset.v)"):
                        await pg.evaluate("g=>{const x=document.querySelector('#set [data-a=setback]');if(x)x.click();document.querySelector('#set [data-a=setgo][data-v='+g+']').click()}", g)
                        await pg.wait_for_timeout(60)
                        await probe('settings > ' + g)
                await pg.keyboard.press('Escape')
                await pg.wait_for_timeout(230)

        if setup:
            # Full-screen Fusion/setup flow pass: fresh state, walk every cover/setup step.
            sctx = await b.new_context(viewport={'width': W, 'height': 760})
            spg = await sctx.new_page()
            await route_fonts(spg)
            spg.on('pageerror', lambda e: errs.append('setup: ' + str(e)))
            await spg.goto(url)
            await spg.evaluate("() => document.fonts.ready")
            await spg.wait_for_timeout(500)
            for step in range(12):
                r = await spg.evaluate(PROBE)
                n += 1
                if r['sw'] > r['W'] or r['over']:
                    bad.append((f'setup step {step + 1}', r))
                    if shots:
                        await spg.screenshot(path=os.path.join(shots, f'phone_{W}_setup_{step + 1}.png'))
                clicked = await spg.evaluate("""()=>{
                    for (const sel of ['#cover [data-act="next"]','#cover [data-act="cta"]','#setup [data-act="next"]',
                                       '.setup [data-act="next"]','[data-act="next"]','[data-act="cta"]','[data-act="skip"]']) {
                        const b=[...document.querySelectorAll(sel)].find(x=>x.offsetParent&&!x.disabled);
                        if(b){b.click();return true;}
                    }
                    return false;
                }""")
                if not clicked:
                    break
                await spg.wait_for_timeout(220)
            await sctx.close()
        await b.close()
    return n, bad, errs


def main():
    ap = argparse.ArgumentParser(description='Phone-width layout and FAB overlap check.')
    ap.add_argument('app', help='Built revision app folder')
    ap.add_argument('--widths', default='320,375', help='Comma-separated widths (default: 320,375)')
    ap.add_argument('--shots', help='Directory to save failure screenshots')
    ap.add_argument('--scale', help='Optional text scale (e.g. 90, 100, 115, 130, 150)')
    ap.add_argument('--classic', action='store_true', help='Force Classic layout (?classic=1) instead of Engine 4.0 new layout')
    ap.add_argument('--setup', action='store_true', help='Also walk the full-screen cover/setup flow on fresh state')
    args = ap.parse_args()

    widths = [int(x) for x in args.widths.split(',') if x.strip()]
    if args.shots:
        os.makedirs(args.shots, exist_ok=True)
    total = 0
    for W in widths:
        n, bad, errs = asyncio.run(run(args.app, W, args.shots, args.scale, args.classic, args.setup))
        seen = set()
        print('%d px: %d states checked, %d with problems' % (W, n, len(bad)), flush=True)
        for label, r in bad:
            if r.get('fab'):
                key = 'fab|' + json.dumps([[h['fab'], h['target']] for h in r['fab'][:2]])
                if key in seen:
                    continue
                seen.add(key)
                desc = '; '.join('%s overlaps %s (%r) @y=%d' % (h['fab'], h['target'], h['text'], h['scrollY']) for h in r['fab'][:3])
                print('  - %s: FAB overlap; %s' % (label, desc), flush=True)
                continue
            key = json.dumps(r['over'][:2])
            if key in seen:
                continue
            seen.add(key)
            print('  - %s: page %dpx wide; %s' % (label, r['sw'], '; '.join('%s (right edge %d)' % (k, v) for k, v in r['over'][:3])), flush=True)
        for e in errs[:5]:
            print('  ! script error:', e)
        total += len(bad) + len(errs)

        hn, hbad, herrs = asyncio.run(run_home_scales(args.app, W, args.shots))
        print('%d px: %d home-scale states checked (100%%, 150%%), %d with problems' % (W, hn, len(hbad)), flush=True)
        for label, r in hbad:
            print('  - %s: page %dpx wide; %s' % (label, r['sw'], '; '.join('%s (right edge %d)' % (k, v) for k, v in r['over'][:3])), flush=True)
        for e in herrs[:5]:
            print('  ! script error:', e)
        total += len(hbad) + len(herrs)
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
