# New financial year by itself: the year list grows on 1 April, the file opens on the return being filed
# (last month), and FY 2027-28 works through the whole app. Made-up figures only.
import asyncio, os, sys, datetime
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [os.path.join(ROOT, 'index.html'), os.path.join(ROOT, 'ITC_Desk_office.html')]
# date -> (newest FY in the list, FY chosen on opening, period chosen on opening)
CASES = {
    '2026-12-18': ('2026', '2026', 'November 2026'),
    '2027-03-31': ('2026', '2026', 'February 2027'),
    '2027-04-01': ('2027', '2026', 'March 2027'),
    '2027-05-02': ('2027', '2027', 'April 2027'),
    '2028-01-10': ('2027', '2027', 'December 2027'),
    '2028-04-01': ('2028', '2027', 'March 2028'),
    '2028-05-03': ('2028', '2028', 'April 2028'),
}
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  [{info}]'))
    if not ok: fails.append(name)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for F in FILES:
            tag = os.path.basename(F)
            for dt, (top, sel, per) in CASES.items():
                pg = await b.new_page(); errs = []
                pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.clock.install(time=datetime.datetime.fromisoformat(dt + 'T10:00:00+05:30'))
                await pg.goto('file://' + F); await pg.wait_for_timeout(700)
                r = await pg.evaluate("""() => ({ top: $('FY').options[0].value, sel: $('FY').value, per: $('meta_period').value,
                  auto: $('auto_fy').options[0].value, autoSel: $('auto_fy').value, yr: $('yr_fy').options[0].value })""")
                check(f'{tag} {dt}: newest FY {top}', r['top'] == top and r['auto'] == top and r['yr'] == top, r)
                check(f'{tag} {dt}: opens on {per}', r['sel'] == sel and r['per'] == per and r['autoSel'] == sel, r)
                check(f'{tag} {dt}: no page errors', not errs, errs)
                await pg.close()
            # FY 2027-28 through the app
            pg = await b.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.clock.install(time=datetime.datetime.fromisoformat('2027-06-15T10:00:00+05:30'))
            await pg.goto('file://' + F); await pg.wait_for_timeout(700)
            r = await pg.evaluate("""() => {
              $('FY').value = '2027'; buildPeriodDropdown('May 2027'); buildMonths(); calcAll();
              const d = parsePeriodDate();
              const months = [...document.querySelectorAll('#mtbl tbody tr td:first-child, tbody tr[id^="r"] td:first-child')].map(x => x.textContent.trim());
              const r37 = computeR37Row({ invDate: '2027-01-02', gross: 118000, itc: 18000, paid180: 0 }, new Date(2027, 6, 5), 'from181');
              return { per: $('meta_period').value, d: [d.getFullYear(), d.getMonth()], first: months[0], last: months[11],
                       dead: $('tu_deadline').value, q4: [...$('meta_period').options].some(o => o.value === 'Q4 (Jan–Mar 2028)'),
                       full: [...$('meta_period').options].some(o => o.value === 'Full Year FY 2027-28'), age: r37.ageDays };
            }""")
            check(f'{tag} FY 2027-28: May 2027 is 1 May 2027', r['per'] == 'May 2027' and r['d'] == [2027, 4], r)
            check(f'{tag} FY 2027-28: year table Apr-27 to Mar-28', r['first'] == 'Apr-27' and r['last'] == 'Mar-28', r)
            check(f'{tag} FY 2027-28: true-up by the September 2028 return (Rule 42(2))', r['dead'].startswith('September 2028'), r)
            check(f'{tag} FY 2027-28: Q4 and Full Year periods', r['q4'] and r['full'], r)
            check(f'{tag} FY 2027-28: Rule 37 age counted across the year end', r['age'] == 184, r)
            await pg.evaluate("loadEx1()"); await pg.wait_for_timeout(400)
            k = await pg.evaluate("() => ({ fy: $('FY').value, big: (document.querySelector('#res1 .hero .big') || {}).textContent || '' })")
            check(f'{tag} FY 2027-28: example works out a reversal', any(ch.isdigit() for ch in k['big']), k)
            check(f'{tag} FY 2027-28: no page errors', not errs, errs)
            await pg.close()
        await b.close()
    print('fy rollover:', 'all passed' if not fails else f'{len(fails)} FAILED')
    sys.exit(1 if fails else 0)

asyncio.run(main())
