# A purchase bill with 5%, 18% and exempt lines: each tax ledger goes to the line at its own rate (CGST @ 2.5% to the 5%
# line, CGST @ 9% to the 18% line), the exempt line ("EXEPTED", misspelt) gets none, round off none. Before v1.0.31 the
# bill's total tax was shared by value over all lines. Figures shaped like a real bill; names made up.
import asyncio, os
from playwright.async_api import async_playwright
fails = []
def ok(c, m):
    if not c: fails.append(m); print('FAIL', m)
def ln(n, a): return f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{n}</LEDGERNAME><AMOUNT>{a}</AMOUNT></ALLLEDGERENTRIES.LIST>'
def vch(d, no, lines, party='Alpha Distributors'):
    return f'<VOUCHER VCHTYPE="Purchase"><DATE>{d}</DATE><VOUCHERTYPENAME>Purchase</VOUCHERTYPENAME><VOUCHERNUMBER>{no}</VOUCHERNUMBER><PARTYLEDGERNAME>{party}</PARTYLEDGERNAME><PARTYGSTIN>29AAAAA0000A1Z5</PARTYGSTIN><REFERENCE>INV{no}</REFERENCE>' + ''.join(lines) + '</VOUCHER>'
BILL = [ln('Gst PURCHASE@5%', -158431.47), ln('CGST@2.5%', -3960.79), ln('SGST@2.5%', -3960.79), ln('GST PURCHASE @ 18%', -16660.93), ln('CGST@9%', -1499.48), ln('SGST@9%', -1499.48), ln('Gst PURCHASE EXEPTED', -14116.12), ln('ROUND OFF', 0.06), ln('Alpha Distributors', 199189.00)]
IGST = [ln('Gst PURCHASE@5%', -10000), ln('GST PURCHASE @ 18%', -20000), ln('IGST@5%', -500), ln('IGST@18%', -3600), ln('Alpha Distributors', 34100)]
VCH = '<ENVELOPE><BODY><DATA><TALLYMESSAGE>' + vch('20261111', '30', BILL) + vch('20261112', '31', IGST) + '</TALLYMESSAGE></DATA></BODY></ENVELOPE>'
T = lambda n, h: f'<LEDGER NAME="{n}"><PARENT>Duties &amp; Taxes</PARENT><PRIMARYGROUP>Duties &amp; Taxes</PRIMARYGROUP><TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>{h}</GSTDUTYHEAD></LEDGER>'
P = lambda n: f'<LEDGER NAME="{n}"><PARENT>Purchase Accounts</PARENT><PRIMARYGROUP>Purchase Accounts</PRIMARYGROUP></LEDGER>'
LED = '<ENVELOPE><BODY><DATA><COLLECTION>' + ''.join([P('Gst PURCHASE@5%'), P('GST PURCHASE @ 18%'), P('Gst PURCHASE EXEPTED'),
    T('CGST@2.5%', 'CGST'), T('SGST@2.5%', 'SGST/UTGST'), T('CGST@9%', 'CGST'), T('SGST@9%', 'SGST/UTGST'), T('IGST@5%', 'IGST'), T('IGST@18%', 'IGST'),
    '<LEDGER NAME="ROUND OFF"><PARENT>Indirect Expenses</PARENT><PRIMARYGROUP>Indirect Expenses</PRIMARYGROUP></LEDGER>',
    '<LEDGER NAME="Alpha Distributors"><PARENT>Sundry Creditors</PARENT><PRIMARYGROUP>Sundry Creditors</PRIMARYGROUP></LEDGER>']) + '</COLLECTION></DATA></BODY></ENVELOPE>'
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
              const g = (vno, led) => importedRows.filter(x => String(x.vno) === vno && x.ledger === led).reduce((a, x) => ({ c: a.c + (x.cgst || 0), s: a.s + (x.sgst || 0), i: a.i + (x.igst || 0) }), { c: 0, s: 0, i: 0 });
              const tot = importedRows.reduce((a, x) => a + (x.cgst || 0) + (x.sgst || 0) + (x.igst || 0), 0);
              return { p5: g('30', 'Gst PURCHASE@5%'), p18: g('30', 'GST PURCHASE @ 18%'), ex: g('30', 'Gst PURCHASE EXEPTED'), ro: g('30', 'ROUND OFF'), i5: g('31', 'Gst PURCHASE@5%'), i18: g('31', 'GST PURCHASE @ 18%'), tot, notes: impNotes.join(' ') };
            }""", [VCH, LED])
            ok('err' not in r, f'{f}: run {r}')
            near = lambda a, b: abs(a - b) < 0.005
            ok(near(r['p5']['c'], 3960.79) and near(r['p5']['s'], 3960.79), f'{f}: 5% line gets CGST/SGST @ 2.5% {r["p5"]}')
            ok(near(r['p18']['c'], 1499.48) and near(r['p18']['s'], 1499.48), f'{f}: 18% line gets CGST/SGST @ 9% {r["p18"]}')
            ok(near(r['ex']['c'], 0) and near(r['ex']['s'], 0) and near(r['ro']['c'], 0), f'{f}: exempt and round off get none {r["ex"]} {r["ro"]}')
            ok(near(r['i5']['i'], 500) and near(r['i18']['i'], 3600), f'{f}: IGST matched by rate {r["i5"]} {r["i18"]}')
            ok(near(r['tot'], 2 * (3960.79 + 1499.48) + 4100), f'{f}: total credit unchanged {r["tot"]}')
            ok('shared by value' not in r['notes'], f'{f}: no by-value note')
            ok(not errs, f'{f}: page errors {errs}')
        await b.close()
    print('rate match: all passed' if not fails else f'rate match: {len(fails)} failed')
asyncio.run(main())

# The same bill dropped as a Tally XML file on the Review tab (no ledger masters): matched by the names' rates
async def drop():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(700)
            r = await pg.evaluate("""(VCH) => { importedRows = []; parseTallyXML(VCH, 'daybook.xml');
              const g = led => importedRows.filter(x => x.ledger === led && x.date && String(x.date).includes('11-11') || x.ledger === led).reduce((a, x) => ({ c: a.c + (x.cgst || 0), i: a.i + (x.igst || 0) }), { c: 0, i: 0 });
              return { p5: g('Gst PURCHASE@5%'), p18: g('GST PURCHASE @ 18%'), ex: g('Gst PURCHASE EXEPTED'), n: importedRows.length }; }""", VCH)
            near = lambda a, b: abs(a - b) < 0.005
            ok(near(r['p5']['c'], 3960.79) and near(r['p5']['i'], 500), f'{f} drop: 5% line {r}')
            ok(near(r['p18']['c'], 1499.48) and near(r['p18']['i'], 3600), f'{f} drop: 18% line {r}')
            ok(near(r['ex']['c'], 0), f'{f} drop: exempt none {r}')
            ok(not errs, f'{f} drop: page errors {errs}')
        await b.close()
    print('rate match (file drop): all passed' if not fails else f'rate match (file drop): {len(fails)} failed')
asyncio.run(drop())
