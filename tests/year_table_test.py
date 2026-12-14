# Full year table: banded group headings over the columns (Turnover, Credit by bucket, Filed, Working, Shortfall and
# interest), heading rows that stay in view while the table scrolls down, a Month column that stays while it scrolls
# sideways, the Full year totals row that stays at the bottom, and input boxes wide enough for a 10-digit figure such as 4200000.00 at 1366 and 1920 wide screens.
# Saves screenshots when a folder is given: python3 tests/year_table_test.py /path/to/folder
import asyncio, os, sys
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else None
async def check(p, w, h):
    b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': w, 'height': h}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
    r = await pg.evaluate("""async () => {
      ex2(); ['a', 'c', 'T', 'T4', 'Tc', 'fl'].forEach(k => { $('m0_' + k).value = '4200000.00'; }); $('m1_a').value = '99999999.99'; calc2(); showTab(3);
      await new Promise(r => setTimeout(r, 200));
      const grp = [...document.querySelectorAll('#mt thead tr.mgrp th')].map(th => [th.textContent.trim(), th.colSpan]);
      const nHead = document.querySelectorAll('#mt thead tr.mhead th').length + 1, nBody = document.querySelectorAll('#mt tbody tr')[0].children.length;
      // every box shows a 10-digit figure in full: text width fits the box less padding and the number spinner
      const cv = document.createElement('canvas').getContext('2d');
      const cut = [...document.querySelectorAll('#mt input')].filter(i => i.value).filter(i => { const cs = getComputedStyle(i); cv.font = cs.font;
        const room = i.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 16; return cv.measureText(i.value).width > room; }).map(i => i.id + '=' + i.value);
      const box = document.querySelector('.scroll.mt'), cs = getComputedStyle(box);
      box.scrollIntoView({ block: 'start' }); await new Promise(r => setTimeout(r, 100));
      const thTop0 = document.querySelector('#mt thead tr.mhead th').getBoundingClientRect().top - box.getBoundingClientRect().top;
      box.scrollTop = 200; box.scrollLeft = 600; await new Promise(r => setTimeout(r, 100));
      const top1 = document.querySelector('#mt thead tr.mhead th').getBoundingClientRect().top - box.getBoundingClientRect().top;
      const grpTop = document.querySelector('#mt thead tr.mgrp th:nth-child(2)').getBoundingClientRect().top - box.getBoundingClientRect().top;
      const mon = document.querySelector('#mt tbody tr td:first-child').getBoundingClientRect().left - box.getBoundingClientRect().left;
      const corner = document.querySelector('#mt thead th.mcorner').getBoundingClientRect().left - box.getBoundingClientRect().left;
      const scrolled = (box.scrollHeight <= box.clientHeight || box.scrollTop > 0) && box.scrollLeft > 0;
      const foot = document.querySelector('#mt tfoot td').getBoundingClientRect().bottom - box.getBoundingClientRect().bottom;
      box.scrollTop = 0; box.scrollLeft = 0;
      return { grp, nHead, nBody, cut, overflow: cs.overflowY, thTop0, top1, grpTop, mon, corner, scrolled, foot };
    }""")
    if OUT:
        await pg.evaluate("document.querySelector('.scroll.mt').scrollIntoView({ block: 'start' }); window.scrollBy(0, -70)")
        await pg.wait_for_timeout(200); await pg.screenshot(path=os.path.join(OUT, f'year_table_{w}x{h}.png'))
        await pg.evaluate("const b = document.querySelector('.scroll.mt'); b.scrollTop = 220; b.scrollLeft = 500")
        await pg.wait_for_timeout(200); await pg.screenshot(path=os.path.join(OUT, f'year_table_{w}x{h}_scrolled.png'))
    await b.close(); return r, errs
async def main():
    ok = True
    async with async_playwright() as p:
        for w, h in [(1366, 768), (1920, 1080)]:
            r, errs = await check(p, w, h)
            names = [g[0] for g in r['grp']]
            good = (names == ['Month', 'Turnover, GSTR-3B 3.1', 'Credit by bucket', 'Filed', 'Working', 'Shortfall and interest'] and sum(g[1] for g in r['grp'][1:]) == r['nBody'] - 1
                    and r['nHead'] == r['nBody'] and not r['cut'] and r['overflow'] == 'auto' and r['scrolled'] and abs(r['top1'] - r['thTop0']) < 1.5 and r['grpTop'] < 1.5
                    and abs(r['mon']) < 1.5 and abs(r['corner']) < 1.5 and r['foot'] < 1.5 and not errs)
            print(f'{w}x{h}', r, '| errors', errs[:2]); ok = ok and good
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
