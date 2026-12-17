# The Review tab's ledger-wise summary has no question box ("N questions for this client", "What is it used for?",
# "No questions for this client"): the tool decides each bucket itself and staff change it in the table's bucket
# dropdown. Made-up rows only.
import asyncio, os, re
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); res = {}
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(600)
            seen = []
            for setup in ["loadSep2026TallyDemo()", "loadEx1()",
                          """(() => { importedRows = [
                              { date: '2026-09-21', party: 'Made Up Traders', ledger: 'Office Repairs', taxable: 10000, igst: 0, cgst: 900, sgst: 900, in2B: true, bucket: 'C2', how: 'auto', check: true, lvl: 'ask', askTxt: 'painting at the owner\\'s house', askB: 'T1', narr: "painting at owner's house" },
                              { date: '2026-09-22', party: 'Made Up Traders', ledger: 'Purchase @ 18%', taxable: 10000, igst: 0, cgst: 900, sgst: 900, in2B: true, bucket: 'T4', how: 'auto' }];
                            $('imp_31a').value = 700000; $('imp_31c').value = 300000; renderImporterTable(); })()"""]:
                await pg.evaluate(setup); await pg.wait_for_timeout(300)
                await pg.evaluate("showTab(0)"); await pg.wait_for_timeout(150)
                r = await pg.evaluate("""() => { const s = $('impLedgerSummary'); return {
                    box: !!document.getElementById('askBox') || !!document.querySelector('.askbox, .askq'),
                    txt: s ? s.innerText : '', sel: s ? s.querySelectorAll('select').length : 0,
                    fn: typeof askPanelHtml !== 'undefined' || typeof ASK_OPTS !== 'undefined' }; }""")
                bad = r['box'] or r['fn'] or bool(re.search(r'questions? for this client|What is it used for|Only for sales with GST', r['txt'])) or r['sel'] == 0
                seen.append((setup[:24], not bad, r['sel']))
            ok = all(x[1] for x in seen) and not errs
            print(f, seen, errs[:2]); res[f] = ok; await pg.close()
        print('PASS' if all(res.values()) else 'FAIL'); await b.close()
asyncio.run(main())
