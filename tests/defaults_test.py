# v1.0.24: Ask Guru removed (no dock, no menu entry, Alt+G does nothing); the RCM guide still answers;
# Rule 37 interest is worked out from the date the credit was taken unless the user picks day 181, also after Clear all.
import asyncio, os, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); res = {}
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(700)
            await pg.keyboard.press('Alt+g'); await pg.wait_for_timeout(200)
            r = await pg.evaluate("""() => ({
              dock: !!document.getElementById('guru') || !!document.querySelector('.guru-pane'),
              menu: /ask guru/i.test(document.getElementById('tabMorePop').innerText + document.getElementById('tmore').innerText),
              fns: ['guruOpen', 'guruAsk', 'guruPush'].filter(n => typeof window[n] === 'function'),
              visibleGuru: /guru/i.test(document.body.innerText),
              def: $('r37_util').value })""")
            # the RCM guide still answers, now in its own name
            await pg.evaluate("showTab(7)"); await pg.wait_for_timeout(200)
            rcm = await pg.evaluate("(document.getElementById('p7') ? 'panel ' : '') + (typeof rcmChat === 'function' && /RCM guide/.test(rcmChat.toString()) && !/Guru/.test(rcmChat.toString()) ? 'RCM guide' : '')")
            # Clear all brings back the cautious default
            await pg.evaluate("$('r37_util').value = 'from181'; clearAllSheets();"); await pg.wait_for_timeout(200)
            after = await pg.evaluate("$('r37_util').value")
            ok = (not r['dock'] and not r['menu'] and not r['fns'] and not r['visibleGuru'] and r['def'] == 'fromAvail' and after == 'fromAvail' and 'RCM guide' in rcm and not errs)
            print(f, r, 'after Clear all:', after, '| errors', errs[:2]); res[f] = ok; await pg.close()
        print('PASS' if all(res.values()) else 'FAIL'); await b.close()
asyncio.run(main())
