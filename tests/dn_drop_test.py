# A Tally XML file dropped on Import: debit notes (purchase returns, any type under Debit Note) lower the credit, as
# Auto mode reads them: same ledger and bucket, negative taxable value and tax. They are never time-barred under
# section 16(4) (that limit is on taking credit, not on reducing it). The PDF and the month working carry them. Made-up vouchers.
import asyncio, os, json
from playwright.async_api import async_playwright
L = lambda n, a: f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{n}</LEDGERNAME><AMOUNT>{a:.2f}</AMOUNT></ALLLEDGERENTRIES.LIST>'
def V(t, d, party, lines): return f'<VOUCHER VCHTYPE="{t}"><DATE>{d}</DATE><VOUCHERTYPENAME>{t}</VOUCHERTYPENAME><PARTYLEDGERNAME>{party}</PARTYLEDGERNAME>' + ''.join(L(*x) for x in lines) + '</VOUCHER>'
XML = ('<ENVELOPE><BODY><DATA><TALLYMESSAGE>'
  '<VOUCHERTYPE NAME="Purchase Return"><PARENT>Debit Note</PARENT></VOUCHERTYPE>'
  + V('Purchase', '20260905', 'Alpha Mills', [('Alpha Mills', 23600), ('Purchase @ 18%', -20000), ('Input CGST', -1800), ('Input SGST', -1800)])
  + V('Purchase', '20260906', 'Beta Rentals', [('Beta Rentals', 11800), ('Office Rent', -10000), ('Input CGST', -900), ('Input SGST', -900)])
  + V('Debit Note', '20260918', 'Alpha Mills', [('Alpha Mills', -5900), ('Purchase @ 18%', 5000), ('Input CGST', 450), ('Input SGST', 450)])
  + V('Purchase Return', '20260920', 'Gamma Imports', [('Gamma Imports', -1180), ('Interstate Purchase @ 18%', 1000), ('Input IGST', 180)])
  + V('Debit Note', '20260921', 'Delta Traders', [('Delta Traders', -19635), ('Purchase', 19635)])   # a return of goods bought without GST
  + '</TALLYMESSAGE></DATA></BODY></ENVELOPE>')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""async (xml) => {
          const R = x => Math.round(x * 100) / 100, sum = rows => rows.reduce((a, r) => [R(a[0] + (r.igst || 0)), R(a[1] + (r.cgst || 0)), R(a[2] + (r.sgst || 0))], [0, 0, 0]);
          // drop path
          importedRows = []; parseTallyXML(xml, 'daybook.xml'); const drop = importedRows.slice();
          // Auto mode on the same vouchers
          const doc = new DOMParser().parseFromString(xml, 'text/xml');
          const V = Array.from(doc.getElementsByTagName('VOUCHER')).map(autoParseVch); V.forEach((v, i) => v._i = i);
          const Lm = { 'input cgst': { name: 'Input CGST', head: 'c' }, 'input sgst': { name: 'Input SGST', head: 's' }, 'input igst': { name: 'Input IGST', head: 'i' } };
          ['alpha mills', 'beta rentals', 'gamma imports', 'delta traders'].forEach(n => Lm[n] = { name: n, party: true });
          const auto = autoPurchaseRows(V, Lm, { purchase: 'Purchase', 'debit note': 'Debit Note', 'purchase return': 'Debit Note' }).rows.filter(x => !x.noTax);
          // month working and the 16(4) check on a return dated in an old year
          $('FY').value = 2026; buildPeriodDropdown('September 2026'); $('imp_31a').value = 800000; $('imp_31c').value = 200000;
          importedRows = drop.concat([{ date: '2023-05-10', party: 'Old Supplier', ledger: 'Purchase @ 18%', taxable: -1000, igst: 0, cgst: -90, sgst: -90, in2B: true, bucket: 'T4', dn: true }]);
          applySec164(); pushImportToCalculator(false); calcAll();
          const oldDn = importedRows[importedRows.length - 1];
          // full-year PDF with the negative rows
          buildPeriodDropdown('Full Year FY 2026-27'); $('meta_period').value = 'Full Year FY 2026-27'; pushImportToCalculator(false); calcAll();
          const cp = pdfMake.createPdf; pdfMake.createPdf = () => ({ download: () => Promise.resolve() }); savePdfReport(); pdfMake.createPdf = cp;
          const pdfTxt = JSON.stringify(window._lastPdfDef.content);
          return { drop: drop.map(x => [x.ledger, x.taxable, x.igst, x.cgst, x.sgst, x.bucket, !!x.dn]), dropSum: sum(drop), autoSum: sum(auto),
            autoLed: auto.map(x => [x.ledger, x.taxable, x.bucket]).sort().join('|'), dropLed: drop.map(x => [x.ledger, x.taxable, x.bucket]).sort().join('|'),
            oldDnIn: oldDn.in2B !== false && !oldDn.barred, T: window._calc1.T, pdfNeg: pdfTxt.includes('-450.00') && pdfTxt.includes('-180.00') };
        }""", XML)
        ok = (r['dropSum'] == [-180, 2250, 2250] and r['dropSum'] == r['autoSum'] and r['dropLed'] == r['autoLed'] and len(r['drop']) == 4
              and r['oldDnIn'] and r['pdfNeg'] and not errs)
        print(json.dumps(r)[:900], '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
