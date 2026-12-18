# A Receipt marked reverse charge reverses an earlier RCM payment (paid twice, cancelled, refunded).
# Tally's GSTR-3B shows it as a minus in Table 3.1(d) / 4(A)(3); ITC Desk must count it as a minus too.
# Made-up vouchers in the shape of a real month: three payments of 15,900 at 5% reversed by three Receipts
# the same day, then paid once more.
import asyncio, os, sys
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [os.path.join(ROOT, 'index.html'), os.path.join(ROOT, 'ITC_Desk_office.html')]
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  [{info}]'))
    if not ok: fails.append(name)

JS = """() => {
  const pay = (d, amt, type) => ({ type, cancelled: false, rcmAny: true, rcm: true, party: '', date: d, no: 'upi',
    lines: [ { led: 'Freight Charges', amt: type === 'Receipt' ? amt : -amt, rate: { i: 5, c: 2.5, s: 2.5 }, rcm: true },
             { led: 'Bank A/c', amt: type === 'Receipt' ? -amt : amt } ] });
  const V = [pay('2026-11-04', 9100, 'Payment'), pay('2026-11-28', 15900, 'Payment'), pay('2026-11-28', 15900, 'Payment'),
             pay('2026-11-28', 15900, 'Payment'), pay('2026-11-28', 15900, 'Receipt'), pay('2026-11-28', 15900, 'Receipt'),
             pay('2026-11-28', 15900, 'Receipt'), pay('2026-11-29', 15900, 'Payment')];
  V.forEach((v, i) => v._i = i);
  const L = { 'bank a/c': { head: null, party: false }, 'freight charges': { head: null, party: false } };
  const lc = pay('2026-11-30', 204, 'Payment'); lc.lines[0].led = 'Local Conveyance'; lc._i = 99; V.push(lc);
  const out = autoRcmRows(V, L, { payment: 'Payment', receipt: 'Receipt' }, '29AAAAA0000A1Z5');
  const sum = k => Math.round(out.rows.reduce((a, r) => a + (r[k] || 0), 0) * 100) / 100;
  return { n: out.rows.length, neg: out.rows.filter(r => r.taxable < 0).length, taxable: sum('taxable'), cgst: sum('cgst'), sgst: sum('sgst'),
           held: Math.round(out.held.reduce((a, h) => a + h.tax, 0) * 100) / 100, pax: (out.pax || []).map(x => x.led).join(',') };
}"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for F in FILES:
            tag = os.path.basename(F)
            pg = await b.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + F); await pg.wait_for_timeout(600)
            r = await pg.evaluate(JS)
            # 9,100 + 4 x 15,900 - 3 x 15,900 = 25,000 taxable; tax 5% = 1,250 (CGST 625 + SGST 625)
            check(f'{tag}: every voucher read, the 3 Receipts as minus', r['n'] == 8 and r['neg'] == 3, r)
            check(f'{tag}: Receipts cancel the payments (taxable 25,000)', r['taxable'] == 25000, r)
            check(f'{tag}: credit nets to 625 + 625, not 2,385 more', r['cgst'] == 625 and r['sgst'] == 625, r)
            check(f'{tag}: payments without party details net too', r['held'] == 1250, r)
            check(f'{tag}: local conveyance marked RCM is left out (no reverse charge on travel)', r['pax'] == 'Local Conveyance', r)
            check(f'{tag}: no page errors', not errs, errs)
            await pg.close()
        await b.close()
    print('rcm reversal:', 'all passed' if not fails else f'{len(fails)} FAILED')
    sys.exit(1 if fails else 0)

asyncio.run(main())
