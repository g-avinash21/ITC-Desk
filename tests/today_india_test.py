# "Today" is the date in India, at any hour. Before 5:30 a.m. the page took the UTC date (yesterday) for "Interest up
# to", the Rule 37 cut-off and the Rule 43 catch-up; and the whole-year interest to today counted one day more after noon.
import asyncio, os, re, datetime
from playwright.async_api import async_playwright
HTML = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
async def at(p, when):
    b = await p.chromium.launch(); ctx = await b.new_context(timezone_id='Asia/Kolkata'); pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.clock.install(time=when)
    await pg.goto(HTML); await pg.wait_for_timeout(800)
    r = await pg.evaluate("""() => {
      r37Bills = [{ party: 'Alpha', billNo: 'A-1', invDate: '2026-06-16', gross: 118000, itc: 18000, paid180: 0, statusOverride: 'auto' }];
      $('r37_cutoff').value = '';
      const tot = getR37Totals(), age = tot.overdueCount ? 181 : 180;
      $('FY').value = '2025'; buildPeriodDropdown('Full Year FY 2025-26'); $('meta_period').value = 'Full Year FY 2025-26';
      $('T').value = 100000; $('T4').value = 40000; $('E').value = 300000; $('F').value = 1000000; $('ann_filed').value = 0; $('ann_upto').value = '';
      calcAll();
      const m = $('res1').innerText.match(/(\\d+) days at/);
      return { upto: $('UPTO').value, today: $('UPTO').value, age, rev37: tot.revTotal, days: m ? +m[1] : null };
    }""")
    await b.close(); return r, errs
async def main():
    async with async_playwright() as p:
        early, e1 = await at(p, datetime.datetime(2026, 12, 14, 1, 0, tzinfo=IST))    # 1 a.m. in India: 13 December in UTC
        late, e2 = await at(p, datetime.datetime(2026, 12, 14, 15, 0, tzinfo=IST))    # 3 p.m. in India
        ok = early['upto'] == '2026-12-14' and early['today'] == '2026-12-14' and early['age'] == 181 and early['rev37'] > 0 \
            and early['days'] is not None and early['days'] == late['days'] == 258 and not e1 and not e2
        print('1 a.m.', early, '| 3 p.m.', late, '| errors', (e1 + e2)[:2])
        print('PASS' if ok else 'FAIL')
asyncio.run(main())
