import asyncio, json, re, sys
from playwright.async_api import async_playwright
F = sys.argv[1] if len(sys.argv) > 1 else __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'index.html'))
JS = r"""() => {
  const L = { 'purchase 5%': { name: 'Purchase 5%', prim: 'purchase accounts' }, 'purchase exempt': { name: 'Purchase Exempt', prim: 'purchase accounts' },
    'freight rcm': { name: 'Freight RCM', prim: 'indirect expenses' }, 'input cgst': { name: 'Input CGST', prim: 'duties & taxes', head: 'c' }, 'input sgst': { name: 'Input SGST', prim: 'duties & taxes', head: 's' },
    'ravi traders': { name: 'Ravi Traders', prim: 'sundry creditors', party: true }, 'hdfc bank': { name: 'HDFC Bank', prim: 'bank accounts', party: true },
    'sri ram transport': { name: 'Sri Ram Transport', prim: 'sundry creditors', party: true }, 'staff welfare': { name: 'Staff Welfare', prim: 'indirect expenses' }, 'office repairs': { name: 'Office Repairs', prim: 'indirect expenses' } };
  const base = { purchase: 'Purchase', payment: 'Payment', journal: 'Journal' };
  const P = (date, no, ref, party, led, amt, gst, narr) => ({ date, no, ref, party, type: 'Purchase', narr: narr || '', inv: [], lines: [{ led, amt: -amt }].concat(gst ? [{ led: 'Input CGST', amt: -gst / 2 }, { led: 'Input SGST', amt: -gst / 2 }] : []).concat([{ led: party, amt: amt + gst }]) });
  const V = [
    P('2026-09-02', '11', 'INV-881', 'Ravi Traders', 'Purchase 5%', 100000, 5000, 'Sugar load KA-01-AB-1234'),
    P('2026-09-05', '12', 'B-42', 'Sri Ram Transport', 'Purchase Exempt', 80000, 0, 'Onion load KA 05 C 9876'),
    // freight on the same bill as taxable goods
    { date: '2026-09-07', no: '13', ref: 'X9', party: 'Ravi Traders', type: 'Purchase', narr: '', inv: [], lines: [{ led: 'Purchase 5%', amt: -50000 }, { led: 'Freight RCM', amt: -2000 }, { led: 'Input CGST', amt: -1300 }, { led: 'Input SGST', amt: -1300 }, { led: 'Ravi Traders', amt: 54600 }] },
    // separate freight bills with GST: by bill number, by vehicle number, unlinkable
    { date: '2026-09-03', no: 'f1', ref: '', party: 'HDFC Bank', type: 'Journal', adj: 'Input Tax Credit', narr: 'lorry hire for INV-881', inv: [], lines: [{ led: 'Freight RCM', amt: -3000 }, { led: 'Input CGST', amt: -75 }, { led: 'Input SGST', amt: -75 }, { led: 'HDFC Bank', amt: 3150 }] },
    { date: '2026-09-06', no: 'f2', ref: '', party: 'HDFC Bank', type: 'Journal', adj: 'Input Tax Credit', narr: 'lorry KA05C9876 onion', inv: [], lines: [{ led: 'Freight RCM', amt: -4000 }, { led: 'Input CGST', amt: -100 }, { led: 'Input SGST', amt: -100 }, { led: 'HDFC Bank', amt: 4200 }] },
    { date: '2026-09-20', no: 'f3', ref: '', party: 'HDFC Bank', type: 'Journal', adj: 'Input Tax Credit', narr: 'upi', inv: [], lines: [{ led: 'Freight RCM', amt: -5000 }, { led: 'Input CGST', amt: -125 }, { led: 'Input SGST', amt: -125 }, { led: 'HDFC Bank', amt: 5250 }] },
    // narration that needs a question
    { date: '2026-09-21', no: 'g1', ref: '7', party: 'Ravi Traders', type: 'Purchase', narr: 'painting at owner\'s house', inv: [], lines: [{ led: 'Office Repairs', amt: -10000 }, { led: 'Input CGST', amt: -900 }, { led: 'Input SGST', amt: -900 }, { led: 'Ravi Traders', amt: 11800 }] },
    // GST from a supplier Tally shows as unregistered
    { date: '2026-09-22', no: 'g2', ref: '8', party: 'Ravi Traders', regtype: 'Unregistered', type: 'Purchase', narr: '', inv: [], lines: [{ led: 'Office Repairs', amt: -1000 }, { led: 'Input CGST', amt: -90 }, { led: 'Input SGST', amt: -90 }, { led: 'Ravi Traders', amt: 1180 }] }
  ];
  V.forEach((v, i) => v._i = i);
  const pr = autoPurchaseRows(V, L, base);
  autoEvidence(V, L, base, pr.rows); pr.rows.forEach(r => { delete r._vi; r.src = 'tally'; });
  $('meta_name').value = 'Test Client'; $('meta_gstin').value = '';
  importedRows = pr.rows;
  $('imp_31a').value = 700000; $('imp_31c').value = 300000; $('imp_31b').value = 0; $('imp_31e').value = 0;
  judgeBuckets(); renderImporterTable();
  const out = importedRows.filter(r => Math.abs(r.cgst + r.sgst) > 0).map(r => ({ led: r.ledger, d: r.date, b: r.bucket, lvl: r.lvl, check: r.check, why: (r.why || '').slice(-230) }));
  // v1.0.35: no ask box above the table; the question stays in the row's Why, and the tool keeps its own bucket
  const ask = { box: !!document.getElementById('askBox') || !!document.querySelector('#impLedgerSummary .askbox'), text: $('impLedgerSummary').innerText, repairs: importedRows.filter(r => r.ledger === 'Office Repairs').map(r => [r.bucket, r.why || '']) };
  // Accounts-only, no exempt sales: nothing moves
  $('imp_31c').value = 0; importedRows.forEach(r => { r.how = 'auto'; }); judgeBuckets();
  const noEx = importedRows.filter(r => /Freight/.test(r.ledger)).map(r => r.bucket);
  const M = workingModel();
  return { out, ask, noEx, basis: M.basis };
}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + F); await pg.wait_for_timeout(600)
        r = await pg.evaluate(JS)
        for o in r['out']: print(o['d'], o['led'], o['b'], o['lvl'], o['check'], '|', o['why'][-160:])
        print('ASK:', json.dumps(r['ask']['repairs'])[:500]); print('noEx', r['noEx']); print('basis', json.dumps(r['basis'])[:700])
        exp = {('2026-09-03','Freight RCM'):'T4', ('2026-09-06','Freight RCM'):'T2', ('2026-09-07','Freight RCM'):'T4', ('2026-09-20','Freight RCM'):'C2'}
        bad = [(k, v) for k, v in exp.items() if not any(o['d']==k[0] and o['led']==k[1] and o['b']==v for o in r['out'])]
        assert not bad, bad
        assert all(x == 'C2' for x in r['noEx']), r['noEx']
        A = r['ask']
        assert not A['box'] and not re.search(r'questions? for this client|What is it used for', A['text']), A['text'][:400]
        assert A['repairs'] and all(b in ('C2', 'T4', 'T2', 'T3', 'T1', 'Tc') for b, _ in A['repairs']), A['repairs']
        assert any('personal or family use' in w for _, w in A['repairs']), A['repairs']
        assert not errs, errs
        print('PASS'); await b.close()
asyncio.run(main())
