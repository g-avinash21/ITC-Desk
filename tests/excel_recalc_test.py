# Excel export: what Excel shows on opening (the stored values) equals what its formulas give when recalculated, to
# the paisa. Before, the Working sheet's Total column summed the rounded heads (a paisa off the reversal on screen),
# Te was stored rounded, and ledgers whose names differ only by spaces were counted together by ITC Desk but apart by
# Excel's formulas. Recalculation is done with LibreOffice when it is installed. Made-up bills only.
import asyncio, os, sys, shutil, subprocess, tempfile
from playwright.async_api import async_playwright
import openpyxl
HTML = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
SETUP = {
 'month': """() => { $('FY').value = 2026; buildPeriodDropdown('September 2026'); $('meta_name').value = 'Xl Month'; $('meta_gstin').value = '29AABCU9603R1ZM';
   importedRows = [['Rent', 'C2', 0, 13725.07, 13725.07], ['Audit fee', 'C2', 0, 5421.55, 5421.55], ['Software', 'C2', 9013.13, 0, 0], ['Purchase @ 18%', 'T4', 1801.11, 9000.37, 9000.37], ['Car repairs', 'T3', 0, 333.33, 333.33], ['Packing', 'T2', 0, 77.77, 77.77]]
     .map(([l, b, i, c, s], k) => ({ date: '2026-09-' + String(3 + k).padStart(2, '0'), party: 'Party ' + k, ledger: l, taxable: (i + c + s) / 0.18, igst: i, cgst: c, sgst: s, in2B: true, bucket: b, how: 'file' }));
   $('imp_31a').value = 1234567.89; $('imp_31c').value = 345678.91; cgAssets = [{ name: 'Lathe', invDate: '2026-01-10', mode: 'common', switchDate: '2026-01-10', gst: 77777.77 }]; pushImportToCalculator(false); calcAll(); }""",
 'year': """() => { const B = ['C2', 'T4', 'T1', 'T2', 'T3', 'C2', 'T4', 'Tc'], N = ['Rent', 'rent ', ' Rent', 'Purchase @ 18%', 'Freight', 'Power', 'Repairs', 'Machine']; const rows = [];
   for (let k = 0; k < 240; k++) { const m = k % 12, mm = (m + 3) % 12 + 1, yy = m < 9 ? 2026 : 2027;
     rows.push({ date: `${yy}-${String(mm).padStart(2, '0')}-${String(1 + k % 28).padStart(2, '0')}`, party: 'Supplier ' + (k % 30), ledger: N[k % 8], taxable: Math.round((1000 + k * 7.37) * 100) / 100,
       igst: k % 3 ? 0 : Math.round((1000 + k) * 18) / 100, cgst: k % 3 ? Math.round((1000 + k * 1.11) * 9) / 100 : 0, sgst: k % 3 ? Math.round((1000 + k * 1.11) * 9) / 100 : 0, cess: k % 11 ? 0 : 12.34, in2B: k % 17 !== 0, bucket: B[k % 8], how: 'file' }); }
   $('FY').value = 2026; buildPeriodDropdown('Full Year FY 2026-27'); $('meta_period').value = 'Full Year FY 2026-27'; buildMonths(); $('meta_name').value = 'Xl Year'; $('meta_gstin').value = '29AABCU9603R1ZM';
   importedRows = rows; $('imp_31a').value = 9600000; $('imp_31c').value = 2400000; pushImportToCalculator(false);
   for (let i = 0; i < 12; i++) { $('m' + i + '_a').value = 800000 + i * 1000; $('m' + i + '_c').value = 200000 + i * 3000; $('m' + i + '_fl').value = 1000 * i; } $('D2on2').checked = true; calcAll(); }"""}
async def export(p, sc, path):
    b = await p.chromium.launch(); ctx = await b.new_context(accept_downloads=True); pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
    await pg.goto(HTML); await pg.wait_for_timeout(600)
    await pg.evaluate(SETUP[sc])
    rev = await pg.evaluate("Math.round(window._calc1.rev4B1 * 100) / 100")
    async with pg.expect_download() as dl:
        await pg.evaluate("exportExcel()")
    await (await dl.value).save_as(path); await b.close(); return rev, errs
def compare(src, tmp):
    out = os.path.join(tmp, 'lo'); prof = os.path.join(tmp, 'prof', 'user'); os.makedirs(prof, exist_ok=True)
    open(os.path.join(prof, 'registrymodifications.xcu'), 'w').write('<?xml version="1.0" encoding="UTF-8"?><oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item></oor:items>')
    subprocess.run(['soffice', '-env:UserInstallation=file://' + os.path.join(tmp, 'prof'), '--headless', '--convert-to', 'xlsx', '--outdir', out, src], capture_output=True, timeout=300)
    a = openpyxl.load_workbook(src, data_only=True); r = openpyxl.load_workbook(os.path.join(out, os.path.basename(src)), data_only=True); f = openpyxl.load_workbook(src)
    bad = []
    for ws in f.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith('='):
                    v1, v2 = a[ws.title][c.coordinate].value, r[ws.title][c.coordinate].value
                    try: same = abs(float(v1 or 0) - float(v2 or 0)) < 0.005
                    except (TypeError, ValueError): same = v1 == v2
                    if not same: bad.append((ws.title, c.coordinate, v1, v2))
    return bad
async def main():
    tmp = tempfile.mkdtemp(); ok = True
    async with async_playwright() as p:
        for sc in ['month', 'year']:
            path = os.path.join(tmp, sc + '.xlsx'); rev, errs = await export(p, sc, path)
            wb = openpyxl.load_workbook(path, data_only=True); ws = wb['Working']
            row = next(r for r in range(1, ws.max_row + 1) if str(ws.cell(r, 1).value or '').startswith('Reversal 4(B)(1)'))
            tot = ws.cell(row, 6).value
            bad = compare(path, tmp) if shutil.which('soffice') else None
            good = abs((tot or 0) - rev) < 0.001 and (bad is None or not bad) and not errs
            print(sc, '| screen', rev, '| Excel total', tot, '| recalc mismatches', 'not checked (no LibreOffice)' if bad is None else bad[:4], '| errors', errs[:2])
            ok = ok and good
    shutil.rmtree(tmp, ignore_errors=True)
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
