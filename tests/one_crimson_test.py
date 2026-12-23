"""Only one button is crimson at a time, on every screen and at every Auto step. Made-up data only."""
import asyncio, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = 0
def check(name, ok, info=''):
    global bad
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  {info}')); bad += not ok
RED = """async sel => { await new Promise(r => setTimeout(r, 260)); const P = document.createElement('i'); document.body.append(P); const c = v => (P.style.background = v, getComputedStyle(P).backgroundColor), A = c('var(--acc-fill)'), H = c('var(--acc-hover)'); P.remove();
  const o = []; document.querySelectorAll(sel + ' button, ' + sel + ' .sg, ' + sel + ' .sgf, ' + sel + ' .tabpill').forEach(e => { const r = e.getBoundingClientRect(); if (r.width < 2) return;
    for (const ps of [null, '::before']) { const s = getComputedStyle(e, ps); if (ps && s.content === 'none') continue; if (s.backgroundColor === A || s.backgroundColor === H) o.push(e.id || e.textContent.trim().slice(0, 40)); } }); return o; }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ('index.html', 'ITC_Desk_office.html'):
            for dark in (False, True):
                t = f[:6] + (' dark' if dark else ''); pg = await b.new_page(viewport={'width': 1366, 'height': 900}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto('file://' + os.path.join(HERE, f)); await pg.wait_for_timeout(700)
                if dark: await pg.evaluate("toggleTheme('dark')")
                red = lambda sel='body': pg.evaluate(RED, sel)
                r = await red(); check(f'{t}: Auto step 1', r == ['auto_per_ok'], r)
                await pg.evaluate("$('auto_per_ok').click()"); r = await red(); check(f'{t}: Auto step 2', r == ['auto_find'], r)
                await pg.evaluate("AUTO.companies=[{name:'Example Traders',sel:false}];autoStepsRender()"); r = await red(); check(f'{t}: Auto step 3 is a tick, no button', r == [], r)
                await pg.evaluate("AUTO.companies[0].sel=true;$('auto_go').disabled=false;autoStepsRender()"); r = await red(); check(f'{t}: Auto step 4', r == ['auto_go'], r)
                await pg.evaluate("AUTO.results=[{name:'A',state:{},T:1,rev:1},{name:'B',state:{},T:1,rev:1}];autoRenderResults()"); r = await red(); check(f'{t}: Auto step 5, the first Open only', r == ['Open'], r)
                await pg.evaluate("AUTO.results=[];autoRenderResults();loadSep2026TallyDemo();calcAll();renderImporterTable()")
                for k in (0, 1, 2, 4, 5, 6, 7):
                    await pg.evaluate("k => { showTab(k); document.querySelectorAll('[role=tabpanel]:not(.hide) details').forEach(d => d.open = true); }", k); r = await red(); check(f'{t}: tab {k}', r == ['fnext_btn'], r)
                await pg.evaluate("showTab(3)"); r = await red(); check(f'{t}: Full year', r == ['yr_go'], r)
                await pg.evaluate("showTab(0)"); w = await pg.evaluate("""() => { const L = c => { const v = c.match(/[\\d.]+/g).slice(0, 3).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
                  const card = L(getComputedStyle(document.querySelector('.tabpill')).backgroundColor); return [...document.querySelectorAll('.tab.on, .sg button.on')].filter(e => e.offsetParent).map(e => { const a = L(getComputedStyle(e).color); return (Math.max(a, card) + .05) / (Math.min(a, card) + .05); }); }""")
                check(f'{t}: chosen words are easy to read', w and min(w) >= 4.5, w)
                check(f'{t}: no page errors', not errs, errs); await pg.close()
        await b.close()
    raise SystemExit(1 if bad else 0)
asyncio.run(main())
