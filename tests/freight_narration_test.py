# On a freight bill the narration names the goods carried ("pulses, snacks"): it must not raise the food, gift or
# vehicle questions, while the same words on an ordinary expense still do. Made-up data only.
import asyncio, os, sys
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [os.path.join(ROOT, 'index.html'), os.path.join(ROOT, 'ITC_Desk_office.html')]
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  [{info}]'))
    if not ok: fails.append(name)
JS = """() => {
  const vch = (i, led, narr) => ({ _i: i, type: 'Payment', date: '2026-11-10', no: String(i), party: '', narr, cancelled: false, lines: [{ led, amt: -1000 }, { led: 'Bank', amt: 1000 }] });
  const V = [vch(0, 'Freight Charges-RCM', 'adukale pulses, stk snacks & sanketi bill no 623, KA51AH8582'), vch(1, 'Staff Welfare', 'snacks for staff meeting')];
  const rows = V.map((v, i) => ({ _vi: i, date: v.date, party: '', ledger: v.lines[0].led, taxable: 1000, igst: 0, cgst: 25, sgst: 25, in2B: true }));
  const L = { 'bank': { prim: 'bank accounts', head: null, party: false } };
  autoEvidence(V, L, { payment: 'Payment' }, rows);
  return { freight: rows[0].ev && rows[0].ev.narr ? rows[0].ev.narr.what : '', staff: rows[1].ev && rows[1].ev.narr ? rows[1].ev.narr.what : '' };
}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for F in FILES:
            tag = os.path.basename(F); pg = await b.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + F); await pg.wait_for_timeout(600)
            r = await pg.evaluate(JS)
            check(f'{tag}: freight narration naming the cargo raises no food question', r['freight'] == '', r)
            check(f'{tag}: the same words on an expense still do', 'food' in r['staff'], r)
            check(f'{tag}: no page errors', not errs, errs)
            await pg.close()
        await b.close()
    print('freight narration:', 'all passed' if not fails else f'{len(fails)} FAILED'); sys.exit(1 if fails else 0)
asyncio.run(main())
