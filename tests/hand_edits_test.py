# Faults found while writing the handbook (v1.0.51), each pressed as a user would, on both files: hand edits never empty other
# months; new rows start empty and count only when typed; examples ask before replacing own work; a saved batch opens again (and
# carries no markup in); reasons keep their paise; the basis follows a choice made by hand; Clear leaves no marks; 40% bills.
import os, json, asyncio, tempfile
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); bad = []
def ok(c, m, got=''):
    print('ok  ' if c else 'FAIL', m, '' if c else got)
    if not c: bad.append(m)
BASE = """() => { clearAllSheets(); flowSetMode('manual'); $('FY').value = '2026'; buildPeriodDropdown('November 2026'); buildMonths(); $('meta_name').value = 'Sample Traders';
  importedRows = [{ date: '2026-11-05', party: 'Asha', ledger: 'Office Rent', taxable: 40000, igst: 0, cgst: 3600, sgst: 3600, in2B: true, bucket: 'C2', how: 'auto' }]; $('imp_31a').value = 600000; $('imp_31c').value = 400000; judgeBuckets(); renderImporterTable(); pushImportToCalculator(false, 'fresh'); }"""
M = "() => ['m3_T', 'm3_a', 'm3_Tc', 'm7_T', 'm7_a'].map(k => $(k).value).join()"
async def one(p, f):
    b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1440, 'height': 900}, accept_downloads=True); errs = []; asked = []; ans = {'v': True}
    pg.on('pageerror', lambda e: errs.append(str(e)))
    async def dlg(d): asked.append(d.message); await (d.accept() if ans['v'] else d.dismiss())
    pg.on('dialog', dlg); await pg.route('http**', lambda r: r.abort()); await pg.goto('file://' + os.path.join(ROOT, f)); await pg.wait_for_timeout(1000); ev = pg.evaluate; t = f[:6]
    async def press(tab, name): await ev(f'showTab({tab})'); await pg.locator(f'#p{tab} button:visible', has_text=name).first.click(); await pg.wait_for_timeout(150)
    # 1. typed figures of July, then edits on Review
    await ev(BASE); await ev('showTab(3)')
    for k, v in (('m3_T', '1234'), ('m3_a', '99999'), ('m3_Tc', '600')): await pg.fill('#' + k, v)
    was = await ev(M); await press(0, 'Add row'); ok(await ev(M) == was == '1234,99999,600,7200.00,600000.00', t + ' 1: Add row leaves every month alone', await ev(M))
    r = await ev("[importedRows[0], _calc1.T, _calc1.rev4B1, document.activeElement.closest('tr').rowIndex]"); ok(r[0]['date'] == '2026-11-01' and r[0]['taxable'] == 0 and r[1:] == [7200, 2880, 1], t + ' 9: the new bill is empty, in the open month, ready to type', r)
    C = '#impBody tr:first-child td:nth-child(%d) input'
    await pg.fill(C % 2, 'Demo Auditors'); await pg.fill(C % 3, 'Audit Fees'); await pg.fill(C % 4, '1000'); await pg.fill(C % 6, '90'); await pg.fill(C % 7, '90'); await pg.press(C % 7, 'Tab'); await pg.wait_for_timeout(200)
    ok(await ev('[_calc1.T, _calc1.rev4B1]') == [7380, 2952] and (await ev(M)).startswith('1234,99999,600,7380.00'), t + ' 9: it counts once typed', await ev(M))
    await pg.fill(C % 1, '05-07-2026'); await pg.press(C % 1, 'Tab'); await pg.wait_for_timeout(200); ok((await ev(M)).startswith('1234,99999,600,7200.00,600000.00'), t + ' 1: a bill dated in a month with typed figures does not empty or replace them', await ev(M))
    st = await ev('JSON.stringify(collectState())'); ok(await ev("s => { applyState(JSON.parse(s), true); setLedgerBucketByKey('audit fees', 'T4'); return $('m3_T').value; }", st) == '1234', t + ' 1: also after a backup is loaded')
    # 1. the whole year read, then one bucket changed
    r = await ev("""() => { clearAllSheets(); buildPeriodDropdown('Full Year FY 2026-27'); importedRows = [4, 5].map(m => ({ date: `2026-0${m}-05`, party: 'P' + m, ledger: 'Office Rent', taxable: 40000, igst: 0, cgst: 3600, sgst: 3600, in2B: true, bucket: 'C2', how: 'auto' })); impTurnoverAnnual = true; $('imp_31a').value = 600; $('imp_31c').value = 600; judgeBuckets(); renderImporterTable(); pushImportToCalculator(false, 'fresh');
      ['m0_a', 'm1_a', 'm0_c', 'm1_c'].forEach(k => $(k).value = 300); calcAll(); const a = _calc2.S.D1; setLedgerBucketByKey('office rent', 'T4'); const m = _calc2.S.D1; setLedgerBucketByKey('office rent', 'C2'); return [a, m, _calc2.S.D1, $('m0_a').value]; }"""); ok(r == [7200, 0, 7200, '300'], t + ' 1: a bucket change after a full year keeps the turnover of every month', r)
    # turnover typed on Review still goes to its month, and leaves with it
    await ev(BASE); await ev('showTab(0)'); await pg.fill('#imp_31a', '500000'); a = await ev("$('m7_a').value"); await pg.fill('#imp_31a', ''); await pg.fill('#imp_31c', ''); ok([a, await ev("$('m7_a').value + $('m7_c').value")] == ['500000.00', ''], t + ' 1: sales typed or emptied on Review still reach the month', a)
    # 9. assets and unpaid bills
    await ev("() => { clearAllSheets(); buildPeriodDropdown('November 2026'); }"); await press(2, 'Add asset'); await press(4, 'Add bill'); r = await ev("[cgAssets[0].gst, cgAssets[0].invDate, _calc1.Tm, getR37Totals().revTotal, $('r37Body').innerText.includes('Type the date and amounts')]"); ok(r == ['', '2026-11-01', 0, 0, True], t + ' 9: a new asset and a new unpaid bill count nothing', r)
    # 2. examples
    own = {0: "importedRows=[{date:'2026-11-05',party:'OWN',ledger:'Rent',taxable:100,igst:0,cgst:9,sgst:9,in2B:true,bucket:'C2',how:'auto'}];renderImporterTable()", 1: "$('T').value=500", 2: "cgAssets=[{name:'OWN',invDate:'2026-04-10',mode:'common',switchDate:'2026-04-10',gst:6000}];renderCG()", 3: "$('m2_a').value=5", 4: "r37Bills=[{party:'OWN',billNo:'1',invDate:'2026-01-01',gross:100,itc:10,paid180:0,statusOverride:'auto'}];renderR37Table()"}
    for tab, o in own.items():
        await ev("clearAllSheets(); flowSetMode('manual')"); asked.clear(); await press(tab, 'Load example'); await press(tab, 'Load example'); n0 = len(asked)
        await ev('clearAllSheets()'); await ev(f'() => {{ {o} }}'); ans['v'] = False; s0 = await ev('JSON.stringify([importedRows,cgAssets,r37Bills,$("T").value,$("m2_a").value])'); await press(tab, 'Load example'); ans['v'] = True
        ok(n0 == 0 and len(asked) == 1 and s0 == await ev('JSON.stringify([importedRows,cgAssets,r37Bills,$("T").value,$("m2_a").value])'), f'{t} 2: Load example on tab {tab} asks only over own work, and Cancel keeps it', [n0, asked])
    # 4 and 5
    await ev(BASE); r = await ev("""() => { importedRows.push({ date: '2026-11-06', party: 'Farm', ledger: 'Purchase Exempt', taxable: 12345.67, igst: 0, cgst: 0, sgst: 0, noTax: true, in2B: true, bucket: 'T4', how: 'auto' }, { date: '2026-11-07', party: 'Demo Motors', ledger: 'Car Repairs', taxable: 8000, igst: 0, cgst: 720, sgst: 720, in2B: true, bucket: 'T3', how: 'auto' }); judgeBuckets(); renderImporterTable();
      const L = () => [...document.querySelectorAll('#impLedgerSummary tr')].filter(x => /Car Repairs/.test(x.textContent)).map(x => x.querySelector('.lvl').textContent).join(), W = () => workingModel().ledgers.find(o => /Car/.test(o.name)).lvl; const a = [L(), W()]; setLedgerBucketByKey('car repairs', 'T3');
      return [[...document.querySelectorAll('.why1')].some(x => x.textContent.includes('12,345.67')), a, [L(), W()]]; }"""); ok(r == [True, ['Ask', 'ask'], ['Chosen', 'chosen']], t + ' 4, 5: the reason keeps the paise; the basis follows the hand choice', r)
    # 7
    await ev("() => { clearAllSheets(); cgAssets = [{ name: 'M', invDate: '2026-04-10', mode: 'common', switchDate: '2026-04-10', gst: 60000 }]; renderCG(); showTab(3); }"); await pg.fill('#m0_Tc', '500'); await press(3, 'Clear'); await pg.fill('#m0_a', '100'); await ev('calcAll()'); ok(await ev("$('m0_Tc').value") == '60000.00', t + ' 7: after Clear the Tc column fills again')
    # 8
    r = await ev("""() => { const L = { sales: { name: 'Sales', prim: 'sales accounts', head: null }, igst: { name: 'IGST', prim: 'duties & taxes', head: 'i' } }; window._autoItems = null; return [40, 28, 18].map(q => { const x = autoSalesSummary([{ type: 'Sales', date: '2026-11-05', no: '1', party: 'X', lines: [{ led: 'Sales', amt: 110000 }, { led: 'IGST', amt: 100 * q }, { led: 'X', amt: -1 }], inv: [{ item: 'Drink', amt: 10000, led: 'Sales' }, { item: 'Loose rice', amt: 100000, led: 'Sales' }] }], L, {}); return [x.a, x.c]; }); }"""); ok(r == [[10000, 100000]] * 3, t + ' 8: a mixed bill at 40%, 28% or 18% is split', r)
    # 3. batch: saved, opened again; a tampered one runs nothing
    await ev(BASE); await ev("() => { const s = collectState(); AUTO.results = [{ name: 'Sample Traders', port: 9000, gstin: '', vch: 5, T: 7200, rev: 2880, month: 'November 2026', at: '31-12-2026 10:00', checks: 0, notes: ['<b>Read</b> a & b'], state: s, autoState: s, books: { ok: true, ledgers: 3, vouchers: 5, bad: [] }, maths: { ok: true } }]; autoRenderResults(); }")
    async with pg.expect_download() as d: await ev('autoSaveBatch()')
    path = os.path.join(tempfile.mkdtemp(), 'batch.json'); await (await d.value).save_as(path); await ev('clearAllSheets()'); await pg.set_input_files('#importFile', path); await pg.wait_for_timeout(300); await ev('autoOpen(0)'); r = await ev("[_calc1.rev4B1, $('meta_name').value, $('m7_T').value, AUTO.results[0].notes[0]]"); ok(r == [2880, 'Sample Traders', '7200.00', '<b>Read</b> a & b'], t + ' 3: a saved batch opens again with the same working', r)
    j = json.load(open(path)); x = '<img src=x onerror="window.__x=1">'; R = j['results'][0]; R['name'] += x; R['notes'] += ['<b>a</b>' + x, x]; R['banner'] = ['alert', x]; R['T'] = x; R['books'].update(ledgers=x, way=x); R['state']['importedRows'][0].update(party='"' + x, cgst='1"' + x); R['state']['cgAssets'] = [dict(name=x, invDate='"' + x, mode='common', switchDate='', gst=x)]; R['chk'] = dict(at=x, file=x, before={}, after={}, headGap=0)
    json.dump(j, open(path, 'w')); await ev('clearAllSheets()'); await pg.set_input_files('#importFile', path); await pg.wait_for_timeout(300); await ev("() => { autoBooksShow(0); autoChkShow(0); autoOpen(0); showTab(2); }"); await pg.wait_for_timeout(300); ok(await ev("[window.__x, document.querySelectorAll('.wrap img').length]") == [None, 0], t + ' 3: markup in a batch file does nothing')
    await ev('clearAllSheets()'); json.dump({'kind': 'ITC Desk batch', 'results': []}, open(path, 'w')); await pg.set_input_files('#importFile', path); await pg.wait_for_timeout(200); ok('no company' in await ev("$('toastBox').textContent"), t + ' 3: an empty batch says so')
    # the last bill removed takes its credit with it; markup in the dates of a backup's assets does nothing
    await ev(BASE); await ev('showTab(0)'); await pg.locator('#impBody tr:first-child button').click(); await pg.wait_for_timeout(200); r = await ev("[_calc1.T, _calc1.rev4B1, $('m7_T').value, $('m7_a').value]"); ok(r == [0, 0, '', '600000.00'], t + ' removing the last bill clears its credit', r)
    json.dump({'meta_gstin': '', 'cgAssets': [dict(name='x', invDate='"><img src=x onerror="window.__x=1">', mode='common', switchDate='"><img src=x onerror="window.__x=1">', gst=1)]}, open(path, 'w')); await pg.set_input_files('#importFile', path); await pg.wait_for_timeout(400); ok(await ev('window.__x') is None, t + ' markup in a backup does nothing')
    # 6 and 10
    ok(await ev("!/assistant/i.test($('manual').textContent) && !/assistant/i.test($('privBadge').title)"), t + ' 6: Notes and the badge do not offer the assistant')
    r = await ev("() => { clearAllSheets(); buildPeriodDropdown('November 2026'); cgAssets = ['2025-06-16', '2025-10-16'].map(d => ({ name: 'A', invDate: d, mode: 'common', switchDate: d, gst: 6000 })); window._cgKeep = { cgfy_2025: '30', cgfy_2026: '34' }; renderCG(); return [...document.querySelectorAll('#cgCatch tbody tr')].map(x => x.cells[1].textContent.split(' ')[0]); }"); ok(r[:2] == ['10', '7'], t + ' 10: the catch-up counts months, not assets', r)
    ok(not errs, t + ': no page errors', errs); await b.close()
async def main():
    async with async_playwright() as p:
        for f in ('index.html', 'ITC_Desk_office.html'): await one(p, f)
    print('PASS' if not bad else f'FAIL ({len(bad)})'); raise SystemExit(1 if bad else 0)
asyncio.run(main())
