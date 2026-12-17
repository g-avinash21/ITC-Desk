# v1.0.27, made-up data only: (A) dated GST entries of a ledger read from Tally, with a fallback for older Tally;
# (B) reverse-charge sanity warning (not for rent);
# (D) the split line under the 4(B)(1) figure and the "no exempt sales" line, in the page, Excel and PDF.
# Both editions are checked. Exits 1 on any failure.
import asyncio, os, sys, io, json
from playwright.async_api import async_playwright
import openpyxl, pypdf
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def ok(cond, what):
    if not cond: bad.append(what); print('FAIL', what)

def gd(f, inel='', src='Specify Details Here'):
    return f'<GSTDETAILS.LIST><APPLICABLEFROM>{f}</APPLICABLEFROM><TAXABILITY>Taxable</TAXABILITY><SRCOFGSTDETAILS>{src}</SRCOFGSTDETAILS><ISREVERSECHARGEAPPLICABLE>Yes</ISREVERSECHARGEAPPLICABLE><GSTINELIGIBLEITC>{inel}</GSTINELIGIBLEITC></GSTDETAILS.LIST>'
def led(name, prim, extra=''):
    return f'<LEDGER NAME="{name}"><PARENT>{prim}</PARENT><PRIMARYGROUP>{prim}</PRIMARYGROUP>{extra}</LEDGER>'
LEDGERS = '<ENVELOPE><BODY><DATA><COLLECTION>' + ''.join([
    led('Cash', 'Cash-in-Hand'), led('Sample Bank', 'Bank Accounts'),
    led('CGST Input', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>Central Tax</GSTDUTYHEAD>'),
    led('SGST Input', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>State Tax</GSTDUTYHEAD>'),
    led('CGST Output', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>Central Tax</GSTDUTYHEAD>'),
    led('SGST Output', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>State Tax</GSTDUTYHEAD>'),
    led('Loading Charges (RCM)', 'Direct Expenses', gd('20250401') + gd('20250701', 'Yes')),
    led('Shop Rent RCM', 'Indirect Expenses', gd('20240401') + gd('20241130', 'Yes', 'As per Company/Group') + gd('20250228')),
    led('Office Expenses', 'Indirect Expenses'),
    led('Sales 18%', 'Sales Accounts', gd('20170701', 'Yes') + gd('20200401')),
    led('Sales Exempt', 'Sales Accounts'),
    led('Sample Supplier', 'Sundry Creditors'), led('Sample Customer', 'Sundry Debtors')]) + '</COLLECTION></DATA></BODY></ENVELOPE>'

def line(name, amt, rcm='', inel='', rate=0):
    rd = ''.join(f'<RATEDETAILS.LIST><GSTRATEDUTYHEAD>{h}</GSTRATEDUTYHEAD><GSTRATE>{r}</GSTRATE></RATEDETAILS.LIST>' for h, r in (('CGST', rate / 2), ('SGST/UTGST', rate / 2), ('IGST', rate))) if rate else ''
    return f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{name}</LEDGERNAME><AMOUNT>{amt}</AMOUNT><GSTOVRDNISREVCHARGEAPPL>{rcm}</GSTOVRDNISREVCHARGEAPPL><GSTOVRDNINELIGIBLEITC>{inel}</GSTOVRDNINELIGIBLEITC>{rd}</ALLLEDGERENTRIES.LIST>'
def vch(date, typ, no, lines, party='', gstin=''):
    return f'<VOUCHER VCHTYPE="{typ}"><DATE>{date}</DATE><VOUCHERTYPENAME>{typ}</VOUCHERTYPENAME><VOUCHERNUMBER>{no}</VOUCHERNUMBER><PARTYLEDGERNAME>{party}</PARTYLEDGERNAME><PARTYGSTIN>{gstin}</PARTYGSTIN>{"".join(lines)}</VOUCHER>'
BASE = [
    vch('20250920', 'Payment', '7', [line('Loading Charges (RCM)', -50000, 'Applicable', 'Applicable', 18), line('Cash', 50000)]),
    vch('20250921', 'Payment', '8', [line('Shop Rent RCM', -20000, 'Applicable', 'Not Applicable', 18), line('Sample Bank', 20000)]),
    vch('20250910', 'Purchase', '3', [line('Office Expenses', -10000), line('CGST Input', -900), line('SGST Input', -900), line('Sample Supplier', 11800)], 'Sample Supplier', '29AAAAA1111A1Z1'),
    vch('20250912', 'Sales', '11', [line('Sample Customer', -118000), line('Sales 18%', 100000), line('CGST Output', 9000), line('SGST Output', 9000)], 'Sample Customer', '29BBBBB2222B1Z2'),
]
EXEMPT = vch('20250915', 'Sales', '12', [line('Sample Customer', -50000), line('Sales Exempt', 50000)], 'Sample Customer', '29BBBBB2222B1Z2')

RUN = """async ([LED, VCH, oldTally]) => {
  const P = s => new DOMParser().parseFromString(s, 'text/xml'); const reqs = [];
  window.tallyPing = async () => true; window.tallyFree = async () => {}; window.autoWaitTally = async () => true;
  window.tallyAsk = async (port, req, label) => { reqs.push(label + (/GSTDetails/.test(req) ? '+gst' : ''));
    if (label === 'ledgers') { if (oldTally && /GSTDetails/.test(req)) throw new Error('Tally: Could not find description'); return P(oldTally ? LED.replace(/<GSTDETAILS\\.LIST>.*?<\\/GSTDETAILS\\.LIST>/g, '') : LED); }
    throw new Error('not here: ' + label); };
  window.autoVoucherTypes = async () => ({}); window.autoStockItems = async () => { throw new Error('no items'); };
  window.autoVouchers = async () => Array.from(P('<C>' + VCH + '</C>').getElementsByTagName('VOUCHER')).map(autoParseVch);
  window.autoRule37 = async () => ({ bills: [], notes: [] }); window.autoCapitalGoods = async () => ({ assets: [], notes: [] });
  AUTO.companies = [{ name: 'Made Up Traders', port: 9000, sel: true, gstin: '29AAAAA0000A1Z5' }];
  $('FY').value = '2025'; buildMonths(); buildPeriodDropdown('September 2025'); AUTO.periodOk = 'September 2025';
  await autoRunSelected(); showTab(0);
  const c = window._calc1 || {}, r2 = x => Math.round((x || 0) * 100) / 100;
  const rows = Array.from(document.querySelectorAll('#impLedgerSummary tbody tr')).map(tr => tr.textContent.replace(/\\s+/g, ' '));
  return { reqs, T: r2(c.T), T3: r2(c.T3), E: r2(c.E), rev: r2(c.rev4B1), split: ($('revSplit') || {}).innerText || '', e0: ($('revE0') || {}).innerText || '',
    rows, notes: impNotes.filter(n => /Tally setup/.test(n)).join(' ').replace(/<[^>]+>/g, '') };
}"""

async def edition(b, html):
    tag = os.path.basename(html)
    async def page():
        ctx = await b.new_context(accept_downloads=True, timezone_id='Asia/Kolkata'); pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + html); await pg.wait_for_timeout(600)
        return ctx, pg, errs
    rowOf = lambda rows, s: next((t for t in rows if s in t), '')

    # 1. TallyPrime with dated entries
    ctx, pg, errs = await page()
    r = await pg.evaluate(RUN, [LEDGERS, ''.join(BASE), False])
    ok(r['reqs'].count('ledgers+gst') == 1 and 'ledgers' not in r['reqs'], f'{tag}: one ledger request with GST details {r["reqs"]}')
    ok((r['T'], r['T3'], r['E'], r['rev']) == (14400, 9000, 0, 9000), f'{tag}: figures by default {r["T"], r["T3"], r["E"], r["rev"]}')
    lr = rowOf(r['rows'], 'Loading Charges (RCM)'); rr = rowOf(r['rows'], 'Shop Rent RCM')
    ok('Loading Charges (RCM): eligible from 01-04-2025; marked Ineligible ITC from 01-07-2025. Bills from 01-07-2025 are reversed by Tally in 4(B)(1).' in lr, f'{tag}: dated note on Review row')
    ok('in Tally, alter the ledger, open More Details and open GST Rate & Related Details (History); on the row dated 01-07-2025, set Eligible for Input Tax Credit to Yes; Ctrl+A to save. Bills already saved keep the mark they were saved with' in lr, f'{tag}: fix steps')
    ok('Count as eligible' not in lr and 'Count as eligible' not in r['notes'], f'{tag}: no Count as eligible on a non-trading ledger (v1.0.26 behaviour)')
    ok('section 9(3) (Notification 13/2017-CT(R)) or section 9(4)' in lr and 'Schedule III, para 1' in lr, f'{tag}: RCM warning on labour ledger')
    ok(lr.count('Check that this service is notified') == 1, f'{tag}: RCM warning once')
    ok('Tally setup' not in rr and 'comes from the company or group' not in rr, f'{tag}: no note for an old change that does not touch this period (v1.0.29)')
    ok('Check that this service is notified' not in rr, f'{tag}: no RCM warning for rent')
    ok(not rowOf(r['rows'], 'Office Expenses') or 'Tally setup' not in rowOf(r['rows'], 'Office Expenses'), f'{tag}: no note on a ledger without history')
    ok('Sales 18%' not in r['notes'], f'{tag}: sales ledger history ignored')
    ok('Loading Charges (RCM): eligible from 01-04-2025' in r['notes'] and 'Loading Charges (RCM): reverse charge. Check that' in r['notes'], f'{tag}: Tally setup note')
    ok('Rule 42/43 (exempt share): ₹ 0.00 · Blocked or non-business (T1 + T3): ₹ 9,000.00, of which marked Ineligible in Tally (Tally reverses it itself, no journal): ₹ 9,000.00' in r['split'], f'{tag}: split line {r["split"]}')
    ok('No exempt or non-GST sales this period, so nothing is reversed under Rule 42 or Rule 43 (Rule 42(1)(i), Rule 43(1)(g))' in r['e0'] and 'Here it is ₹ 9,000.00, which is unusual' in r['e0'] and 'marked Ineligible ITC in Tally' in r['e0'], f'{tag}: E=0 line')
    # Excel: Working split line, Ledgers Check text
    async with pg.expect_download() as d: await pg.evaluate("exportExcel()")
    x = await d.value; wb = openpyxl.load_workbook(io.BytesIO(open(await x.path(), 'rb').read()))
    w = ' '.join(str(c.value) for row in wb['Working'].iter_rows(max_row=14) for c in row if c.value)
    ok('Rule 42/43 (exempt share): ₹ 0.00' in w and 'Rule 43(1)(g)' in w, f'{tag}: Excel Working split line')
    chk = {str(row[0].value): str(row[4].value or '') for row in wb['Ledgers'].iter_rows(min_row=2)}
    ok(chk.get('Loading Charges (RCM)', '').startswith('Check: Loading Charges (RCM): eligible from 01-04-2025') and 'section 9(3)' in chk.get('Loading Charges (RCM)', ''), f'{tag}: Excel Ledgers Check text')
    ok('section 9(3)' not in chk.get('Shop Rent RCM', ''), f'{tag}: Excel no RCM warning for rent')
    # PDF
    async with pg.expect_download(timeout=180000) as d: await pg.evaluate("savePdfReport()")
    x = await d.value; txt = ' '.join((pg_.extract_text() or '') for pg_ in pypdf.PdfReader(await x.path()).pages).replace('\n', ' ')
    ok('Rule 42/43 (exempt share)' in txt and 'Rule 43(1)(g)' in txt, f'{tag}: PDF split line')
    ok('marked Ineligible ITC from 01-07-2025' in txt and 'Notification 13/2017-CT(R)' in txt, f'{tag}: PDF Tally setup')
    ok(not errs, f'{tag}: page errors {errs[:2]}')
    await ctx.close()

    # 2. Older Tally: the GST-details request refused, plain request used, figures the same, no dated note
    ctx, pg, errs = await page()
    r = await pg.evaluate(RUN, [LEDGERS, ''.join(BASE), True])
    ok(r['reqs'][:2] == ['ledgers+gst', 'ledgers'], f'{tag}: fallback request {r["reqs"]}')
    ok((r['T'], r['T3'], r['rev']) == (14400, 9000, 9000), f'{tag}: fallback figures')
    ok('eligible from' not in ' '.join(r['rows']) and 'eligible from' not in r['notes'], f'{tag}: no dated note without entries')
    ok('Check that this service is notified' in rowOf(r['rows'], 'Loading Charges (RCM)'), f'{tag}: RCM warning still shown')
    ok(not errs, f'{tag}: page errors (fallback) {errs[:2]}')
    await ctx.close()

    # 3. With exempt sales: Rule 42 share above nil, no "no exempt sales" line
    ctx, pg, errs = await page()
    r = await pg.evaluate(RUN, [LEDGERS, ''.join(BASE + [EXEMPT]), False])
    ok(r['E'] == 50000 and r['rev'] > 9000, f'{tag}: exempt sales give a Rule 42 share {r["E"], r["rev"]}')
    ok(r['split'].startswith('Rule 42/43 (exempt share): ₹ ') and 'Rule 42/43 (exempt share): ₹ 0.00' not in r['split'] and not r['e0'], f'{tag}: split with E>0 {r["split"]} / {r["e0"]}')
    ok(not errs, f'{tag}: page errors (exempt) {errs[:2]}')
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for h in ('index.html', 'ITC_Desk_office.html'): await edition(b, os.path.join(ROOT, h))
        await b.close()
    print('setup notes:', 'all passed' if not bad else f'{len(bad)} failed')
    sys.exit(1 if bad else 0)
asyncio.run(main())
