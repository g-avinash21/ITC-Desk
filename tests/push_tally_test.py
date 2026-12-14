# Push to Tally (made-up client, mocked Tally link): a tick box on each voucher of card A, the button counts the ticks
# and stays off with none; GSTIN mismatch refused; a missing ledger stops the push with the list and sends no import;
# a voucher already in Tally (same tag in a Journal's narration that day) is skipped; Tally's CREATED and LINEERROR
# replies are read; the request holds only new Journal vouchers; an old link (no /push) keeps Push off; Download Tally
# XML is unchanged. Screenshots when a folder is given: python3 tests/push_tally_test.py /path
import asyncio, os, sys, json, re
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else None
GSTIN = '29AABCU9603R1ZM'
LEDGERS = ['GST ITC Reversal Expense - Rule 42 & 43', 'Ineligible & Sec 17(5) Blocked ITC Expense', 'CGST @ 9%', 'SGST @ 9%', 'IGST @ 18%', 'CGST @ 2.5%', 'SGST @ 2.5%', 'ROUND OFF']
SETUP = """() => {
  $('FY').value = 2026; buildPeriodDropdown('September 2026'); $('meta_name').value = 'Sample Traders'; $('meta_gstin').value = '%s';
  importedRows = [
    { date: '2026-09-05', party: 'Alpha', ledger: 'Office Rent @ 18%%', taxable: 100000, igst: 0, cgst: 9000, sgst: 9000, in2B: true, bucket: 'C2', how: 'file' },
    { date: '2026-09-06', party: 'Beta', ledger: 'Purchase @ 5%%', taxable: 200000, igst: 0, cgst: 5000, sgst: 5000, in2B: true, bucket: 'T4', how: 'file' },
    { date: '2026-09-07', party: 'Gamma', ledger: 'Staff Food @ 18%%', taxable: 10000, igst: 0, cgst: 900, sgst: 900, in2B: true, bucket: 'T3', how: 'file' },
    { date: '2026-09-08', party: 'Delta', ledger: 'Packing @ 18%%', taxable: 5000, igst: 900, cgst: 0, sgst: 0, in2B: true, bucket: 'T2', how: 'file' }];
  $('imp_31a').value = 800000; $('imp_31c').value = 200000; pushImportToCalculator(false); calcAll();
  AUTO.companies = [{ name: 'Sample Traders (2026-27)', port: 9000, gstin: '%s', sel: true }];
  showTab(4);
}""" % (GSTIN, GSTIN)
def ledgers_xml(names): return '<ENVELOPE><BODY><DATA><COLLECTION>' + ''.join(f'<LEDGER NAME="{n.replace("&", "&amp;")}"><PARENT>Duties &amp; Taxes</PARENT></LEDGER>' for n in names) + '</COLLECTION></DATA></BODY></ENVELOPE>'
def vch_xml(narrs): return '<ENVELOPE><BODY><DATA><COLLECTION>' + ''.join(f'<VOUCHER VCHTYPE="Journal"><DATE>20260930</DATE><VOUCHERTYPENAME>Journal</VOUCHERTYPENAME><NARRATION>{n}</NARRATION></VOUCHER>' for n in narrs) + '</COLLECTION></DATA></BODY></ENVELOPE>'
OKR = '<RESPONSE><CREATED>1</CREATED><ALTERED>0</ALTERED><DELETED>0</DELETED><LASTVCHID>12</LASTVCHID><IGNORED>0</IGNORED><ERRORS>0</ERRORS><CANCELLED>0</CANCELLED><EXCEPTIONS>0</EXCEPTIONS></RESPONSE>'
BADR = '<RESPONSE><CREATED>0</CREATED><ALTERED>0</ALTERED><ERRORS>1</ERRORS><EXCEPTIONS>0</EXCEPTIONS><LINEERROR>Voucher totals do not match!</LINEERROR></RESPONSE>'
async def run(p, cfg):
    b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1920, 'height': 1080}); errs = []; pushes = []; reads = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    async def route(r):
        u = r.request.url
        if u.endswith('/ping'): return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'name': 'ITC Tally link', 'version': cfg.get('version', 2), **({'push': True} if cfg.get('version', 2) >= 2 else {})}))
        if '/tally' in u:
            body = r.request.post_data or ''; reads.append(body)
            if 'ITCDeskLedgers' in body: return await r.fulfill(status=200, body=ledgers_xml(cfg.get('ledgers', LEDGERS)))
            return await r.fulfill(status=200, body=vch_xml(cfg.get('existing', [])))
        if '/push' in u:
            pushes.append(r.request.post_data or '')
            return await r.fulfill(status=200, body=cfg.get('reply', [OKR])[min(len(pushes), len(cfg.get('reply', [OKR]))) - 1])
        await r.abort()
    await pg.route('http://127.0.0.1:9800/**', route)
    await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
    await pg.evaluate(SETUP); await pg.wait_for_timeout(400)
    if cfg.get('gstin'): await pg.evaluate(f"$('meta_gstin').value = '{cfg['gstin']}'; calcAll();")
    st = {}
    st['boxes'] = await pg.evaluate("[...document.querySelectorAll('#tallyVoucherText .tpick input')].map(i => [i.dataset.comp, i.disabled, i.checked])")
    st['btn0'] = await pg.evaluate("[$('tpBtn').textContent, $('tpBtn').disabled, $('tpNote').innerText]")
    for comp in cfg.get('tick', []):
        await pg.click(f'#tallyVoucherText .tpick input[data-comp="{comp}"]')
    await pg.wait_for_timeout(100)
    st['btn1'] = await pg.evaluate("[$('tpBtn').textContent, $('tpBtn').disabled]")
    st['note1'] = await pg.evaluate("$('tpNote').innerText")
    if OUT and cfg.get('cardshot'):
        await pg.evaluate("document.querySelector('#p4 .card').scrollIntoView(); window.scrollBy(0, -60)"); await pg.wait_for_timeout(200)
        await pg.screenshot(path=os.path.join(OUT, 'push_card_ticks_1920.png'))
    st['still'] = await pg.evaluate("[...document.querySelectorAll('#tallyVoucherText .tpick input')].filter(i => i.checked).map(i => i.dataset.comp)")
    if cfg.get('download'):
        st['xml'] = await pg.evaluate("""async () => { const bl = []; const oc = URL.createObjectURL; URL.createObjectURL = x => { bl.push(x); return oc(x); };
          const ck = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () {}; exportTallyXMLVoucher(); HTMLAnchorElement.prototype.click = ck; URL.createObjectURL = oc; return bl.length ? await bl[0].text() : ''; }""")
    if not st['btn1'][1]:
        await pg.click('#tpBtn'); await pg.wait_for_timeout(300)
        st['modal'] = await pg.evaluate("$('tpModal') ? $('tpModal').innerText : ''")
        if OUT and cfg.get('shot'): await pg.screenshot(path=os.path.join(OUT, 'push_confirm_1920.png'))
        if st['modal'] and cfg.get('go', True):
            await pg.click('#tpGo'); await pg.wait_for_timeout(1200)
            st['result'] = await pg.evaluate("$('tpRes').innerText")
            if OUT and cfg.get('shot'): await pg.screenshot(path=os.path.join(OUT, 'push_result_1920.png'))
            await pg.click('#tpCancel'); await pg.wait_for_timeout(200)
        st['note'] = await pg.evaluate("$('tpNote').innerText")
        st['pushedRec'] = await pg.evaluate("JSON.parse(JSON.stringify(collectState()._tallyPushed))")
        st['hdr'] = await pg.evaluate("[...document.querySelectorAll('#tallyVoucherText .tally-hdr')].map(h => h.innerText)")
    if OUT and cfg.get('cardshot'):
        await pg.evaluate("document.querySelector('#p4 .card').scrollIntoView()"); await pg.wait_for_timeout(200)
        await pg.screenshot(path=os.path.join(OUT, 'push_card_after_1920.png'))
    st['pushes'] = pushes; st['reads'] = len(reads); st['errs'] = errs
    await b.close(); return st
def only_journal_create(x):
    vs = re.findall(r'<VOUCHER\b[^>]*>', x)
    return bool(vs) and all('VCHTYPE="Journal"' in v and 'ACTION="Create"' in v for v in vs) and not re.search(r'<(LEDGER|GROUP|STOCKITEM)[\s>]', x) and re.findall(r'ACTION="([^"]*)"', x) == ['Create'] * len(vs)
async def main():
    ok = True; chk = lambda name, cond: print(('ok   ' if cond else 'FAIL ') + name) or cond
    async with async_playwright() as p:
        a = await run(p, {'tick': ['r42', 'blk'], 'shot': True, 'cardshot': True, 'download': True})
        ok &= chk('one tick box per voucher, unticked', len(a['boxes']) == 2 and all(not c for _, _, c in a['boxes']))
        ok &= chk('Push off with none ticked', a['btn0'][1] and a['btn0'][0] == 'Push to Tally')
        ok &= chk('count on the button', a['btn1'] == ['Push 2 to Tally', False] and a['still'] == ['r42', 'blk'])
        ok &= chk('confirm lists both vouchers and the company', 'Sample Traders (2026-27)' in a['modal'] and 'port 9000' in a['modal'] and a['modal'].count('Journal · 30-09-2026') == 2 and 'Tip: Finalise & seal first' in a['modal'] and 'delete it in Tally' in a['modal'])
        ok &= chk('two imports, one voucher each, only new Journal vouchers', len(a['pushes']) == 2 and all(only_journal_create(x) for x in a['pushes']) and all('<SVCURRENTCOMPANY>Sample Traders (2026-27)</SVCURRENTCOMPANY>' in x for x in a['pushes']))
        sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import link_push_filter_test as LF
        P = LF.pats(LF.scripts()['ITC Desk.bat'])
        ok &= chk("the link's /push filter accepts what the page sends", all(LF.why(P, x) == '' for x in a['pushes']))
        ok &= chk('tag in the narration', '[ITC Desk] Voucher 1 Rule 42, Sep 2026, ' + GSTIN in a['pushes'][0] and 'Section 17(5), Sep 2026' in a['pushes'][1])
        ok &= chk('CREATED read, recorded in the working', '2 of 2 created' in a['result'] and len(a['pushedRec']) == 2 and all('Pushed to Tally on' in h for h in a['hdr']))
        ok &= chk('Download Tally XML still holds every voucher, with no tag', a['xml'].count('<VOUCHER ') == 2 and '[ITC Desk]' not in a['xml'])
        # the voucher body pushed is the one Download writes, with the tag added to the narration
        body = lambda x: re.sub(r'\s*\[ITC Desk\][^<]*', '', re.search(r'<VOUCHER\b.*?</VOUCHER>', x, re.S).group(0))
        ok &= chk('pushed voucher = downloaded voucher + tag', body(a['pushes'][0]) == re.search(r'<VOUCHER\b.*?</VOUCHER>', a['xml'], re.S).group(0))
        g = await run(p, {'tick': ['r42'], 'gstin': '27AAACR5055K1Z5'})
        ok &= chk('GSTIN mismatch refused, nothing read or sent', 'modal' in g and not g['modal'] and 'not the GSTIN of any Tally company' in g['note'] and not g['pushes'] and g['reads'] == 0)
        m = await run(p, {'tick': ['r42', 'blk'], 'ledgers': [x for x in LEDGERS if x != 'CGST @ 9%']})
        ok &= chk('missing ledger stops with the list, no import', 'Not in Sample Traders (2026-27): CGST @ 9%' in m['result'] and not m['pushes'])
        d = await run(p, {'tick': ['r42', 'blk'], 'existing': ['ITC reversed for September 2026 [ITC Desk] Voucher 1 Rule 42, Sep 2026, ' + GSTIN]})
        ok &= chk('voucher already in Tally skipped, the other pushed', len(d['pushes']) == 1 and 'Section 17(5)' in d['pushes'][0] and 'Already in Tally, skipped.' in d['result'] and '1 of 2 created' in d['result'])
        e = await run(p, {'tick': ['r42'], 'reply': [BADR]})
        ok &= chk('LINEERROR shown, nothing recorded', 'Voucher totals do not match!' in e['result'] and '0 of 1 created' in e['result'] and not e['pushedRec'])
        o = await run(p, {'tick': ['r42'], 'version': 1})
        ok &= chk('old link keeps Push off and says update', o['btn1'][1] and 'Update the Tally link' in o['note1'] and not o['pushes'])
        for x in [a, g, m, d, e, o]: ok &= not x['errs']
        print('errors', [x['errs'][:1] for x in [a, g, m, d, e, o]])
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
