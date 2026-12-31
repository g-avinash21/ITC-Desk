"""Faults found on real books read from TallyPrime 6.2 (points A to I). A pretend Tally ignores plain dates, as the real
one does, and answers for another month. All names and figures are made up."""
import asyncio, os, re
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = 0
def check(name, ok, info=''):
    global bad
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  {info}')); bad += not ok
SETUP = r"""
window.pause = async () => {};
window.C = { name: 'Example Traders', port: 1, gstin: '29AAAAA0000A1ZY' };
window.T = { log: [], period: ['1-Apr-2025', '31-Mar-2026'], g3b: m => ({ a: 1000 + m, c: 50 + m }), v: {} };
window.MNX = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
window.typed = (x, t) => (x.match(new RegExp('<' + t + ' TYPE="Date">([^<]+)<')) || [])[1];
window.linkFetch = async (path, xml) => {
  const f = typed(xml, 'SVFROMDATE'), t = typed(xml, 'SVTODATE'), id = (xml.match(/<ID>([^<]+)</) || [])[1], rep = /<TYPE>Data<\/TYPE>/.test(xml);
  T.log.push({ id, f, t, xml, rep });
  const per = f && t ? [f, t] : T.period; // plain or missing dates: Tally answers for the period on its own screen
  if (rep && f && t) T.period = [f, t];   // only a report with typed dates moves the period
  let b = '';
  if (id === 'ITCDeskPeriod') b = `<COMPANY NAME="X"><ITCFROM>${T.period[0]}</ITCFROM><ITCTO>${T.period[1]}</ITCTO></COMPANY>`;
  if (id === 'GSTR3B Returns') { const m = MNX.indexOf(per[0].split('-')[1]), g = T.g3b(m), r = (n, x) => `<GSTRRETVIEWPARTICULARS>${n}</GSTRRETVIEWPARTICULARS><A>${x}</A>`;
    b = r('3.1 a', g.a) + r('3.1 c', g.c) + r('A. Input Tax Credit Available', g.a === '' ? '' : 10); }
  if (id === 'Day Book') b = `<VOUCHER><DATE>${'2025' + String(MNX.indexOf(per[0].split('-')[1]) + 1).padStart(2, '0')}05</DATE><VOUCHERTYPENAME>Sales</VOUCHERTYPENAME></VOUCHER>`;
  if (T.v[id]) b = T.v[id];
  return { ok: true, status: 200, buf: new TextEncoder().encode('<ENVELOPE>' + b + '</ENVELOPE>') };
};
window.month = l => { $('FY').value = '2025'; buildMonths(); buildPeriodDropdown(l); return autoMonth(); };
const LL = { 'Sales': 'sales accounts', 'GST Sales @ 5%': 'sales accounts', 'GST SALES EXEMTED': 'sales accounts', 'Export Sales': 'sales accounts', 'GST Purchase @ 5%': 'purchase accounts', 'Buyer': 'sundry debtors', 'Supplier': 'sundry creditors', 'Bank': 'bank accounts', 'Round Off': 'indirect expenses', 'GST PAID': 'indirect expenses', 'Freight Charges-IGST RCM': 'direct expenses', 'Fright Charges RCM': 'direct expenses', 'RMC @ 0.60%': 'indirect expenses', 'Interest on GST': 'indirect expenses', 'Discount Allowed': 'indirect expenses' };
window.L = {}; Object.entries(LL).forEach(([n, p]) => { L[n.toLowerCase()] = { name: n, prim: p, head: null, party: /sundry|bank/.test(p) }; });
[['Input CGST', 'c'], ['Input SGST', 's'], ['Output CGST', 'c'], ['Output SGST', 's'], ['G S T Input', 'c']].forEach(([n, h]) => { L[n.toLowerCase()] = { name: n, prim: 'duties & taxes', head: h, party: false }; });
window.V = (type, lines, x) => Object.assign({ type, date: '2025-05-10', no: '1', party: '', adj: '', narr: '', inv: [], bills: [], lines: lines.map(([led, amt]) => ({ led, amt, rate: {} })) }, x || {});
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ('index.html', 'ITC_Desk_office.html'):
            t = f[:6]; pg = await b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.join(HERE, f)); await pg.wait_for_timeout(600); await pg.evaluate("() => {" + SETUP + "}")
            ev = pg.evaluate
            src = open(os.path.join(HERE, f), encoding='utf-8').read()
            # A
            check(f'{t} A: no plain date is left in any request', not re.search(r'<SV(FROM|TO|CURRENT)DATE>', src))
            r = await ev("async () => { AUTO.try3b = true; AUTO.g3b = {}; AUTO.g3bSeen = {}; const a = await autoGstr3b(C, month('April 2025')), b = await autoGstr3b(C, month('May 2025')); return [a && a[0], b && b[0]]; }")
            check(f'{t} A: two months give their own GSTR-3B', r == [['3.1 a', '1003'], ['3.1 a', '1004']], r)
            r = await ev("async () => { AUTO.g3bSeen = {}; const k = T.g3b; T.g3b = () => ({ a: 700, c: 20 }); AUTO.results = [{ name: C.name, port: 1, month: 'April 2025', from3b: true, notes: [] }]; const a = await autoGstr3b(C, month('April 2025')), b = await autoGstr3b(C, month('May 2025')), w = AUTO.g3bWhy, o = AUTO.results[0]; T.g3b = () => ({ a: '', c: '' }); const z = await autoGstr3b(C, month('June 2025')), wz = AUTO.g3bWhy; T.g3b = k; return [!!a, b, w, o.g3bBad, o.notes[0], z, wz]; }")
            check(f'{t} A: the same figures for two months are not used', r[0] and r[1] is None and 'same' in r[2] and r[3] and 'April 2025' in r[4], r)
            check(f'{t} A: a blank GSTR-3B is not used', r[5] is None and 'blank' in r[6], r)
            # B
            r = await ev("async () => { T.log = []; const M = month('May 2025'); try { await autoRule37(C, M, L); } catch (e) {} try { await autoVerifyBooks(C, M, [], {}, L); } catch (e) {} try { await autoVouchers(C, M); } catch (e) {} return T.log.filter(x => !/Period|Ping|Ledgers|Items|VchTypes/.test(x.id)).map(x => [x.id, x.f, x.t]); }")
            check(f'{t} B: every balance and voucher list has both dates', len(r) > 8 and all(x[1] and x[2] for x in r) and {'ITCDeskBills', 'ITCDeskBal', 'ITCDeskVch'} <= {x[0] for x in r}, [x for x in r if not (x[1] and x[2])])
            # C
            r = await ev("""() => { window._autoItems = { rice: [{ from: '20170701', tax: 'Taxable' }] };
              const t = autoSalesSummary([V('Sales', [['Buyer', -1000], ['Sales', 1000]], { no: 'A1' }), V('Sales', [['Buyer', -200], ['GST SALES EXEMTED', 200]], { no: 'A2' }), V('Sales', [['Buyer', -500], ['Export Sales', 500]], { no: 'A3' }),
                V('Sales', [['Buyer', -70], ['Sales', 70]], { no: 'A4', nat: 'Sales to SEZ - LUT/Bond' }), V('Sales', [['Buyer', -300], ['GST Sales @ 5%', 300]], { no: 'A5' }), V('Sales', [['Buyer', -40], ['Sales', 40]], { no: 'A6', inv: [{ item: 'Rice', led: 'Sales', amt: 40, tax: '' }] }),
                V('Sales', [['Buyer', -105], ['GST Sales @ 5%', 100], ['Output CGST', 2.5], ['Output SGST', 2.5]], { no: 'A7' })], L, {});
              window._autoItems = null; return { a: t.a, b: t.b, c: t.c, e: t.e, plain: t.noG.plain, sure: t.noG.sure, miss: t.missed.total, bills: t.missed.bills.map(x => x.no), notes: autoSalesNotes(t).join('\\n') }; }""")
            check(f'{t} C: exempt, zero-rated and missed GST are kept apart', (r['a'], r['b'], r['c'], r['e'], r['plain'], r['sure'], r['miss'], r['bills']) == (440, 570, 1200, 0, 1000, 200, 340, ['A5', 'A6']), r)
            check(f'{t} C: both are explained', 'A5' in r['notes'] and 'section 34(3)' in r['notes'] and 'bill by bill' in r['notes'])
            r = await ev("() => { const t = autoSalesSummary([V('Sales', [['Buyer', -100.6], ['Sales', 100], ['RMC @ 0.60%', 0.6]])], L, {}); return [t.missed.total, t.a]; }")
            check(f'{t} C: a market cess rate is not a GST rate', r == [0, 0], r)
            r = await ev("() => { AUTO.results = [{ name: 'X' }]; const o = { name: 'X', chk: { ok: false, file: 'f', at: '', before: { a: 10, c: 5, e: 1, T: 0 }, after: { a: 4, c: 11, e: 2, T: 0 }, headGap: 0, revV: 1, revT: 2, basis: 'tally', t4a: null } }; AUTO.results = [o]; autoChkShow(0); return $('auto_chk') ? $('auto_chk').textContent : autoRenderResults() || ''; }") if await ev("!!$('auto_chk')") else None
            if r is None:
                r = await ev("() => { const o = { name: 'X', state: {}, notes: [], rev: 0, T: 0, chk: { ok: false, file: 'f', at: '', before: { a: 10, c: 5, e: 1, T: 0 }, after: { a: 4, c: 11, e: 2, T: 0 }, headGap: 0, revV: 1, revT: 2, basis: 'tally', t4a: null } }; AUTO.results = [o]; autoRenderResults(); autoChkShow(0); const x = $('auto_chk').textContent; AUTO.results = []; autoRenderResults(); return x; }")
            check(f'{t} C: E of the books and of GSTR-3B are shown with the difference', re.search(r'E of Rule 42: 3\.1\(c\) \+ 3\.1\(e\)6\.0013\.007\.00', r) and 'choose the right one' in r, r)
            # D
            r = await ev("""() => { const vs = [V('Credit Note', [['GST Purchase @ 5%', -1000], ['Input CGST', -25], ['Input SGST', -25], ['Supplier', 1050]], { no: 'C1', party: 'Supplier' }), V('Debit Note', [['Buyer', -210], ['GST Sales @ 5%', 200], ['Output CGST', 5], ['Output SGST', 5]], { no: 'D1', party: 'Buyer' }),
                V('Credit Note', [['GST Purchase @ 5%', 400], ['Input CGST', 10], ['Input SGST', 10], ['Supplier', -420]], { no: 'C2', party: 'Supplier' }), V('Credit Note', [['GST Sales @ 5%', -100], ['Output CGST', -2.5], ['Output SGST', -2.5], ['Buyer', 105]], { no: 'C3', party: 'Buyer' }), V('Credit Note', [['Discount Allowed', -60], ['Buyer', 60]], { no: 'C4', party: 'Buyer' })];
              const p = autoPurchaseRows(vs, L, {}), s = autoSalesSummary(vs, L, {}); return { itc: +p.rows.reduce((a, x) => a + x.cgst + x.sgst, 0).toFixed(2), a: s.a, c: s.c, pn: p.notes.join(' '), sn: autoSalesNotes(s).join(' ') }; }""")
            check(f'{t} D: the ledger decides the side of a note', r['itc'] == 30 and r['a'] == 100 and r['c'] == 0, r)
            check(f'{t} D: wrong voucher types are listed', all(x in r['pn'] for x in ('C1', 'C2', 'section 34')) and 'D1' in r['sn'] and 'C3' not in r['pn'] + r['sn'], r)
            # E
            r = await ev("""() => { const itc = (...x) => +autoPurchaseRows([V(...x)], L, {}).rows.reduce((a, y) => a + y.cgst + y.sgst, 0).toFixed(2), adj = { adj: 'Increase in Input Tax Credit' };
              return [itc('Journal', [['Output CGST', -214000], ['Output SGST', -214000], ['Input CGST', 213999.6], ['Input SGST', 213999.6], ['Round Off', 0.8]]), itc('Journal', [['Output CGST', -214000], ['Input CGST', 213999.6], ['Round Off', 0.4]], adj), itc('Purchase', [['G S T Input', -500], ['GST PAID', 499.5], ['Round Off', 0.5]]),
                itc('Payment', [['Input CGST', -100], ['GST PAID', -900], ['Interest on GST', -10], ['Bank', 1010]]), itc('Purchase', [['GST Purchase @ 5%', -1000], ['Input CGST', -25], ['Input SGST', -25], ['Round Off', 0.4], ['Supplier', 1049.6]]), itc('Journal', [['Input CGST', -90], ['Input SGST', -90], ['Output CGST', 90], ['Output SGST', 90]], { adj: 'Increase of Input Tax Credit' })]; }""")
            check(f'{t} E: set-off and payment are not credit; a bill and a reverse charge claim are', r == [0, 0, 0, 0, 50, 180], r)
            r = await ev("() => ['GST PAID', 'GST Payable', 'Output CGST @ 9%', 'Electronic Credit ledger', 'G S T Input', 'GST Filing Fees', 'GST Audit', 'GST PUR @ 12%', 'GST Consultancy', 'Freight Charges-IGST RCM'].map(n => GST_MOVE(lnm(n)))")
            check(f'{t} E: only names made of GST words count as GST movement', r == [True] * 5 + [False] * 5, r)
            r = await ev("() => { L['gst filing fees'] = { name: 'GST Filing Fees', prim: 'indirect expenses', head: null }; return +autoPurchaseRows([V('Payment', [['GST Filing Fees', -1000], ['Input CGST', -90], ['Input SGST', -90], ['Bank', 1180]])], L, {}).rows.reduce((a, y) => a + y.cgst + y.sgst, 0).toFixed(2); }")
            check(f'{t} E: GST on a GST consultant\'s fee is still credit', r == 180, r)
            # F
            r = await ev("() => ['Freight Charges-IGST RCM', 'Fright Charges RCM'].map(n => { const x = autoRcmNamedRows([V('Payment', [[n, -1000], ['Bank', 1000]])], L, {}, C.gstin).rows[0]; return [x.igst, x.cgst, x.sgst, /5\\(3\\) of the IGST Act/.test(x.why)]; })")
            check(f'{t} F: an IGST reverse charge ledger is IGST; a misspelt freight ledger is at 5%', r == [[50, 0, 0, True], [0, 25, 25, False]], r)
            # G, H masters
            r = await ev("""async () => { const l = (n, p, par, duty, tt) => `<LEDGER NAME="${n}"><PARENT>${par || p}</PARENT><PRIMARYGROUP>${p}</PRIMARYGROUP><GSTDUTYHEAD>${duty || ''}</GSTDUTYHEAD><TAXTYPE>${tt || ''}</TAXTYPE></LEDGER>`, H = String.fromCharCode(38) + '#4; Primary';
              T.v.ITCDeskLedgers = l('Sales', H, 'Sales Accounts') + l('GST TDS', 'Duties &amp; Taxes', '', 'State Cess', 'GST') + l('SGST@1.5%', 'Duties &amp; Taxes', '', 'SGST/UTGST', 'GST') + l('CESS @ 100.18', 'Duties &amp; Taxes', '', 'Cess', 'GST') + l('TDS on Swiggy', 'Duties &amp; Taxes', '', '', 'TDS') + l('C G S T Input', 'Duties &amp; Taxes');
              T.v.ITCDeskVchTypes = `<VOUCHERTYPE NAME="Sales"><PARENT>${H}</PARENT></VOUCHERTYPE><VOUCHERTYPE NAME="Cash Bill"><PARENT>Sales</PARENT></VOUCHERTYPE>`;
              const o = await autoLedgers(C), v = await autoVoucherTypes(C); T.v = {}; return [o.sales.prim, o['gst tds'].head, o['sgst@1.5%'].head, o['cess @ 100.18'].head, o['tds on swiggy'].head, o['c g s t input'].head, v['cash bill'], v.sales]; }""")
            check(f'{t} G: the hidden "Primary" means no parent', r[0] == 'sales accounts' and r[6:] == ['Sales', 'Sales'], r)
            check(f'{t} H: GST TDS, TDS and State cess are not credit; SGST and cess are read', r[1:6] == [None, 's', 'z', None, 'c'], r)
            r = await ev("() => ['Exampted', 'EXEMT', 'Exemted', 'Examination Fees', 'Exemplary Stores'].map(n => EV_EXEMPT_LED.test(lnm(n))).concat(nmRate('Purchas @ 5.5%'), nmRate('GST PUR @28+CESS(139.15/100)'), nmRate('GST PUR @28%+CESS 139.15%'), transportKind('Fright Charges RCM'), autoClassifyLedger('TDS on Swiggy'), lnm('A G S TRADERS'))")
            check(f'{t} H: names seen on real books', r == [True, True, True, False, False, 5.5, 28, 28, 'goods', 'C2', 'A G S TRADERS'], r)
            r = await ev("() => { const x = autoPurchaseRows([V('Payment', [['GST Purchase @ 5%', -100], ['CESS @ 100.18', -100.18], ['Input CGST', -14], ['Input SGST', -14], ['Bank', 228.18]])], Object.assign({ 'cess @ 100.18': { name: 'CESS @ 100.18', prim: 'duties & taxes', head: 'z' } }, L), {}).rows[0]; return x && [x.cess, x.cgst]; }")
            check(f'{t} H: cess above 100% of the value is still a purchase', r == [100.18, 14], r)
            # the same rules for an XML file dropped by hand
            r = await ev("""() => { const e = (n, a) => `<ALLLEDGERENTRIES.LIST><LEDGERNAME>${n}</LEDGERNAME><AMOUNT>${a}</AMOUNT></ALLLEDGERENTRIES.LIST>`, v = (t, x) => `<VOUCHER VCHTYPE="${t}"><DATE>20250510</DATE><PARTYLEDGERNAME>S</PARTYLEDGERNAME>${x}</VOUCHER>`, go = x => { const k = importedRows; importedRows = []; parseTallyXML('<ENVELOPE>' + x + '</ENVELOPE>', 'f'); const o = importedRows; importedRows = k; return +o.reduce((a, r) => a + r.cgst + r.sgst + r.igst, 0).toFixed(2); };
              return [go(v('Credit Note', e('GST Purchase @ 5%', -100) + e('Input CGST', -5) + e('S', 105))), go(v('Debit Note', e('GST Sales @ 5%', 100) + e('Output CGST', 5) + e('S', -105))), go(v('Payment', e('G S T Input CGST', -100) + e('GST PAID', -900) + e('HDFC Bank', 1000))), go(v('Debit Note', e('GST Purchase @ 5%', 100) + e('Input CGST', 5) + e('S', -105))), go(v('Purchase', e('IGST PUR @18%', -100) + e('IGST @18%', -18) + e('S', 118)))]; }""")
            check(f'{t} D, E: the same in a dropped XML file', r == [5, 0, 0, -5, 18], r)
            # I
            r = await ev("async () => { T.period = ['1-Oct-2025', '31-Oct-2025']; T.log = []; AUTO.g3bSeen = {}; await autoGstr3b(C, month('May 2025')); const p1 = T.period.join(), n = T.log.filter(x => x.rep).map(x => x.id); T.log = []; await autoVouchers(C, month('June 2025')); return [p1, n, T.period.join(), AUTO.periodLeft || '']; }")
            check(f"{t} I: Tally's period is put back after a report", r[0] == '1-Oct-2025,31-Oct-2025' == r[2] and r[1][-1] == 'Group Summary' and r[3] == '', r)
            r = await ev("async () => { const k = linkFetch; linkFetch = async (p, x) => /Group Summary/.test(x) ? { ok: true, status: 200, buf: new TextEncoder().encode('<ENVELOPE/>') } : k(p, x); await autoGstr3b(C, month('August 2025')); linkFetch = k; const w = AUTO.periodLeft; AUTO.periodLeft = null; return w; }")
            check(f'{t} I: if it does not go back, it says so', r and '1-Oct-2025 to 31-Oct-2025' in r and 'Alt+F2' in r, r)
            # The Tally link's own filter lets every new request through. The link is no longer inside this page (since v1.0.49 it is in
            # Desk: office-desk, desk/link.go, readOK), so its read rules are repeated here; change both together.
            need, anyr, exp = re.compile(r'^\s*(<\?xml[^>]*\?>\s*)?<ENVELOPE>', re.I), re.compile(r'<\s*TALLYREQUEST', re.I), re.compile(r'<TALLYREQUEST>\s*Export(\s+Data)?\s*</TALLYREQUEST>', re.I)
            forb = re.compile(r'<!|<\s*(TALLYMESSAGE|IMPORTDATA|REQUESTDATA|FUNCTION|ACTIONS?)\b|\bACTION\s*=|<TYPE>\s*(Action|Function|TDLAction)', re.I)
            link = lambda x: bool(need.match(x)) and len(anyr.findall(x)) == 1 and len(exp.findall(x)) == 1 and not forb.search(x)
            xs = await ev("T.log.map(x => x.xml)"); no = [x[:200] for x in xs if not link(x)]; check(f'{t}: the Tally link accepts every request', len(xs) > 0 and not no, no[:2])
            check(f'{t}: that check would catch a request the link refuses', not link(xs[0].replace('Export', 'Import Data')) and not link(xs[0] + '<!DOCTYPE x>'))
            check(f'{t}: no page errors', not errs, errs); await pg.close()
        await b.close()
    raise SystemExit(1 if bad else 0)
asyncio.run(main())
