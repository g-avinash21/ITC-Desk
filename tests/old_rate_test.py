# GST 2.0 (Notification 9/2025-CT(R), from 22-09-2025): a purchase or sales ledger still at 12% or 28% on a voucher dated on
# or after 22-09-2025 is flagged in the Tally setup notes; the same rate before that day, and 18% after it, are not (made-up data).
import asyncio, os
from playwright.async_api import async_playwright
fails = []
def ok(c, m):
    if not c: fails.append(m); print('FAIL', m)
def ln(n, a): return f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{n}</LEDGERNAME><AMOUNT>{a}</AMOUNT></ALLLEDGERENTRIES.LIST>'
def vch(d, t, no, lines, party, gstin=''):
    return f'<VOUCHER VCHTYPE="{t}"><DATE>{d}</DATE><VOUCHERTYPENAME>{t}</VOUCHERTYPENAME><VOUCHERNUMBER>{no}</VOUCHERNUMBER><PARTYLEDGERNAME>{party}</PARTYLEDGERNAME><PARTYGSTIN>{gstin}</PARTYGSTIN><REFERENCE>{no}</REFERENCE>' + ''.join(lines) + '</VOUCHER>'
def V(month):
    return '<ENVELOPE><BODY><DATA><TALLYMESSAGE>' + ''.join([
      vch(f'2025{month}05', 'Purchase', '1', [ln('Alpha Traders', 11200), ln('Purchase @ 12%', -10000), ln('Cgst @ 6%', -600), ln('Sgst @ 6%', -600)], 'Alpha Traders', '29AAAAA0000A1Z5'),
      vch(f'2025{month}06', 'Purchase', '2', [ln('Alpha Traders', 11800), ln('Purchase @ 18%', -10000), ln('Cgst @ 9%', -900), ln('Sgst @ 9%', -900)], 'Alpha Traders', '29AAAAA0000A1Z5'),
      vch(f'2025{month}07', 'Sales', '3', [ln('Beta Stores', -5600), ln('Gst Sales @ 12%', 5000), ln('Cgst @ 6%', 300), ln('Sgst @ 6%', 300)], 'Beta Stores', '29BBBBB1111B1Z5'),
    ]) + '</TALLYMESSAGE></DATA></BODY></ENVELOPE>'
LED = '<ENVELOPE><BODY><DATA><COLLECTION>' + ''.join(f'<LEDGER NAME="{n}"><PARENT>{p}</PARENT><PRIMARYGROUP>{p}</PRIMARYGROUP>{x}</LEDGER>' for n, p, x in [
    ('Alpha Traders', 'Sundry Creditors', ''), ('Beta Stores', 'Sundry Debtors', ''),
    ('Purchase @ 12%', 'Purchase Accounts', ''), ('Purchase @ 18%', 'Purchase Accounts', ''), ('Gst Sales @ 12%', 'Sales Accounts', ''),
    ('Cgst @ 6%', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>CGST</GSTDUTYHEAD>'), ('Sgst @ 6%', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>SGST/UTGST</GSTDUTYHEAD>'),
    ('Cgst @ 9%', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>CGST</GSTDUTYHEAD>'), ('Sgst @ 9%', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>SGST/UTGST</GSTDUTYHEAD>')]) + '</COLLECTION></DATA></BODY></ENVELOPE>'
async def run(pg, period, xml):
    return await pg.evaluate("""async ([VCH, LED, period]) => {
      const P = s => new DOMParser().parseFromString(s, 'text/xml');
      window.tallyPing = async () => true; window.tallyFree = async () => {};
      window.tallyAsk = async (port, req, label) => { if (label === 'ledgers') return P(LED); if (label === 'voucher types') return P('<ENVELOPE/>'); throw new Error('n/a ' + label); };
      window.autoStockItems = async () => { throw new Error('no items'); };
      window.autoVouchers = async () => Array.from(P(VCH).getElementsByTagName('VOUCHER')).map(autoParseVch);
      AUTO.companies = [{ name: 'Test Co', port: 9000, sel: true }];
      $('FY').value = '2025'; buildPeriodDropdown(period); buildMonths();
      try { await autoRunOne(AUTO.companies[0], autoMonth()); } catch (e) { return { err: String(e) }; }
      return { notes: (window._autoInject ? window._autoInject.notes : impNotes).join(' || ') };
    }""", [xml, LED, period])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(700)
            r = await run(pg, 'November 2025', V('11'))
            n = r.get('notes', '')
            ok('err' not in r, f'{f}: run {r}')
            ok('12% or 28% GST after 21-09-2025' in n and 'Purchase @ 12% at 12%' in n and 'Gst Sales @ 12% at 12% (1 sales voucher' in n, f'{f}: flags 12% ledgers in November 2025')
            ok('Purchase @ 18%' not in n.split('12% or 28% GST after 21-09-2025')[-1].split('||')[0], f'{f}: 18% not flagged')
            ok('Notification 9/2025-CT(R)' in n, f'{f}: cites the notification')
            r = await run(pg, 'August 2025', V('08'))
            ok('12% or 28% GST after' not in r.get('notes', ''), f'{f}: not flagged before 22-09-2025')
            ok(not errs, f'{f}: page errors {errs}')
        await b.close()
    print('old rate: all passed' if not fails else f'old rate: {len(fails)} failed')
asyncio.run(main())
