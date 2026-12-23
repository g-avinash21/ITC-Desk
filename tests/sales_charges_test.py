# Turnover from sales vouchers (Auto, monthly and full year):
#  1. freight / hamali billed on a sales bill through an expense or income ledger is left out of 3.1, as Tally's GSTR-3B
#     does, and reported in a note; it stays in when GST was charged on it
#  2. on a bill charging GST on part of the goods, the taxable part is the one group of items whose GST is a rate in force
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(500)
        r = await pg.evaluate("""() => {
          const L = { sales: { name: 'Sales', prim: 'sales accounts', head: null, party: false },
            cgst: { name: 'CGST', prim: 'duties & taxes', head: 'c', party: false }, sgst: { name: 'SGST', prim: 'duties & taxes', head: 's', party: false },
            'rmc @ 0.60%': { name: 'RMC @ 0.60%', prim: 'duties & taxes', head: null, party: false },
            freight: { name: 'Freight', prim: 'direct expenses', head: null, party: false },
            'packing charges': { name: 'Packing Charges', prim: 'indirect incomes', head: null, party: false },
            't.c.s 0.1%': { name: 'T.C.S 0.1%', prim: 'duties & taxes', head: null, party: false },
            cash: { name: 'Cash', prim: 'cash-in-hand', head: null, party: true }, ram: { name: 'Ram', prim: 'sundry debtors', head: null, party: true } };
          const base = { sales: 'Sales' };
          const V = (no, items, lines) => ({ type: 'Sales', no, date: '2022-04-05', party: 'Ram', cancelled: false, rcm: false,
            inv: items.map(([item, amt]) => ({ item, amt, tax: '' })), lines: lines.map(([led, amt]) => ({ led, amt })) });
          const vs = [
            V('1', [['Atta', 1000]], [['Ram', -1100], ['Sales', 1000], ['Freight', 100]]),                       // exempt bill + freight
            V('2', [['Sugar', 2000]], [['Ram', -2200], ['Sales', 2000], ['CGST', 50], ['SGST', 50], ['Freight', 100]]), // freight, no GST on it
            V('3', [['Oil', 1000]], [['Ram', -1260], ['Sales', 1000], ['Packing Charges', 200], ['CGST', 30], ['SGST', 30]]), // GST on packing too
            V('4', [['Sugar', 1000], ['Atta', 500], ['Maida', 700]], [['Ram', -2250], ['Sales', 2200], ['CGST', 25], ['SGST', 25]]), // Maida unknown: tax fits Sugar alone
            V('6', [['Sugar', 4000]], [['Ram', -4204], ['Sales', 4000], ['CGST', 100], ['SGST', 100], ['T.C.S 0.1%', 4]]), // TCS: not turnover
            V('5', [['Ragi', 600], ['Sooji', 250]], [['Ram', -880], ['Sales', 850], ['CGST', 15], ['SGST', 15]]), // 30 is 5% of 600 and 12% of 250: cannot tell
          ];
          const t = autoSalesSummary(vs, L, base);
          return { a: +t.a.toFixed(2), c: +t.c.toFixed(2), chg: +t.chg.total.toFixed(2), onEx: t.chg.onExempt, onTx: t.chg.onTaxed, unsure: t.unsure.map(x => x.no + ':' + x.item), notes: autoSalesNotes(t).length, tcs: t.tcs.total };
        }""")
        print(r)
        exp = {'tcs': 4, 'a': 2000 + 1200 + 1000 + 850 + 4000, 'c': 1000 + 500 + 700, 'chg': 200, 'onEx': 100, 'onTx': 100, 'unsure': ['5:Ragi', '5:Sooji'], 'notes': 4} # with the note on exempt sales found bill by bill
        bad = [k for k in exp if r[k] != exp[k]]
        print('FAIL ' + str(bad) if bad or errs else 'PASS', errs); await b.close()
asyncio.run(main())
