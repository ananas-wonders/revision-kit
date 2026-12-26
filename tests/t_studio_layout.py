"""Studio layout (engine 5): nothing sticks out, nothing is unreadable. Every kind of page at five sizes, both themes, 100 to 150% text.
Checks page overflow, elements past the edge, clipped labels, tap targets, and text contrast (WCAG AA)."""
import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontroute import route_fonts
from testutil import copy_app, http_server, resolve_app

SIZES = [(1440, 900, "light", 100), (1100, 720, "dark", 130), (768, 1024, "light", 115), (390, 844, "dark", 100), (320, 640, "light", 150)]

PROBE = r"""()=>{const o=[],W=document.documentElement.clientWidth;
const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!='hidden'&&s.opacity!='0'&&!e.closest('[inert],.sr,[aria-hidden=true],[hidden]')};
if(document.documentElement.scrollWidth>W+1)o.push('page is '+(document.documentElement.scrollWidth-W)+'px too wide');
document.querySelectorAll('#app *').forEach(e=>{if(!vis(e)||e.closest('svg'))return;const r=e.getBoundingClientRect(),c=getComputedStyle(e),n=e.tagName.toLowerCase()+'.'+String(e.className).slice(0,28);
 if(r.right>W+2&&!e.closest('.tw,.fig-scroll,.scr,.toc,.formula,.exh')&&c.position!='fixed')o.push('past the edge: '+n+' '+Math.round(r.right-W));
 if(e.matches('button,a.btn,a.cell,a.srow,select,input:not([type=checkbox]):not([type=file])')&&(r.height<24||r.width<22)&&!e.closest('.track'))o.push('small target: '+n+' '+Math.round(r.width)+'x'+Math.round(r.height));
 if(e.matches('button,.btn,h1,h2,h3,.nm,.a')&&!e.matches('.rb,.dt,.hit *,.rtop *,.runh *,.flip,.swt')&&e.scrollWidth>e.clientWidth+2&&e.clientWidth&&c.display!='inline'&&c.overflow!='hidden')o.push('clipped: '+n+' "'+e.textContent.slice(0,24)+'"')});
const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),px=c=>{cv.clearRect(0,0,1,1);cv.fillStyle=c;cv.fillRect(0,0,1,1);return[...cv.getImageData(0,0,1,1).data]},L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return.2126*f[0]+.7152*f[1]+.0722*f[2]},
bg=e=>{for(;e;e=e.parentElement){const b=px(getComputedStyle(e).backgroundColor);if(b[3]>250)return b;if(b[3]>8)return null}return[255,255,255]},seen=new Set(),w=document.createTreeWalker(document.querySelector('#app'),4);let n;
while(n=w.nextNode()){const e=n.parentElement;if(!n.data.trim()||!vis(e)||e.closest('svg,option,.seg,#rail nav,:disabled,[aria-disabled=true],.fi'))continue;const s=getComputedStyle(e),b=bg(e);if(!b)continue;const x=L(px(s.color)),y=L(b),c=(Math.max(x,y)+.05)/(Math.min(x,y)+.05),k=e.className+s.color;if(c<(parseFloat(s.fontSize)>=24?3:4.5)&&!seen.has(k)){seen.add(k);o.push('contrast '+c.toFixed(2)+': .'+String(e.className).slice(0,24)+' "'+n.data.trim().slice(0,24)+'"')}}
return[...new Set(o)].slice(0,6)}"""

ROUTES = """()=>{const K=REVISION_LABS._k,C=REVISION._core.C,t={};K.QS.forEach(q=>{const n=JSON.stringify([q.stem,q.o,q.parts,q.pairs,q.items]).length;if(!t[q.type]||n>t[q.type][1])t[q.type]=[q.id,n]});
const every=(l,n)=>l.filter((_,i)=>i%Math.max(1,Math.ceil(l.length/n))===0);
return [...document.querySelectorAll('#rail nav button')].map(b=>'#/'+b.dataset.v).concat(['symbols','ideas','traps'].map(x=>'#/formulas/'+x),['#/run/smart/20','#/run/due/20','#/read/none','#/written/guide'],every(K.SECS,5).map(s=>'#/read/'+s.id),every(((C.frameworks||{}).items||[]),3).map(m=>'#/methods/'+m.id),Object.values(t).map(x=>'#/one/'+x[0]))}"""


async def size(browser, base, W, H, theme, scale):
    bad, n = [], 0
    cx = await browser.new_context(viewport={"width": W, "height": H}, color_scheme=theme, reduced_motion="reduce", service_workers="block")
    await cx.add_init_script(f"try{{localStorage['rev-tour-v1']='done';localStorage['rev-fs']='{scale}'}}catch(e){{}}")
    pg = await cx.new_page()
    await route_fonts(pg)
    errs = []
    pg.on("pageerror", lambda e: errs.append("script error: " + str(e)[:200]))
    await pg.goto(base + "/index.html")
    await pg.wait_for_function("window.REVISION_LABS&&document.querySelector('#main h1')")
    # half-way through the course, so every state is on screen
    await pg.evaluate("()=>{const K=REVISION_LABS._k;K.QS.slice(0,Math.ceil(K.QS.length*.4)).forEach((q,i)=>{if(!K.written(q)&&q.type==='mcq')K.record(q,i%4?q.a:(q.a+1)%q.o.length,i%4?1:0,i%9===0)});REVISION._core.Events.add({kind:'final',date:new Date(Date.now()+12*864e5).toISOString().slice(0,10)})}")

    async def look(label):
        nonlocal n
        n += 1
        await pg.wait_for_timeout(35)
        found = await pg.evaluate(PROBE) + errs
        errs.clear()
        if found:
            bad.append(f"{W}px {theme} {scale}% {label}: {'; '.join(found)}")

    for r in await pg.evaluate(ROUTES):
        await pg.evaluate("h=>{location.hash=h}", r)
        await look(r)
        if r.startswith("#/one/"):
            await pg.evaluate("()=>{const o=document.querySelector('[data-ctx=run] .opt');if(o)o.click();const i=document.querySelector('[data-ctx=run] input,[data-ctx=run] textarea');if(i){i.value='1';i.dispatchEvent(new Event('input',{bubbles:true}))}const s=document.querySelector('[data-ctx=run] select');if(s){s.selectedIndex=1;s.dispatchEvent(new Event('input',{bubbles:true}))}const c=document.querySelector('[data-a=check]');if(c)c.click()}")
            await look(r + " checked")
    await pg.evaluate("()=>{location.hash='#/practise'}")
    await pg.wait_for_timeout(50)
    for a in ("build", "search", "settings"):
        await pg.evaluate("a=>{const b=[...document.querySelectorAll('[data-a='+a+']')].find(x=>x.offsetParent);if(b)b.click()}", a)
        await look(a)
        if a == "settings":
            for g in ("exam", "scope", "look", "study", "data", "about"):
                await pg.evaluate("g=>{const x=document.querySelector('#set [data-a=setback]');if(x)x.click();document.querySelector('#set [data-a=setgo][data-v='+g+']').click()}", g)
                await look("settings " + g)
                if g == "exam":
                    await pg.evaluate("()=>document.querySelector('[data-a=evadd]').click()")
                    await look("settings add a date")
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(30)
    await cx.close()
    return n, bad


async def run(app):
    with copy_app(app) as root, http_server(root) as (_, base):
        async with async_playwright() as p:
            b = await p.chromium.launch()
            res = await asyncio.gather(*(size(b, base, *s) for s in SIZES))
            await b.close()
    bad = [x for _, l in res for x in l]
    for x in bad[:25]:
        print("FAIL", x)
    n = sum(k for k, _ in res)
    print(f"{len(bad)} of {n} screens have problems" if bad else f"PASS t_studio_layout ({app.name}: {n} screens)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(run(resolve_app(sys.argv))))
