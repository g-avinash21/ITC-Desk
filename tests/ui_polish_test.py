# UI polish: dark theme really is dark, small grey labels pass WCAG AA, banner labels share one line,
# the top More menu is one line per item, and the five steps fit on one row at 1366 px. Made-up demo data only.
import asyncio, os
from playwright.async_api import async_playwright
JS = r"""() => {
  const rgb = s => s.match(/[\d.]+/g).slice(0, 3).map(Number);
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const cr = (a, b) => { const x = lum(rgb(a)), y = lum(rgb(b)); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const r = {};
  showTab(1);
  const hl = document.querySelector('#p1 .hero-label');
  r.metaContrast = cr(getComputedStyle(hl).color, getComputedStyle(document.querySelector('#p1 .card')).backgroundColor);
  r.labelTops = new Set([...document.querySelectorAll('#kband .kl')].map(e => Math.round(e.getBoundingClientRect().top))).size;
  document.querySelector('.topmore').open = true;
  r.menuOneLine = [...document.querySelectorAll('.topmore-pop button')].every(b => b.getBoundingClientRect().height < 44);
  document.querySelector('.topmore').open = false;
  showTab(0);
  r.cutNotes = [...document.querySelectorAll('#fsteps li:not(:first-child) small')].filter(x => x.scrollWidth > x.clientWidth).length;
  r.stepRows = new Set([...document.querySelectorAll('#fsteps li')].map(e => Math.round(e.getBoundingClientRect().top))).size;
  const bs = document.querySelector('tr.bucket-sum td'); r.bucketSumRule = bs ? getComputedStyle(bs).borderBottomStyle : 'none';
  toggleTheme(); showTab(1);
  const card = document.querySelector('#p1 .card'), cs = getComputedStyle(card);
  r.darkCard = lum(rgb(cs.backgroundColor)) < 0.05; r.darkInk = cr(cs.color, cs.backgroundColor);
  const inp = document.getElementById('T_cgst') || document.querySelector('#p1 input[type=number]');
  r.darkInput = cr(getComputedStyle(inp).color, getComputedStyle(inp).backgroundColor);
  const seal = document.getElementById('fnext_btn'); r.darkButton = cr(getComputedStyle(seal).color, getComputedStyle(seal).backgroundColor);
  toggleTheme();
  return r; }"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ok = True
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(viewport={'width': 1366, 'height': 768}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(700)
            await pg.evaluate("loadSep2026TallyDemo()"); await pg.wait_for_timeout(600)
            r = await pg.evaluate(JS)
            checks = {'grey labels AA': r['metaContrast'] >= 4.5, 'banner labels on one line': r['labelTops'] == 1,
                      'More menu one line each': r['menuOneLine'], 'five steps on one row at 1366': r['stepRows'] == 1, 'step figures never cut': r['cutNotes'] == 0,
                      'one double rule in Review': r['bucketSumRule'] in ('none', 'hidden'),
                      'dark cards': r['darkCard'], 'dark text readable': r['darkInk'] >= 7, 'dark inputs readable': r['darkInput'] >= 4.5,
                      'dark button AA': r['darkButton'] >= 4.5, 'no errors': not errs}
            for k, v in checks.items(): print(f, ('PASS ' if v else 'FAIL ') + k)
            print(f, r); ok = ok and all(checks.values()); await pg.close()
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
