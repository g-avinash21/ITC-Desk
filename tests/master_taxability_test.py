# Item master taxability (with history) and the ledger setting "Include in assessable value" (APPROPRIATEFOR)
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(500)
        r = await pg.evaluate("""async () => {
          const xml = `<ENVELOPE><BODY><DATA><COLLECTION>
            <STOCKITEM NAME="Rice Sona (25kg)"><GSTDETAILS.LIST><APPLICABLEFROM>20170701</APPLICABLEFROM><TAXABILITY>Exempt</TAXABILITY></GSTDETAILS.LIST><GSTDETAILS.LIST><APPLICABLEFROM>20220718</APPLICABLEFROM><TAXABILITY>Taxable</TAXABILITY></GSTDETAILS.LIST></STOCKITEM>
            <STOCKITEM NAME="Sugar"><GSTDETAILS.LIST><APPLICABLEFROM>20170701</APPLICABLEFROM><TAXABILITY>Taxable</TAXABILITY></GSTDETAILS.LIST></STOCKITEM>
            <STOCKITEM NAME="Loose Dal"><GSTDETAILS.LIST><APPLICABLEFROM>20170701</APPLICABLEFROM><TAXABILITY>Exempt</TAXABILITY></GSTDETAILS.LIST></STOCKITEM>
            <STOCKITEM NAME="Group Item"></STOCKITEM></COLLECTION></DATA></BODY></ENVELOPE>`;
          window.tallyAsk = async () => new DOMParser().parseFromString(xml, 'text/xml');
          const IT = await autoStockItems({ port: 1, name: 'X' });
          const hist = [itemTaxOn(IT, 'Rice Sona (25kg)', '2022-07-10'), itemTaxOn(IT, 'Rice Sona (25kg)', '2022-08-01'), itemTaxOn(IT, 'Group Item', '2022-08-01')];
          const L = { sales: { name: 'Sales', prim: 'sales accounts' }, cgst: { name: 'CGST', prim: 'duties & taxes', head: 'c' }, sgst: { name: 'SGST', prim: 'duties & taxes', head: 's' },
            'packing gst': { name: 'Packing GST', prim: 'indirect incomes', approp: 'gst' }, 'cartage': { name: 'Cartage', prim: 'direct expenses', approp: 'not applicable' }, ram: { name: 'Ram', prim: 'sundry debtors', party: true } };
          const V = (no, date, items, lines) => ({ type: 'Sales', no, date, party: 'Ram', cancelled: false, rcm: false, inv: items.map(([item, amt]) => ({ item, amt, tax: '' })), lines: lines.map(([led, amt]) => ({ led, amt })) });
          // Bill 1, August: Rice now taxable, Dal exempt; GST 5% on 1,000 + 500 = 75. Sugar not on it. No other bill shows how Rice sells.
          // Bill 2: packing set to "include in assessable value", on an exempt bill: turnover (3.1(c)).
          // Bill 3: cartage set to "not applicable", though GST happens to fit with it: left out.
          const vs = [ V('1', '2022-08-01', [['Rice Sona (25kg)', 1000], ['Sugar', 500], ['Loose Dal', 2000]], [['Ram', -3575], ['Sales', 3500], ['CGST', 37.5], ['SGST', 37.5]]),
                       V('2', '2022-08-02', [['Loose Dal', 1000]], [['Ram', -1100], ['Sales', 1000], ['Packing GST', 100]]),
                       V('3', '2022-08-03', [['Sugar', 1000]], [['Ram', -1100], ['Sales', 1000], ['Cartage', 50], ['CGST', 25], ['SGST', 25]]) ];
          window._autoItems = IT;
          const t = autoSalesSummary(vs, L, { sales: 'Sales' });
          window._autoItems = null;
          const t0 = autoSalesSummary(vs, L, { sales: 'Sales' });
          return { count: IT.__count, hist, a: t.a, c: t.c, byMaster: t.byMaster, chg: t.chg.total, a0: t0.a, c0: t0.c, unsure0: t0.unsure.length };
        }""")
        print(r)
        ok = (r['count'] == {'n': 4, 'withTax': 3} and r['hist'] == ['Exempt', 'Taxable', ''] and r['a'] == 1500 + 1000 and r['c'] == 2000 + 1100
              and r['byMaster'] == 1 and r['chg'] == 50 and r['a0'] + r['c0'] == r['a'] + r['c'])
        print('PASS' if ok and not errs else 'FAIL', errs); await b.close()
asyncio.run(main())
