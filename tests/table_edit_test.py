# Typing in the bill table and the Rule 37 table: every key lands in the cell (the table used to be re-drawn after the
# first key, so "12345" became "1"), a click from one edited cell straight into the next is not lost, and the figures
# follow once the cell is left. Made-up bills only.
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        await pg.evaluate("""() => {
          importedRows = [{ date: '2026-09-05', party: 'Alpha Stores', ledger: 'Office Rent', taxable: 10000, igst: 0, cgst: 900, sgst: 900, in2B: true, bucket: 'C2', how: 'file' },
                          { date: '2026-09-06', party: 'Beta Traders', ledger: 'Purchase @ 18%', taxable: 20000, igst: 0, cgst: 1800, sgst: 1800, in2B: true, bucket: 'T4', how: 'file' }];
          $('imp_31a').value = 800000; $('imp_31c').value = 200000; renderImporterTable(); pushImportToCalculator(false);
          for (let i = 0; i < 8; i++) { showTab(i); if (document.getElementById('impBody').offsetParent) break; } }""")
        cell = lambda r, c: pg.locator(f'#impBody tr:nth-child({r}) td:nth-child({c}) input')
        # IGST of the first bill: type a whole number
        await cell(1, 5).click(); await cell(1, 5).fill(''); await pg.keyboard.type('12345', delay=20)
        igst_typed = await pg.evaluate("importedRows[0].igst")
        # straight from that cell into CGST of the second bill, without leaving the table
        await cell(2, 6).click(); await pg.keyboard.press('Control+A'); await pg.keyboard.type('2500', delay=20)
        cgst2 = await pg.evaluate("importedRows[1].cgst")
        # ledger name: the whole word lands; the bucket is judged once, when the cell is left
        await cell(1, 3).click(); await pg.keyboard.press('End'); await pg.keyboard.type(' Hall', delay=20)
        led = await pg.evaluate("importedRows[0].ledger")
        await pg.locator('body').click(position={'x': 5, 'y': 5}); await pg.wait_for_timeout(200)
        t_after = await pg.evaluate("[num('T'), document.querySelector('#impFoot').innerText.includes('12,345.00')]")
        # Rule 37 table
        await pg.evaluate("""() => { r37Bills = [{ party: 'Gamma Supplies', billNo: 'G-1', invDate: '2026-01-10', gross: 118000, itc: 18000, paid180: 0, statusOverride: 'auto' }];
          $('r37_cutoff').value = '2026-10-20'; renderR37Table(); for (let i = 0; i < 8; i++) { showTab(i); if (document.getElementById('r37Body').offsetParent) break; } }""")
        rc = lambda c: pg.locator(f'#r37Body tr:nth-child(1) td:nth-child({c}) input')
        await rc(5).click(); await pg.keyboard.press('Control+A'); await pg.keyboard.type('236000', delay=20)
        await rc(7).click(); await pg.keyboard.press('Control+A'); await pg.keyboard.type('59000', delay=20)
        r37 = await pg.evaluate("[r37Bills[0].gross, r37Bills[0].paid180]")
        await rc(3).focus(); await pg.keyboard.type('03152026', delay=30)  # en-US order: month, day, year
        d37 = await pg.evaluate("r37Bills[0].invDate")
        await pg.locator('body').click(position={'x': 5, 'y': 5}); await pg.wait_for_timeout(200)
        unpaid = await pg.evaluate("document.querySelector('#r37Foot').innerText")
        ok = igst_typed == 12345 and cgst2 == 2500 and led == 'Office Rent Hall' and t_after[0] == 12345 + 900 + 900 + 2500 + 1800 and t_after[1] \
            and r37 == [236000, 59000] and d37 == '2026-03-15' and '1,77,000.00' in unpaid and not errs
        print('igst', igst_typed, '| next cell', cgst2, '| ledger', led, '| T', t_after, '| r37', r37, d37, '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
