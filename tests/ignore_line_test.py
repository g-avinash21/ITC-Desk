# v1.0.29, made-up data only: "Ignore: not a supply" on the Review tab. A "Bank Charges" line that took a share of a
# purchase bill's GST is ignored: its share moves to the goods line of the same bill, T does not change, the reversal is
# worked out again; choosing another bucket restores the split exactly; the choice is remembered and applied again on a
# fresh read; a bill with no other line refuses; Excel, PDF and a backup round-trip keep it. Both editions. Exits 1 on failure.
import asyncio, os, sys, io
from playwright.async_api import async_playwright
import openpyxl, pypdf
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def ok(cond, what):
    if not cond: bad.append(what); print('FAIL', what)

def led(name, prim, extra=''):
    return f'<LEDGER NAME="{name}"><PARENT>{prim}</PARENT><PRIMARYGROUP>{prim}</PRIMARYGROUP>{extra}</LEDGER>'
LEDGERS = '<ENVELOPE><BODY><DATA><COLLECTION>' + ''.join([
    led('CGST Input', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>Central Tax</GSTDUTYHEAD>'),
    led('SGST Input', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>State Tax</GSTDUTYHEAD>'),
    led('CGST Output', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>Central Tax</GSTDUTYHEAD>'),
    led('SGST Output', 'Duties &amp; Taxes', '<TAXTYPE>GST</TAXTYPE><GSTDUTYHEAD>State Tax</GSTDUTYHEAD>'),
    led('Purchase 18%', 'Purchase Accounts'), led('Bank Charges', 'Indirect Expenses'),
    led('Sales 18%', 'Sales Accounts'), led('Sales Exempt', 'Sales Accounts'),
    led('Sample Supplier', 'Sundry Creditors'), led('Sample Bank Co', 'Sundry Creditors'), led('Sample Customer', 'Sundry Debtors')]) + '</COLLECTION></DATA></BODY></ENVELOPE>'
def line(name, amt):
    return f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{name}</LEDGERNAME><AMOUNT>{amt}</AMOUNT></ALLLEDGERENTRIES.LIST>'
def vch(date, typ, no, lines, party='', gstin='', ref=''):
    return f'<VOUCHER VCHTYPE="{typ}"><DATE>{date}</DATE><VOUCHERTYPENAME>{typ}</VOUCHERTYPENAME><VOUCHERNUMBER>{no}</VOUCHERNUMBER><REFERENCE>{ref}</REFERENCE><PARTYLEDGERNAME>{party}</PARTYLEDGERNAME><PARTYGSTIN>{gstin}</PARTYGSTIN>{"".join(lines)}</VOUCHER>'
VCH = ''.join([
    # goods 10,000 + bank charges 100, GST 1,818 on the bill: shared by value, so bank charges take 18.00
    vch('20250910', 'Purchase', '3', [line('Purchase 18%', -10000), line('Bank Charges', -100), line('CGST Input', -909), line('SGST Input', -909), line('Sample Supplier', 11918)], 'Sample Supplier', '29AAAAA1111A1Z1', 'INV-77'),
    # a bill with bank charges only
    vch('20250911', 'Purchase', '4', [line('Bank Charges', -500), line('CGST Input', -45), line('SGST Input', -45), line('Sample Bank Co', 590)], 'Sample Bank Co', '29CCCCC3333C1Z3', 'BC-5'),
    vch('20250912', 'Sales', '11', [line('Sample Customer', -118000), line('Sales 18%', 100000), line('CGST Output', 9000), line('SGST Output', 9000)], 'Sample Customer', '29BBBBB2222B1Z2'),
    vch('20250915', 'Sales', '12', [line('Sample Customer', -50000), line('Sales Exempt', 50000)], 'Sample Customer', '29BBBBB2222B1Z2')])

SETUP = """([LED, VCH]) => {
  const P = s => new DOMParser().parseFromString(s, 'text/xml');
  window.tallyPing = async () => true; window.tallyFree = async () => {}; window.autoWaitTally = async () => true;
  window.tallyAsk = async (port, req, label) => { if (label === 'ledgers') return P(LED); throw new Error('not here: ' + label); };
  window.autoVoucherTypes = async () => ({}); window.autoStockItems = async () => { throw new Error('no items'); };
  window.autoVouchers = async () => Array.from(P('<C>' + VCH + '</C>').getElementsByTagName('VOUCHER')).map(autoParseVch);
  window.autoRule37 = async () => ({ bills: [], notes: [] }); window.autoCapitalGoods = async () => ({ assets: [], notes: [] });
  AUTO.companies = [{ name: 'Made Up Traders', port: 9000, sel: true, gstin: '29AAAAA0000A1Z5' }];
  $('FY').value = '2025'; buildMonths(); buildPeriodDropdown('September 2025'); AUTO.periodOk = 'September 2025';
}"""
STATE = """() => { calcAll(); const c = window._calc1 || {}, r2 = x => Math.round((x || 0) * 100) / 100, tx = r => r2((r.igst || 0) + (r.cgst || 0) + (r.sgst || 0) + (r.cess || 0));
  const rows = importedRows.filter(r => /Purchase 18%|Bank Charges/.test(r.ledger)).map(r => ({ l: r.ledger, v: r.vno, b: r.bucket, t: tx(r), c: r.cgst, s: r.sgst, why: r.why || '' }));
  return { T: r2(c.T), C2: r2(c.C2), T4: r2(c.T4), rev: r2(c.rev4B1), rows,
    review: (Array.from(document.querySelectorAll('#impLedgerSummary tbody tr')).find(tr => /Bank Charges/.test(tr.innerText)) || {}).textContent || '',
    sel: (Array.from(document.querySelectorAll('#impLedgerSummary tbody tr')).find(tr => /Bank Charges/.test(tr.innerText)) || document).querySelector('select') ? Array.from(Array.from(document.querySelectorAll('#impLedgerSummary tbody tr')).find(tr => /Bank Charges/.test(tr.innerText)).querySelector('select').options).map(o => o.value + (o.selected ? '*' : '')) : [] }; }"""

async def edition(b, html):
    tag = os.path.basename(html)
    ctx = await b.new_context(accept_downloads=True, timezone_id='Asia/Kolkata'); pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
    await pg.goto('file://' + html); await pg.wait_for_timeout(600)
    await pg.evaluate(SETUP, [LEDGERS, VCH])
    await pg.evaluate("async () => { await autoRunSelected(); showTab(0); }")
    s0 = await pg.evaluate(STATE)
    row = lambda s, l, v: next((r for r in s['rows'] if r['l'] == l and r['v'] == v), {})
    ok(s0['T'] == 1908 and row(s0, 'Bank Charges', '3')['t'] == 18 and row(s0, 'Purchase 18%', '3')['t'] == 1800, f'{tag}: default split {s0["T"]} {s0["rows"]}')
    ok('IGN' in s0['sel'], f'{tag}: Ignore offered in the Review dropdown {s0["sel"]}')
    # Ignore Bank Charges, through the Review dropdown
    await pg.evaluate("""() => { const sel = Array.from(document.querySelectorAll('#impLedgerSummary tbody tr')).find(tr => /Bank Charges/.test(tr.innerText)).querySelector('select'); sel.value = 'IGN'; sel.dispatchEvent(new Event('change')); }""")
    await pg.wait_for_timeout(200)
    s1 = await pg.evaluate(STATE)
    ok(s1['T'] == s0['T'], f'{tag}: T unchanged {s0["T"]} -> {s1["T"]}')
    ok(row(s1, 'Bank Charges', '3')['t'] == 0 and row(s1, 'Bank Charges', '3')['b'] == 'IGN' and row(s1, 'Purchase 18%', '3')['t'] == 1818, f'{tag}: share moved to the goods line {s1["rows"]}')
    ok(row(s1, 'Purchase 18%', '3')['c'] == 909 and row(s1, 'Purchase 18%', '3')['s'] == 909, f'{tag}: moved head by head')
    ok('Ignored by you: not a supply; its GST share moved to the other lines of the bill (₹ 18.00)' in row(s1, 'Bank Charges', '3')['why'], f'{tag}: ignored reason')
    ok(row(s1, 'Bank Charges', '4')['t'] == 90 and row(s1, 'Bank Charges', '4')['b'] != 'IGN' and 'Only line on the bill: cannot be ignored' in row(s1, 'Bank Charges', '4')['why'], f'{tag}: single-line bill refuses {row(s1, "Bank Charges", "4")}')
    ok(abs((s1['C2'] - s0['C2']) + 18) < 0.006 and abs((s1['T4'] - s0['T4']) - 18) < 0.006 and s1['rev'] < s0['rev'], f'{tag}: reversal worked out again {s0["C2"], s1["C2"], s0["rev"], s1["rev"]}')
    ok('Ignored by you' in s1['review'], f'{tag}: Review shows the reason')
    # Excel and PDF show "Ignored"
    async with pg.expect_download() as d: await pg.evaluate("exportExcel()")
    x = await d.value; wb = openpyxl.load_workbook(io.BytesIO(open(await x.path(), 'rb').read()))
    bills = [[str(c.value or '') for c in r] for r in wb['Bills'].iter_rows()]
    ok(any('Bank Charges' in r and 'Ignored' in r for r in bills), f'{tag}: Excel Bills shows Ignored')
    leds = {str(r[0].value): str(r[3].value or '') for r in wb['Ledgers'].iter_rows(min_row=2)}
    ok('Ignored' in leds.get('Bank Charges', ''), f'{tag}: Excel Ledgers shows Ignored {leds.get("Bank Charges")}')
    async with pg.expect_download(timeout=180000) as d: await pg.evaluate("savePdfReport()")
    x = await d.value; txt = ' '.join((p_.extract_text() or '') for p_ in pypdf.PdfReader(await x.path()).pages)
    ok('Ignored' in txt, f'{tag}: PDF shows Ignored')
    # Backup round-trip
    s2 = await pg.evaluate("async () => { const sv = JSON.parse(JSON.stringify(collectState())); applyState(sv, true); await new Promise(r => setTimeout(r, 300)); pushImportToCalculator(false); renderImporterTable(); return 1; }")
    s2 = await pg.evaluate(STATE)
    ok(s2['T'] == s1['T'] and s2['rev'] == s1['rev'] and row(s2, 'Bank Charges', '3')['b'] == 'IGN' and row(s2, 'Purchase 18%', '3')['t'] == 1818, f'{tag}: backup round-trip {s2["T"], s2["rev"], s2["rows"]}')
    # Fresh read: the remembered choice applies again
    await pg.evaluate("async () => { await autoRunSelected(); showTab(0); }")
    s3 = await pg.evaluate(STATE)
    ok(s3['T'] == s1['T'] and s3['rev'] == s1['rev'] and row(s3, 'Bank Charges', '3')['b'] == 'IGN' and row(s3, 'Purchase 18%', '3')['t'] == 1818, f'{tag}: remembered on a fresh read {s3["rows"]}')
    # Undo: any other bucket restores the split exactly
    await pg.evaluate("""() => { const sel = Array.from(document.querySelectorAll('#impLedgerSummary tbody tr')).find(tr => /Bank Charges/.test(tr.innerText)).querySelector('select'); sel.value = 'C2'; sel.dispatchEvent(new Event('change')); }""")
    s4 = await pg.evaluate(STATE)
    ok(s4['T'] == s0['T'] and s4['C2'] == s0['C2'] and s4['rev'] == s0['rev'] and row(s4, 'Bank Charges', '3')['t'] == 18 and row(s4, 'Purchase 18%', '3')['t'] == 1800 and row(s4, 'Bank Charges', '4')['t'] == 90, f'{tag}: undo restores {s4["rows"]}')
    raw = await pg.evaluate("() => importedRows.filter(r => r.ledger === 'Purchase 18%').map(r => [r.cgst, r.sgst, !!r.ignAdd])")
    ok(raw == [[900, 900, False]], f'{tag}: exact originals {raw}')
    ok(not errs, f'{tag}: page errors {errs[:2]}')
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for h in ('index.html', 'ITC_Desk_office.html'): await edition(b, os.path.join(ROOT, h))
        await b.close()
    print('ignore line:', 'all passed' if not bad else f'{len(bad)} failed')
    sys.exit(1 if bad else 0)
asyncio.run(main())
