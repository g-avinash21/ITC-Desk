# Capital goods that move to common use later (exempt to common, taxable to common) carry no Tm before the month of
# the switch. Single period already left them out; the Capital goods tab's tile and the Full year table's Tc pool
# counted them from the invoice date, so the year's Te was too high for the months before the switch. Made-up assets.
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""() => {
          $('FY').value = 2026; buildPeriodDropdown('June 2026'); buildMonths();
          cgAssets = [{ name: 'Plant', invDate: '2024-07-01', mode: 'taxable_to_common', switchDate: '2026-10-15', gst: 540000 },
                      { name: 'Server', invDate: '2025-04-01', mode: 'exempt_to_common', switchDate: '2026-02-01', gst: 120000 },
                      { name: 'Lathe', invDate: '2026-05-20', mode: 'common', switchDate: '2026-05-20', gst: 60000 }];
          renderCG(); calcAll();
          const m = calcCGMetrics();
          return { single: m.sumTmPeriod, tile: m.sumTm, jun: cgPoolForMonth(2) / 60, sep: cgPoolForMonth(5) / 60, oct: cgPoolForMonth(6) / 60, apr: cgPoolForMonth(0) / 60 };
        }""")
        near = lambda a, b: abs(a - b) < 0.01
        # June: Server 2,000 + Lathe 1,000; the Plant only from October (540000 x 39/60 / 39 = 9,000 a month)
        ok = near(r['single'], 3000) and near(r['tile'], 3000) and near(r['jun'], 3000) and near(r['sep'], 3000) and near(r['oct'], 12000) and near(r['apr'], 2000) and not errs
        print(r, '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
