# A round-off line on a purchase bill ("ROUND OF", "Round Off", "R/O", discount, short & excess) is not a supply: it gets
# no share of the bill's GST, which stays with the goods line (made-up data). Before, Auto spread the tax over it by value.
import asyncio, os
from playwright.async_api import async_playwright
fails = []
def ok(c, m):
    if not c: fails.append(m); print('FAIL', m)
VCH = '''<ENVELOPE><BODY><DATA><TALLYMESSAGE>
<VOUCHER VCHTYPE="Purchase"><DATE>20261104</DATE><VOUCHERTYPENAME>Purchase</VOUCHERTYPENAME><VOUCHERNUMBER>1</VOUCHERNUMBER><PARTYLEDGERNAME>Alpha Steels</PARTYLEDGERNAME><PARTYGSTIN>29AAAAA0000A1Z5</PARTYGSTIN><REFERENCE>47</REFERENCE>
<ALLLEDGERENTRIES.LIST><LEDGERNAME>Alpha Steels</LEDGERNAME><AMOUNT>38742.00</AMOUNT></ALLLEDGERENTRIES.LIST>
<ALLLEDGERENTRIES.LIST><LEDGERNAME>Gst Pur @ 18%</LEDGERNAME><AMOUNT>-32832.00</AMOUNT></ALLLEDGERENTRIES.LIST>
<ALLLEDGERENTRIES.LIST><LEDGERNAME>Cgst @ 9%</LEDGERNAME><AMOUNT>-2954.88</AMOUNT></ALLLEDGERENTRIES.LIST>
<ALLLEDGERENTRIES.LIST><LEDGERNAME>Sgst @ 9%</LEDGERNAME><AMOUNT>-2954.88</AMOUNT></ALLLEDGERENTRIES.LIST>
<ALLLEDGERENTRIES.LIST><LEDGERNAME>ROUND OF</LEDGERNAME><AMOUNT>-0.24</AMOUNT></ALLLEDGERENTRIES.LIST>
</VOUCHER></TALLYMESSAGE></DATA></BODY></ENVELOPE>'''
LED = '''<ENVELOPE><BODY><DATA><COLLECTION>
<LEDGER NAME="Alpha Steels"><PARENT>Sundry Creditors</PARENT><PRIMARYGROUP>Sundry Creditors</PRIMARYGROUP></LEDGER>
<LEDGER NAME="Gst Pur @ 18%"><PARENT>Purchase Accounts</PARENT><PRIMARYGROUP>Purchase Accounts</PRIMARYGROUP></LEDGER>
<LEDGER NAME="Cgst @ 9%"><PARENT>Duties &amp; Taxes</PARENT><PRIMARYGROUP>Duties &amp; Taxes</PRIMARYGROUP><TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>CGST</GSTDUTYHEAD></LEDGER>
<LEDGER NAME="Sgst @ 9%"><PARENT>Duties &amp; Taxes</PARENT><PRIMARYGROUP>Duties &amp; Taxes</PRIMARYGROUP><TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>SGST/UTGST</GSTDUTYHEAD></LEDGER>
<LEDGER NAME="ROUND OF"><PARENT>Indirect Expenses</PARENT><PRIMARYGROUP>Indirect Expenses</PRIMARYGROUP></LEDGER>
</COLLECTION></DATA></BODY></ENVELOPE>'''
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(700)
            r = await pg.evaluate("""async ([VCH, LED]) => {
              const P = s => new DOMParser().parseFromString(s, 'text/xml');
              window.tallyPing = async () => true; window.tallyFree = async () => {};
              window.tallyAsk = async (port, req, label) => { if (label === 'ledgers') return P(LED); if (label === 'voucher types') return P('<ENVELOPE/>'); throw new Error('n/a ' + label); };
              window.autoStockItems = async () => { throw new Error('no items'); };
              window.autoVouchers = async () => Array.from(P(VCH).getElementsByTagName('VOUCHER')).map(autoParseVch);
              AUTO.companies = [{ name: 'Test Co', port: 9000, sel: true }];
              $('FY').value = '2026'; buildPeriodDropdown('November 2026'); buildMonths();
              try { await autoRunOne(AUTO.companies[0], autoMonth()); } catch (e) { return { err: String(e) }; }
              const ro = importedRows.filter(x => /round/i.test(x.ledger)), gp = importedRows.filter(x => /Gst Pur/.test(x.ledger));
              const tax = rs => rs.reduce((a, x) => a + (x.cgst || 0) + (x.sgst || 0) + (x.igst || 0), 0);
              return { ro: tax(ro), gp: tax(gp), why: (ro[0] || {}).why || '' };
            }""", [VCH, LED])
            ok('err' not in r, f'{f}: run {r}')
            ok(abs(r.get('ro', 1)) < 0.005 and abs(r.get('gp', 0) - 5909.76) < 0.005, f'{f}: tax stays on the goods line {r}')
            ok('not a supply' in r.get('why', ''), f'{f}: round-off reason {r.get("why")}')
            ok(not errs, f'{f}: page errors {errs}')
        await b.close()
    print('round off: all passed' if not fails else f'round off: {len(fails)} failed')
asyncio.run(main())
