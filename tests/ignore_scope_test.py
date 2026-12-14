# "Ignore: not a supply" is never offered on purchase ledgers, reverse-charge lines or fixed assets (made-up rows).
import asyncio, os
from playwright.async_api import async_playwright
fails = []
def ok(c, m):
    if not c: fails.append(m); print('FAIL', m)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(600)
            r = await pg.evaluate("""() => { const t = o => ignorableRow(Object.assign({ bucket: 'C2', cgst: 1, sgst: 1 }, o));
              return { purch: t({ ledger: 'Gst Pur @ 18%' }), purch2: t({ ledger: 'Purchase Account' }), rcmFlag: t({ ledger: 'Freight', rcm: true }),
                rcmName: t({ ledger: 'Rent Paid - RCM' }), asset: t({ ledger: 'Machinery' }), bank: t({ ledger: 'Bank Charges' }), misc: t({ ledger: 'Misc Expenses' }) }; }""")
            ok(not r['purch'] and not r['purch2'], f'{f}: not on purchase ledgers {r}')
            ok(not r['rcmFlag'] and not r['rcmName'], f'{f}: not on reverse charge {r}')
            ok(not r['asset'], f'{f}: not on fixed assets {r}')
            ok(r['bank'] and r['misc'], f'{f}: offered on other expense lines {r}')
            ok(not errs, f'{f}: page errors {errs}')
        await b.close()
    print('ignore scope: all passed' if not fails else f'ignore scope: {len(fails)} failed')
asyncio.run(main())
