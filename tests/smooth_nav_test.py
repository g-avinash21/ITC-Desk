"""Screen changes in one step, the gliding highlight and the sliding controls. Made-up data only."""
import asyncio, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = 0
def check(name, ok, info=''):
    global bad
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  {info}')); bad += not ok
FRAMES = """async k => { // how many frames after the press still change the page's own content
  const n = [], late = []; let f = 0; const mo = new MutationObserver(m => { if (m.some(x => !(x.target.closest && x.target.closest('.tabpill, #toastBox')))) n.push(f); if (f) m.forEach(x => late.push((x.target.id || x.target.className || x.target.nodeName) + ' ' + (x.attributeName || x.type))); });
  mo.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true });
  const bars = () => JSON.stringify([...document.querySelectorAll('.brand-mark,.tabs > .tab,#tmore,#fsteps li,#fnext_btn')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return [e.id, Math.round(r.x), Math.round(r.width)]; }));
  const b0 = bars(); $('t' + k).click();
  for (; f < 40; f++) await new Promise(r => requestAnimationFrame(r));
  mo.disconnect(); return { frames: [...new Set(n)], late, still: b0 === bars(), shown: !$('p' + k).classList.contains('hide') }; }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ('index.html', 'ITC_Desk_office.html'):
            for calm in (False, True):
                tag = f[:6] + (' calm' if calm else '')
                c = await b.new_context(viewport={'width': 1366, 'height': 768}, reduced_motion='reduce' if calm else 'no-preference')
                pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto('file://' + os.path.join(HERE, f)); await pg.wait_for_timeout(9500)
                await pg.evaluate("loadSep2026TallyDemo();calcAll()"); await pg.wait_for_timeout(500)
                for k in (0, 1, 2, 5, 7, 6):
                    r = await pg.evaluate(FRAMES, k)
                    check(f'{tag}: tab {k} changes in one step', r['shown'] and set(r['frames']) <= {0}, r)
                    check(f'{tag}: tab {k} leaves the bars still', r['still'], r)
                r = await pg.evaluate("""async () => { showTab(1); const p = $('p1').getAnimations().map(a => a.effect.getTiming().duration), t = document.querySelector('.tabpill').getAnimations().map(a => a.effect.getTiming().duration);
                  await new Promise(r => setTimeout(r, 350)); const a = document.querySelector('.tabpill').getBoundingClientRect(), o = $('t1').getBoundingClientRect(); return { p, t, at: Math.abs(a.x - o.x) < 1.5 && Math.abs(a.width - o.width) < 1.5 }; }""")
                check(f'{tag}: fade and glide {"are off" if calm else "run"}', (r['p'], r['t']) == ([], []) if calm else r['p'] == [130] and r['t'] and set(r['t']) == {200}, r)
                check(f'{tag}: highlight sits on the pressed tab', r['at'], r)
                # keyboard on a real switch: Space, arrows, Enter
                await pg.focus('#D2on'); seq = []
                for key in ('Space', 'ArrowLeft', 'ArrowRight', 'ArrowRight', 'Enter'):
                    await pg.keyboard.press(key); seq.append(await pg.evaluate("$('D2on').checked + '/' + collectState().D2on + '/' + getComputedStyle($('D2on').nextElementSibling).getPropertyValue('--i').trim()"))
                check(f'{tag}: D2 switch by keyboard, saved each time', seq == ['true/true/1', 'false/false/0', 'true/true/1', 'true/true/1', 'false/false/0'], seq)
                rev = "(window._calc1||{}).rev4B1"
                v0 = await pg.evaluate(rev); await pg.click('.sgw:has(#D2on) .sgf > span:last-child'); v1 = await pg.evaluate(rev)
                await pg.click('.sgw:has(#D2on) .sgf > span:last-child'); on = await pg.evaluate("$('D2on').checked"); await pg.click('.sgw:has(#D2on) .sgf > span:first-child'); v2 = await pg.evaluate(rev)
                check(f'{tag}: pressing On twice stays on; Off gives the first figure back', on and v1 > v0 and v0 == v2, [v0, v1, v2, on])
                # drop-down underneath: press, keyboard, and a value set by the tool itself
                await pg.click('.sgw:has(#meta_cat) .sgf > span:last-child'); s = [await pg.evaluate("$('meta_cat').value + '/' + collectState().meta_cat")]
                await pg.keyboard.press('ArrowLeft'); s.append(await pg.evaluate("$('meta_cat').value"))
                s.append(await pg.evaluate("($('meta_cat').value = 'bank', getComputedStyle($('meta_cat').nextElementSibling).getPropertyValue('--i').trim())")); await pg.evaluate("$('meta_cat').value='regular'")
                check(f'{tag}: taxpayer type', s == ['bank/bank', 'regular', '1'], s)
                # questions drawn again after each answer keep the keyboard
                await pg.evaluate("showTab(7); rcmPick('gta')"); await pg.focus('#rcm_qs button'); await pg.keyboard.press('Enter'); await pg.keyboard.press('ArrowRight')
                r = await pg.evaluate("({ app: RCM_ANS.app, f: document.activeElement.textContent, inq: !!document.activeElement.closest('#rcm_qs') })")
                check(f'{tag}: RCM guide answers by keyboard', r == {'app': 'n', 'f': 'No', 'inq': True}, r)
                await pg.focus('#fsteps li:nth-child(3)'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(60)
                check(f'{tag}: a step keeps the keyboard', await pg.evaluate("document.activeElement === $('fsteps').children[2] && document.body.dataset.tab === '1'"))
                await pg.evaluate("toggleTheme('dark')"); check(f'{tag}: theme words', await pg.evaluate("document.documentElement.dataset.theme === 'dark' && $('themeBtn').children[1].classList.contains('on') && localStorage.getItem('r42_master_theme') === 'dark'"))
                names = await pg.evaluate("[...document.querySelectorAll('.sgi')].filter(e => !(e.labels && e.labels.length) && !e.getAttribute('aria-label')).length")
                check(f'{tag}: every switch has a name', names == 0, names)
                r = await pg.evaluate("(() => { flowRender(); const L = [...$('fsteps').children]; return { rows: new Set(L.map(e => Math.round(e.getBoundingClientRect().y))).size, fig: L[2].textContent, seen: L.every(e => e.querySelector('small').offsetHeight > 0) }; })()")
                check(f'{tag}: steps on one row, each with its line, reversal in rupees', r['rows'] == 1 and r['seen'] and 'reversal ₹' in r['fig'], r)
                check(f'{tag}: no page errors', not errs, errs); await c.close()
        await b.close()
    raise SystemExit(1 if bad else 0)
asyncio.run(main())
