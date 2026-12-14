# The financial year list follows today's date in India: FY 2026-27 is the top and default until 31-03-2027,
# FY 2027-28 appears by itself on 01-04-2027 and is then the default, in every year picker (top bar, Auto, Full year).
import asyncio, os, datetime
from playwright.async_api import async_playwright
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
fails = []
def ok(c, m):
    if not c: fails.append(m); print('FAIL', m)
async def at(p, f, when):
    b = await p.chromium.launch(); ctx = await b.new_context(timezone_id='Asia/Kolkata'); pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.clock.install(time=when)
    await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(800)
    r = await pg.evaluate("""() => {
      try { showTab(0); } catch (e) {}
      const o = id => $(id) ? Array.from($(id).options).map(x => x.value) : null;
      if (typeof autoPeriodSync === 'function') { try { autoPeriodSync(); } catch (e) {} }
      try { yrSync(); } catch (e) {}
      return { fy: $('FY').value, list: o('FY'), period: $('meta_period').value, auto: o('auto_fy'), yr: o('yr_fy') };
    }""")
    await b.close(); return r, errs
async def main():
    async with async_playwright() as p:
        for f in ['index.html', 'ITC_Desk_office.html']:
            r, e = await at(p, f, datetime.datetime(2026, 12, 14, 17, 0, tzinfo=IST))
            ok(r['fy'] == '2026' and r['list'][0] == '2026' and '2027' not in r['list'], f'{f}: Dec 2026 {r}')
            ok(r['period'] == 'September 2026', f'{f}: default period {r["period"]}')
            r, e = await at(p, f, datetime.datetime(2027, 3, 31, 23, 30, tzinfo=IST))
            ok(r['fy'] == '2026' and '2027' not in r['list'], f'{f}: 31-03-2027 {r}')
            r, e = await at(p, f, datetime.datetime(2027, 4, 1, 0, 30, tzinfo=IST))
            ok(r['fy'] == '2027' and r['list'][:2] == ['2027', '2026'], f'{f}: 01-04-2027 {r}')
            ok(r['period'].endswith('2027') or r['period'].endswith('2028'), f'{f}: period in FY 2027-28 {r["period"]}')
            ok(not r['yr'] or r['yr'][0] == '2027', f'{f}: Full year picker {r["yr"]}')
            ok(not e, f'{f}: page errors {e}')
    print('fy list: all passed' if not fails else f'fy list: {len(fails)} failed')
asyncio.run(main())
