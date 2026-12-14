# The reversal journal carries <GSTITCDOCUMENTTYPE>Goods</GSTITCDOCUMENTTYPE> at voucher level. TallyPrime 6.2 puts a
# Reversal of Input Tax Credit journal without it in GSTR-3B Uncertain Transactions until the user accepts it as Goods
# or Services; the accepted voucher, exported from Tally, carries exactly this tag (made-up data here).
import asyncio, os, re
from playwright.async_api import async_playwright
fails = []
def ok(c, m):
    if not c: fails.append(m); print('FAIL', m)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(700)
            x = await pg.evaluate("""() => {
              const ctx = { gstin: '29AAAAA0000A1Z5', ymd: '20261130', state: 'Karnataka', reg: 'Karnataka Registration', narr: { r42: 'n' } };
              return tallyVchXml({ comp: 'r42', add: 'Exempt and Non-Business Supplies - Rule 42(1)(m)', drName: 'GST ITC Reversal Expense - Rule 42 & 43', total: 5.12,
                lines: [{ name: 'CGST @ 9%', amt: 2.56, ledRate: 9, taxable: 28.44 }, { name: 'SGST @ 9%', amt: 2.56, ledRate: 9, taxable: 28.44 }] }, ctx, '[ITC Desk] test');
            }""")
            ok(x.count('<GSTITCDOCUMENTTYPE>Goods</GSTITCDOCUMENTTYPE>') == 1, f'{f}: voucher carries GSTITCDOCUMENTTYPE Goods once')
            ok(re.search(r'<VOUCHER [^>]*>(?:(?!ALLLEDGERENTRIES).)*<GSTITCDOCUMENTTYPE>', x, re.S) is not None, f'{f}: at voucher level, before the ledger lines')
            ok(not errs, f'{f}: page errors {errs}')
        await b.close()
    print('itc document type: all passed' if not fails else f'itc document type: {len(fails)} failed')
asyncio.run(main())
