# Bug fixes (software agent), made-up data only:
# 1. A Tally XML file with Tally's &#4; markers, or saved as UTF-16 without a byte-order mark, is read (it was silently empty).
# 2. Rule 43 catch-up inputs (E ÷ F of each year, Te already reversed, interest date) come back from a backup;
#    a backup cannot put HTML into those boxes.
# 3. The banner's Net ITC shows "—" when the reversal is not worked out (buckets above T, E above F, no sales).
# 4. Paise of a bill's tax shared between lines add up to the tax and no line gets a negative share.
# 5. A debit-note ledger name from Tally in the import notes, and a month's note in the full year, are text, not HTML.
# 6. A GSTR-2B ISD entry with no supplier name or GSTIN is not called "ISD: undefined".
import asyncio, os, json
from playwright.async_api import async_playwright
XML = '''<ENVELOPE><BODY><DATA><TALLYMESSAGE>
<VOUCHER VCHTYPE="Purchase"><DATE>20260912</DATE><PARTYLEDGERNAME>Zeta &#4; Imports</PARTYLEDGERNAME><NARRATION>&#4; Not Applicable</NARRATION>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Zeta &#4; Imports</LEDGERNAME><AMOUNT>5900.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Interstate Purchase @ 18%</LEDGERNAME><AMOUNT>-5000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>IGST</LEDGERNAME><AMOUNT>-900.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>
</TALLYMESSAGE></DATA></BODY></ENVELOPE>'''
EVIL = '<img src=x onerror="window.__x=(window.__x||0)+1">'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); res = {}
        for f in ['index.html', 'ITC_Desk_office.html']:
            pg = await b.new_page(); errs = []; ok = {}
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', f))); await pg.wait_for_timeout(600)
            # 1. &#4; in a string, and a UTF-16LE file without BOM dropped as a file
            r1 = await pg.evaluate("(x) => { importedRows = []; parseTallyXML(x, 'a.xml'); return importedRows.map(r => [r.ledger, r.igst, r.taxable]); }", XML)
            r1b = await pg.evaluate("""async (x) => { const u = new Uint8Array(x.length * 2); for (let i = 0; i < x.length; i++) { u[2 * i] = x.charCodeAt(i) & 255; u[2 * i + 1] = x.charCodeAt(i) >> 8; }
                processUploadedFiles([new File([u], 'daybook.xml')]); await new Promise(r => setTimeout(r, 900)); return importedRows.map(r => [r.ledger, r.igst]); }""", XML)
            ok['xml'] = r1 == [['Interstate Purchase @ 18%', 900, 5000]] and r1b == [['Interstate Purchase @ 18%', 900]]
            # 2. Rule 43 catch-up inputs round-trip through a backup; HTML in them is refused
            await pg.evaluate("clearAllSheets(); loadSep2026TallyDemo(); loadCGExample(); calcAll(); showTab(2)"); await pg.wait_for_timeout(300)
            await pg.evaluate("""[...document.querySelectorAll('#cgCatch input[id^=cgfy_]')].forEach((e, i) => { e.value = String(11.11 + i); e.dispatchEvent(new Event('input', { bubbles: true })); });
                $('cg_done').value = '1234'; $('cg_done').dispatchEvent(new Event('input', { bubbles: true }));"""); await pg.wait_for_timeout(500)
            s1 = await pg.evaluate("JSON.stringify(collectState())")
            await pg.evaluate("clearAllSheets()"); await pg.evaluate("(s) => applyState(JSON.parse(s), true)", s1); await pg.evaluate("showTab(2)"); await pg.wait_for_timeout(400)
            got = await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#cgCatch input')].map(e => [e.id, e.value]))")
            want = {k: v for k, v in json.loads(s1).items() if k.startswith('cgfy_') or k in ('cg_done', 'cg_upto')}
            ok['cg'] = all(got.get(k) == v for k, v in want.items()) and got.get('cg_done') == '1234'
            ev = json.loads(s1); ev['cg_done'] = '"><img src=x onerror="window.__x=1">'; ev['cg_upto'] = '2026-01-01" onfocus="window.__x=1'
            await pg.evaluate("(s) => { clearAllSheets(); applyState(JSON.parse(s), true); showTab(2); }", json.dumps(ev)); await pg.wait_for_timeout(400)
            ok['cgSafe'] = await pg.evaluate("!window.__x && !document.querySelector('#cgCatch img')")
            # 3. Net ITC in the banner only with a worked-out reversal
            ks = []
            for c in [dict(T='1000', T1='2000', E='10', F='100'), dict(T='1000', E='200', F='100'), dict(T='1000', E='0', F='0'), dict(T='1000', E='10', F='100')]:
                ks.append(await pg.evaluate("""async (c) => { clr1(); Object.entries(c).forEach(([k, v]) => $(k).value = v); calcAll(); kpiRender(); return [$('k_rev').textContent, $('k_net').textContent]; }""", c))
            ok['kpi'] = all(k[1] == '—' for k in ks[:3]) and ks[3][1].startswith('₹') and ks[3][0].startswith('₹')
            # 4. paise: 2 paise over 4 equal lines, and a many-line bill, from a file and from Tally vouchers
            r4 = await pg.evaluate("""() => {
              const a = allocTaxByRate([1, 2, 3, 4].map(i => ({ led: 'Purchase @ 18% ' + i, amt: 100 })), [{ h: 'i', amt: 0.02, name: 'IGST @ 18%' }]);
              const lines = [...Array(7).keys()].map(i => ({ led: 'Purchase @ 18% ' + i, amt: 100 + i * 13.37 })), b2 = allocTaxByRate(lines, [{ h: 'c', amt: 123.45, name: 'CGST @ 9%' }]);
              const L = { 'input igst': { name: 'Input IGST', head: 'i' }, 'alpha': { name: 'Alpha', party: true } };
              ['p1', 'p2', 'p3', 'p4'].forEach(n => L[n] = { name: n });
              const V = [{ _i: 0, date: '2026-09-02', no: '1', party: 'Alpha', type: 'Purchase', inv: [], lines: ['p1', 'p2', 'p3', 'p4'].map(n => ({ led: n, amt: -100 })).concat([{ led: 'Input IGST', amt: -0.02 }, { led: 'Alpha', amt: 400.02 }]) }];
              const pr = autoPurchaseRows(V, L, { purchase: 'Purchase' }).rows.map(r => r.igst);
              return { a: a.i, b: b2.c.reduce((x, y) => x + y, 0), bNeg: b2.c.some(x => x < 0), pr }; }""")
            ok['paise'] = min(r4['a']) >= 0 and abs(sum(r4['a']) - 0.02) < 1e-9 and abs(r4['b'] - 123.45) < 1e-9 and not r4['bNeg'] and min(r4['pr']) >= 0 and abs(sum(r4['pr']) - 0.02) < 1e-9
            # 5. a debit-note ledger name is text in the note
            r5 = await pg.evaluate("""(evil) => { const L = { 'input igst': { name: 'Input IGST', head: 'i' }, 'beta': { name: 'Beta', party: true } }; L[evil.toLowerCase()] = { name: evil };
              const V = [{ _i: 0, date: '2026-09-03', no: 'DN1', party: 'Beta', type: 'Debit Note', inv: [], lines: [{ led: evil, amt: 1000 }, { led: 'Input IGST', amt: 180 }, { led: 'Beta', amt: -1180 }] }];
              const n = autoPurchaseRows(V, L, { 'debit note': 'Debit Note' }).notes.find(x => /Debit notes/.test(x)) || '';
              const d = document.createElement('div'); d.innerHTML = n; return { img: !!d.querySelector('img'), has: d.textContent.includes('onerror') }; }""", EVIL)
            ok['dn'] = not r5['img'] and r5['has']
            src = await pg.evaluate("autoRunYear.toString()")
            ok['year'] = 'notes.push(`<b>${lbls[k]}</b>: ${n}`)' not in src
            # 6. ISD without a name
            r6 = await pg.evaluate("""async () => { const j = { data: { rtnprd: '092026', docdata: { isd: [{ doclist: [{ docnum: 'I1', docdt: '05-09-2026', igst: 100, itcelg: 'Y' }] }] } } };
                processUploadedFiles([new File([JSON.stringify(j)], '2b.json')]); await new Promise(r => setTimeout(r, 900)); return importedRows.map(r => r.ledger); }""")
            ok['isd'] = r6 and not any('undefined' in x for x in r6)
            await pg.wait_for_timeout(200)
            ok['noXss'] = await pg.evaluate("!window.__x")
            print(f, ok, errs[:2]); res[f] = all(ok.values()) and not errs; await pg.close()
        print('PASS' if all(res.values()) else 'FAIL'); await b.close()
asyncio.run(main())
