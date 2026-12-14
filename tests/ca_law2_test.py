# CA re-review of v1.0.24 (made-up figures only)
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
        ok('Tie, Rule 43(1)(c)' not in s, n + ': Tie column still cites Rule 43(1)(c) instead of its proviso')
        ok(s.count('Tie, proviso to Rule 43(1)(c)') == 2, n + ': Tie column label')
        ok('proviso to <b>Rule 43(1)(d)</b>: no Tie' in s, n + ': capital goods intro')
        ok('the whole reversed ITC is reclaimed' not in s, n + ': Rule 37 intro says the whole ITC comes back on part payment')
        ok('<option value="fromAvail" selected>' in s, n + ': Rule 37 default interest basis')
        ok('Ask Guru' not in s, n + ': Ask Guru still mentioned')
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.abspath(FILES[0])); await pg.wait_for_timeout(700)
        r = await pg.evaluate("""() => {
          $('meta_period').value = 'September 2026'; $('meta_gstin').value = '29AAAAA0000A1Z5';
          // A purchase return on goods for exempt sales (credit reversed in full earlier) larger than the month's reversal
          importedRows = [{ date: '2026-09-05', party: 'A', ledger: 'Exempt goods purchase', taxable: -2000, igst: 0, cgst: -50, sgst: -50, in2B: true, bucket: 'T2', how: 'user', dn: true, src: 'tally' },
                          { date: '2026-09-06', party: 'B', ledger: 'Rent', taxable: 1000, igst: 0, cgst: 90, sgst: 90, in2B: true, bucket: 'C2', how: 'user', src: 'tally' }];
          $('imp_31a').value = 1000; $('imp_31c').value = 1000; pushImportToCalculator(false); calcAll();
          const neg = { rev: window._calc1.rev4B1, txt: $('res1').innerText };
          // Client switch clears the whole-year and bank figures of the earlier client
          $('ann_filed').value = 5000; $('ann_demand').value = 7000; $('Tsp').value = 300; clearClientWork();
          return { rev: neg.rev, warn: /file Table 4\\(B\\)\\(1\\) as ₹ 0/.test(neg.txt) && /4\\(A\\)\\(5\\)/.test(neg.txt), filed: $('ann_filed').value, demand: $('ann_demand').value, tsp: $('Tsp').value };
        }""")
        ok(abs(r['rev'] + 10) < 0.01, 'negative month figure: %r' % r)
        ok(r['warn'], 'no warning for a reversal below nil')
        ok(r['filed'] == '' and r['demand'] == '' and r['tsp'] == '', 'client switch kept the earlier client figures: %r' % r)
        r2 = await pg.evaluate("""() => { importedRows = [{ date: '2026-09-06', party: 'B', ledger: 'Rent', taxable: 1000, igst: 0, cgst: 90, sgst: 90, in2B: true, bucket: 'C2', how: 'user', src: 'tally' }];
          pushImportToCalculator(false); calcAll(); return /below nil/.test($('res1').innerText); }""")
        ok(not r2, 'below-nil warning shown for a normal month')
        ok(not errs, 'page errors %r' % errs)
        await b.close()
    print('fail list:', fails); print('PASS' if not fails else 'FAILED')
asyncio.run(main())
