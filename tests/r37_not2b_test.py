# Rule 37 tracker: a bill not in GSTR-2B had no credit taken (section 16(2)(aa), Rule 36(4)), so Rule 37(1) has nothing
# to reverse. Skipped when marked "Not in GSTR-2B" on the tracker, or when the same bill is "Not in 2B yet" among the
# imported bills; a note lists the skipped bills. A bill in GSTR-2B is reversed exactly as before. Made-up bills only.
import asyncio, os, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""() => {
          $('r37_cutoff').value = '2026-10-20'; $('r37_util').value = 'fromAvail';
          const C = { party: 'Gamma Steel', billNo: 'G-77', invDate: '2026-01-10', gross: 118000, itc: 18000, paid180: 59000, statusOverride: 'auto' };
          r37Bills = [C]; renderR37Table();
          const before = getR37Totals();
          r37Bills = [
            { party: 'Alpha Paints', billNo: 'A-1', invDate: '2026-02-05', gross: 59000, itc: 9000, paid180: 0, statusOverride: 'not2b' },
            { party: 'Beta Tools', billNo: 'BT/9', invDate: '2026-03-01', gross: 23600, itc: 3600, paid180: 0, statusOverride: 'auto' },
            Object.assign({}, C)];
          // Beta's bill is "Not in 2B yet" among the imported bills (bill number written differently)
          importedRows = [{ date: '2026-03-01', party: 'Beta Tools', ledger: 'Tools', inv: 'bt-9', taxable: 20000, igst: 0, cgst: 1800, sgst: 1800, in2B: false, bucket: 'C2' },
                          { date: '2026-01-10', party: 'Gamma Steel', ledger: 'Steel', inv: 'G-77', taxable: 100000, igst: 0, cgst: 9000, sgst: 9000, in2B: true, bucket: 'T4' }];
          renderR37Table();
          const after = getR37Totals(), note = $('resRule37Summary').innerText, foot = $('r37Foot').innerText;
          const badges = [...document.querySelectorAll('#r37Body tr')].map(tr => tr.innerText.includes('no credit taken, skipped'));
          // the choice on the tracker is kept in a backup
          const st = JSON.parse(JSON.stringify(collectState())); applyState(st, true);
          const restored = getR37Totals();
          // marking Beta's import row as in GSTR-2B brings its reversal back
          importedRows = [{ date: '2026-03-01', party: 'Beta Tools', ledger: 'Tools', inv: 'bt-9', taxable: 20000, igst: 0, cgst: 1800, sgst: 1800, in2B: true, bucket: 'C2' }];
          const inNow = getR37Totals();
          return { before, after, restored, inNow, note, foot, badges };
        }""")
        bf, af = r['before'], r['after']
        note = r['note']
        ok = (abs(bf['revTotal'] - 9000) < 0.005 and abs(af['revTotal'] - bf['revTotal']) < 0.005 and abs(af['intTotal'] - bf['intTotal']) < 0.005 and af['overdueCount'] == 1
              and 'Not in GSTR-2B, so no credit was taken; nothing to reverse under Rule 37. If a filed return claimed it anyway, reverse it in Table 4(B)(2) (see the not-in-2B warning).' in note
              and 'Alpha Paints, 05-02-2026, tax ₹ 9,000.00' in note and 'Beta Tools, 01-03-2026, tax ₹ 3,600.00' in note and 'Gamma' not in note
              and r['badges'] == [True, True, False] and abs(r['restored']['revTotal'] - 9000) < 0.005 and abs(r['inNow']['revTotal'] - 12600) < 0.005 and not errs)
        print(json.dumps({k: r[k] for k in ['before', 'after', 'restored', 'inNow', 'badges']}), '|', note[:300].replace('\n', ' '), '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
