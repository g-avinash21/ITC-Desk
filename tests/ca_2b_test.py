# Bills not in GSTR-2B: not claimed and not reversed (s.16(2)(aa), Rule 36(4), Circular 170/02/2022-GST). Made-up figures.
import asyncio, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = [os.path.join(HERE, '..', 'index.html'), os.path.join(HERE, '..', 'ITC_Desk_office.html')]
async def main():
    fails = []
    def ok(c, w):
        if not c: fails.append(w)
    for f in FILES:
        s = open(f, encoding='utf-8').read(); n = os.path.basename(f)
        ok('ITC to be Claimed' not in s and '2B Pending' not in s, n + ': not-in-2B credit still put in a reversal or rollover ledger')
        ok('move its GST Return Effective Date' in s, n + ': checklist item 1 not corrected')
        ok('Finance Act 2023' not in s.replace('Finance Act 2023 read with', ''), n + ': "Finance Act 2023" without the comma in app text')
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.abspath(FILES[0])); await pg.wait_for_timeout(700)
        r = await pg.evaluate("""() => {
          $('meta_period').value = 'September 2026'; $('meta_gstin').value = '29AAAAA0000A1Z5';
          importedRows = [{ date: '2026-09-05', party: 'A', ledger: 'Office rent', taxable: 10000, igst: 0, cgst: 900, sgst: 900, in2B: true, bucket: 'C2', how: 'user', src: 'tally' },
                          { date: '2026-09-20', party: 'Late filer', ledger: 'Stationery', taxable: 5000, igst: 0, cgst: 450, sgst: 450, in2B: false, bucket: 'C2', how: 'user', src: 'tally' }];
          $('imp_31a').value = 50000; $('imp_31c').value = 50000; pushImportToCalculator(false); r37Bills = []; calcAll(); renderR37Table();
          const k = window._calc1, t = $('tallyVoucherText').innerText, t4 = $('res1').innerText;
          const no37 = !/Rule 37, temporary reversal/.test(t);
          r37Bills = [{ party: 'S', billNo: '9', invDate: '2026-01-10', gross: 11800, itc: 1800, paid180: 0, statusOverride: 'auto' }];
          $('r37_cutoff').value = '2026-09-30'; renderR37Table(); const t2 = $('tallyVoucherText').innerText;
          return { T: k.T, rev: k.rev4B1, alert: /Not claimed this month, and not a reversal/.test(t), alt: /Set Effective Date \\(Alt\\+L\\)/.test(t), no37,
                   r37: /Non-payment to the Supplier – Rule 37\\(2\\)/.test(t2), r37amt: /1,800\\.00/.test(t2.slice(t2.indexOf('Rule 37, temporary'))), rollover: /Rollover/.test(t + t2) };
        }""")
        ok(abs(r['T'] - 1800) < 0.01, 'T should leave out the not-in-2B bill: %r' % r)
        ok(abs(r['rev'] - 900) < 0.01, 'reversal: %r' % r)
        ok(r['alert'] and r['alt'], 'not-in-2B note or Tally step missing: %r' % r)
        ok(r['no37'], 'Rule 37 voucher shown with no Rule 37 bills')
        ok(r['r37'] and r['r37amt'], 'Rule 37 voucher missing or wrong: %r' % r)
        ok(not r['rollover'], 'rollover still in the vouchers')
        ok(not errs, 'page errors %r' % errs)
        await b.close()
    print('fail list:', fails); print('PASS' if not fails else 'FAILED')
asyncio.run(main())
