# Packing material bought at another rate than the stock (e.g. poly packs at 18% while stock is bought at 3%) is
# common credit with a plain reason and no Check; a ledger split across buckets says what the split is, not "Mixed";
# and the one-line reason is long enough to say something. Made-up data only.
import asyncio, os, sys
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [os.path.join(ROOT, 'index.html'), os.path.join(ROOT, 'ITC_Desk_office.html')]
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  [{info}]'))
    if not ok: fails.append(name)
JS = """() => {
  const row = (ledger, party, taxable, rate, extra) => Object.assign({ date: '2026-11-10', party, ledger, taxable, igst: 0, cgst: +(taxable * rate / 200).toFixed(2), sgst: +(taxable * rate / 200).toFixed(2), in2B: true }, extra || {});
  importedRows = [];
  for (let i = 0; i < 40; i++) importedRows.push(row('Purchase', 'Gold Supplier ' + i, 100000, 3));
  importedRows.push(row('GST PUR 18%', 'Krishna Sai Polypacks', 29101.67, 18));
  importedRows.push(row('Freight Charges-RCM', 'Truck A', 1000, 5, { bucket: 'T4', how: 'file' }));
  importedRows.push(row('Freight Charges-RCM', 'Truck B', 1000, 5, { bucket: 'C2', how: 'file' }));
  $('imp_31a').value = 5000000; $('imp_31c').value = 1000000;
  judgeBuckets(); renderImporterTable();
  const trs = [...document.querySelectorAll('#impLedgerSummary tbody tr')];
  const pk = trs.find(t => /GST PUR 18%/.test(t.textContent)), fr = trs.find(t => /Freight Charges-RCM/.test(t.textContent));
  return { pk: pk ? pk.textContent.replace(/\\s+/g, ' ') : '', pkSel: pk ? pk.querySelector('select').value : '', pkLine: pk ? (pk.querySelector('.why1') || {}).textContent || '' : '',
           fr: fr ? fr.querySelector('select').selectedOptions[0].textContent : '' };
}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for F in FILES:
            tag = os.path.basename(F); pg = await b.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + F); await pg.wait_for_timeout(600)
            r = await pg.evaluate(JS)
            check(f'{tag}: poly packs at 18% are common credit', r['pkSel'] == 'C2', r)
            check(f'{tag}: reason says packing material, Rule 42(1)(h)', 'Packing material' in r['pk'] and '42(1)(h)' in r['pk'], r['pk'][:300])
            check(f'{tag}: no Check on packing', 'Check the bill' not in r['pk'], r['pk'][:300])
            check(f'{tag}: one line says what it is', r['pkLine'].startswith('Packing material'), r['pkLine'])
            check(f'{tag}: split ledger says Split: T4 + C2, not Mixed', r['fr'].startswith('Split: ') and 'Mixed' not in r['fr'], r['fr'])
            check(f'{tag}: no page errors', not errs, errs)
            await pg.close()
        await b.close()
    print('packing/split:', 'all passed' if not fails else f'{len(fails)} FAILED'); sys.exit(1 if fails else 0)
asyncio.run(main())
