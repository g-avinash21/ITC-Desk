# Text from Tally or a file can never run as code or as a spreadsheet formula:
# - a ledger name in the "Ineligible ITC" buttons (it could close the attribute through &quot;)
# - a backup file: __proto__ keys, an HTML seal fingerprint, amounts typed as text
# - CSV export: names starting with = + - @ are kept as text (formula injection); real numbers stay numbers
import asyncio, os
from playwright.async_api import async_playwright
EVIL = 'Purchase x&quot;);window.__x=1;//'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(accept_downloads=True); pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""async (evil) => {
          window.__x = 0; window.eligFixList = () => {}; window.eligFixSet = () => {};
          importedRows = [{ date: '2026-09-05', party: 'Alpha', ledger: evil, taxable: 1000, igst: 0, cgst: 90, sgst: 90, in2B: true, bucket: 'T3', inelig: true, eligFix: true, how: 'tally' },
                          { date: '2026-09-05', party: 'Beta', ledger: 'Purchase of goods', taxable: 1000, igst: 0, cgst: 90, sgst: 90, in2B: true, bucket: 'T3', inelig: true, how: 'tally' }];
          renderImporterTable();
          const btns = [...document.querySelectorAll('button')].filter(x => /eligFix/.test(x.getAttribute('onclick') || ''));
          btns.forEach(x => x.click());
          // backup with a polluted key, an HTML fingerprint and text amounts
          const bk = JSON.parse('{"meta_gstin":"29AABCU9603R1ZM","meta_name":"Gamma","FY":"2026","meta_period":"September 2026","__proto__":{"polluted":1},' +
            '"_ledgerMemory":{"__proto__":{"x":1},"29AABCU9603R1ZM|rent":"C2"},' +
            '"_seal":{"hash":"<img src=x onerror=window.__x=2>","at":"2026-09-30T10:00:00Z","payload":"{}"},' +
            '"importedRows":[{"date":"2026-09-05","party":"Alpha","ledger":"Rent","taxable":"10,000.00","igst":"0","cgst":"900","sgst":"900","in2B":true,"bucket":"C2"}],' +
            '"imp_31a":"800000","imp_31c":"200000"}');
          applyState(bk, true); await new Promise(r => setTimeout(r, 300));
          return { buttons: btns.length, x: window.__x, polluted: ({}).polluted === undefined && Object.getPrototypeOf(customLedgerMemory) === Object.prototype, seal: SEAL.seal, T: importedRows[0].cgst + importedRows[0].sgst + importedRows[0].taxable, types: typeof importedRows[0].cgst };
        }""", EVIL)
        # CSV export
        await pg.evaluate("""() => { importedRows = [{ date: '2026-09-05', party: 'Alpha', ledger: '=HYPERLINK("http://x.invalid","click")', taxable: 1000, igst: 0, cgst: 90, sgst: 90, in2B: true, bucket: 'C2' },
            { date: '2026-09-05', party: 'Beta', ledger: '+91 Phone Charges', taxable: 1000, igst: 0, cgst: 9, sgst: 9, in2B: true, bucket: 'C2' },
            { date: '2026-09-05', party: 'Gamma', ledger: '@SUM(A1)', taxable: 1000, igst: 0, cgst: 5, sgst: 5, in2B: true, bucket: 'C2' },
            { date: '2026-09-05', party: 'Delta', ledger: '-Discount Received', taxable: -100, igst: 0, cgst: -4.5, sgst: -4.5, in2B: true, bucket: 'C2' }];
            $('meta_name').value = '=cmd|calc'; pushImportToCalculator(false); }""")
        async with pg.expect_download() as dl:
            await pg.evaluate("exportCSV()")
        d = await dl.value; path = await d.path(); csv = open(path, encoding='utf-8-sig').read()
        cells = [c for line in csv.splitlines() for c in line.split('","')]
        risky = [c.strip('"') for c in cells if c.strip('"')[:1] and c.strip('"')[:1] in '=+-@' and not c.strip('"').replace('-', '', 1).replace('.', '', 1).replace(',', '').isdigit()]
        quoted = all(x in csv for x in ["\"'=HYPERLINK", "\"'+91 Phone", "\"'@SUM", "\"'-Discount", "\"'=cmd|calc"])
        ok = r['buttons'] >= 1 and r['x'] == 0 and r['polluted'] and r['seal'] is None and r['T'] == 11800 and r['types'] == 'number' and not risky and quoted and not errs
        print('buttons', r['buttons'], '| code ran', r['x'], '| proto clean', r['polluted'], '| seal', r['seal'], '| T', r['T'], '| csv risky cells', risky[:3], '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
