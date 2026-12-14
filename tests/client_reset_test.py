# Between clients nothing stays behind: "Clear all" and "Load backup" start from a clean page. Before, the previous
# client's GSTR-3B Table 4 (what Tally already reverses) stayed and cut the next client's journal, and "Reversed in the
# year", the same-PAN credit, the taxpayer type, Rule 37 bills and import notes carried over. A backup saved and loaded
# back gives the same figures and the same journal. Made-up figures only.
import asyncio, os, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""async () => {
          const out = {};
          const clientB = () => { $('meta_name').value = 'Client B'; $('meta_gstin').value = '29AABCU9603R1ZM'; $('headMode').checked = true; toggleHeadMode();
            ['T', 'T4'].forEach((p, k) => { $(p + '_c').value = k ? 5000 : 10000; $(p + '_s').value = k ? 5000 : 10000; }); syncFromHeads(); $('E').value = 200000; $('F').value = 1000000; calcAll(); };
          const journal = () => (window._tlVouchers || []).reduce((a, v) => a + v.total, 0);
          // Client A: its GSTR-3B says Tally already reverses 1,000; other figures typed on several tabs
          $('meta_name').value = 'Client A'; imp3B = { a: { i: 0, c: 50000, s: 50000, z: 0 }, b1: { i: 0, c: 500, s: 500, z: 0 } };
          impNotes = ['A note of client A']; impTurnoverMissing = true; window._proviso = { E: 1, F: 2, label: 'March 2026', file: 'a.xlsx', d1: '2026-03-01' };
          $('ann_filed').value = 4321; $('Tsp').value = 99; $('meta_cat').value = 'bank'; $('r37_cutoff').value = '2026-10-20'; loadR37BulkDemo();
          clearAllSheets();
          out.cleared = { imp3B: imp3B, notes: impNotes.length, miss: impTurnoverMissing, prov: window._proviso, ann: $('ann_filed').value, tsp: $('Tsp').value, cat: $('meta_cat').value, r37: r37Bills.length, cut: $('r37_cutoff').value, upto: $('UPTO').value, fy: $('FY').value };
          clientB(); out.afterClear = { rev: window._calc1.rev4B1, journal: journal() };
          // Load backup of client B while client A (with a Tally GSTR-3B) is on screen: A's figures must not stay
          const bk = JSON.parse(JSON.stringify(collectState()));
          delete bk.r37Bills; delete bk._imp3B; delete bk._impNotes; delete bk.Tsp; delete bk.ann_filed; // as an older backup would be
          imp3B = { a: { i: 0, c: 50000, s: 50000, z: 0 }, b1: { i: 0, c: 500, s: 500, z: 0 } }; impNotes = ['A note of client A']; loadR37BulkDemo(); $('Tsp').value = 99; $('ann_filed').value = 4321;
          applyState(bk, true);
          out.loaded = { rev: window._calc1.rev4B1, journal: journal(), r37: r37Bills.length, notes: impNotes.length, tsp: $('Tsp').value, ann: $('ann_filed').value };
          // Round trip: a working with Tally's own reversal, a borrowed E and F and the full year, saved and loaded back
          clearAllSheets(); loadSep2026TallyDemo(); loadCGExample(); loadR37BulkDemo(); ex2();
          imp3B = { a: { i: 0, c: 1, s: 1, z: 0 }, b1: { i: 0, c: 700, s: 700, z: 0 } };
          window._proviso = { E: 30, F: 100, label: 'March 2026', file: 'x.xlsx', d1: '2026-03-01' }; $('m0_a').value = ''; $('m0_b').value = ''; $('m0_c').value = ''; $('m0_e').value = '';
          calcAll();
          const snap = () => { calcAll(); const c = window._calc1, m = window._calc2; return JSON.stringify({ rev: c.rev4B1, heads: c.headRows.map(h => h.rev4b1_h), j: (window._tlVouchers || []).map(v => [v.total, v.lines.map(l => l.amt)]), RQ: m.S.RQ, tu: m.tu, IN: m.S.IN, m0: m.rows.find(x => x.i === 0), r37: getR37Totals(), cg: calcCGMetrics().sumTmPeriod }); };
          const before = snap(), text = JSON.stringify(collectState());
          clearAllSheets(); applyState(JSON.parse(text), true);
          out.roundTrip = { same: snap() === before, borrowed: (window._calc2.rows.find(x => x.i === 0) || {}).borrowed };
          out.text = text; out.before = before;
          // Load backup refuses a file that is not a backup, and can load the same file twice
          const file = (name, body) => new File([body], name, { type: 'application/json' });
          const pick = async f => { const inp = $('importFile'); const dt = new DataTransfer(); dt.items.add(f); inp.files = dt.files; inp.dispatchEvent(new Event('change')); await new Promise(r => setTimeout(r, 300)); return inp.value; };
          const name0 = $('meta_name').value; let said = ''; const n0 = window.notify; window.notify = m => { said = m; };
          await pick(file('gstr2b.json', JSON.stringify({ data: { docdata: { b2b: [] } } })));
          out.notBackup = { said, kept: $('meta_name').value === name0 };
          const v1 = await pick(file('b.json', text)); out.sameTwice = v1 === '';
          window.notify = n0;
          return out;
        }""")
        # the same backup opened in a fresh window (a new day): identical figures and journal
        pg2 = await b.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        await pg2.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg2.wait_for_timeout(600)
        fresh = await pg2.evaluate("""(text) => { applyState(JSON.parse(text), true); calcAll(); const c = window._calc1, m = window._calc2;
          return JSON.stringify({ rev: c.rev4B1, heads: c.headRows.map(h => h.rev4b1_h), j: (window._tlVouchers || []).map(v => [v.total, v.lines.map(l => l.amt)]), RQ: m.S.RQ, tu: m.tu, IN: m.S.IN, m0: m.rows.find(x => x.i === 0), r37: getR37Totals(), cg: calcCGMetrics().sumTmPeriod }); }""", r['text'])
        r['freshWindow'] = fresh == r['before']; del r['text']; del r['before']
        c, a, l, t = r['cleared'], r['afterClear'], r['loaded'], r['roundTrip']
        ok = (c['imp3B'] is None and c['notes'] == 0 and not c['miss'] and c['prov'] is None and c['ann'] == '' and c['tsp'] == '' and c['cat'] == 'regular'
              and c['r37'] == 0 and c['cut'] == '' and c['fy'] == '2026' and a['rev'] == 2000 and abs(a['journal'] - 2000) < 0.005
              and l['rev'] == 2000 and abs(l['journal'] - 2000) < 0.005 and l['r37'] == 0 and l['notes'] == 0 and l['tsp'] == '' and l['ann'] == ''
              and t['same'] and r['freshWindow'] and t['borrowed'] is not None and 'not an ITC Desk backup' in r['notBackup']['said'] and r['notBackup']['kept'] and r['sameTwice'] and not errs)
        print(json.dumps(r)[:900], '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
