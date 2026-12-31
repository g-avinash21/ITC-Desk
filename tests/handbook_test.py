# The handbook inside the app: nothing of it runs until it is opened; every section shows with its table; every picture
# decodes; search works; it asks the network for nothing; and going back brings the same work, tab and place.
# Both files are checked, and neither carries ICAI's text inside the handbook.
import os, re, json, asyncio
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); bad = []
def ok(c, m):
    if not c: bad.append(m); print('  FAIL', m)
async def one(p, f):
    b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1440, 'height': 900}, accept_downloads=True); errs = []; net = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('request', lambda r: net.append(r.url) if r.url.startswith('http') and '127.0.0.1:9190/itc-link/' not in r.url else None)
    await pg.route('http**', lambda r: r.abort()); await pg.goto('file://' + os.path.join(ROOT, f)); await pg.wait_for_timeout(1200); ev = pg.evaluate
    ok(await ev("!document.querySelector('.hbx') && $('hbPage').offsetParent === null"), f + ': something of the handbook ran before it was opened')
    # some work on screen, scrolled down
    await ev("""() => { flowSetMode('manual'); $('FY').value='2026'; buildPeriodDropdown('November 2026'); $('meta_name').value='Sample Traders'; $('imp_31a').value=660000; $('imp_31c').value=340000;
      importedRows=[...Array(12).keys()].map(i=>({date:'2026-11-0'+(i%9+1),party:'Asha '+i,ledger:'Office Rent '+i,taxable:1000,igst:0,cgst:90,sgst:90,in2B:true,bucket:'C2',how:'auto'})); judgeBuckets(); renderImporterTable(); pushImportToCalculator(false); showTab(0); window.scrollTo(0, 500); }"""); await pg.wait_for_timeout(500)
    state = "() => { const o = collectState(); return JSON.stringify(o) + '|' + flowCurrentTab() + '|' + scrollY + '|' + _calc1.rev4B1; }"; was = await ev(state)
    await pg.click('#hbBtn'); await pg.wait_for_timeout(300)
    ok(await ev("$('hbPage').offsetParent !== null && document.querySelector('.wrap').offsetParent === null"), f + ': the handbook does not take the screen')
    ok(await ev("document.querySelector('.hb-i[aria-current=true]').dataset.hb") == 'review', f + ': not opened at the page of the present screen')
    secs = await ev("HB.data().parts.flatMap(p => p.sections.map(s => ({ id: s.id, open: s.open || '', n: (s.shots || []).length, f: (s.fields || []).length, t: s.title })))")
    ok(len(secs) > 80, f'{f}: only {len(secs)} sections'); pics = 0
    for s in secs:
        r = await ev("""async id => { HB.show(id); const g = document.querySelector('.hb-pg'), im = [...g.querySelectorAll('.hb-pic img')]; const w = await Promise.all(im.map(i => i.decode().then(() => i.naturalWidth, () => 0)));
          return { t: g.querySelector('.hb-t').textContent, why: !!g.querySelector('.hb-why'), w, f: g.querySelectorAll('.hb-tb tbody tr').length, wide: document.documentElement.scrollWidth <= innerWidth }; }""", s['id'])
        pics += len(r['w'])
        ok(r['t'] == s['t'] and r['why'], f"{f}: section {s['id']} not shown"); ok(len(r['w']) == s['n'] and all(r['w']), f"{f}: picture of {s['id']} does not open: {r['w']}"); ok(r['f'] == s['f'], f"{f}: table of {s['id']}"); ok(r['wide'], f"{f}: {s['id']} is wider than the screen")
    # search
    await pg.fill('#hbBox .hb-q', 'fingerprint'); ids = await ev("[...document.querySelectorAll('.hb-i')].map(b => b.dataset.hb)"); ok('seal' in ids and len(ids) < 10, f'{f}: search gives {ids}')
    await pg.fill('#hbBox .hb-q', 'zzqq'); ok(await ev("!!document.querySelector('.hb-none')"), f + ': no word for an empty search'); await pg.fill('#hbBox .hb-q', '')
    # bigger picture
    await ev("HB.show('single-steps')"); await pg.click('.hb-pic'); ok(await ev("!!document.querySelector('dialog.hb-zoom[open]')"), f + ': the picture does not open bigger'); await pg.keyboard.press('Escape')
    # back: nothing lost
    await pg.click('#hbBack'); await pg.wait_for_timeout(300); now = await ev(state); ok(now == was, f + ': the work changed after going back: ' + str([(a, c) for a, c in zip(was.split('|'), now.split('|')) if a != c])[:300])
    # Open this screen, for every screen the handbook names
    for t, k in {'auto': 6, 'review': 0, 'single': 1, 'cg': 2, 'year': 3, 'vouchers': 4, 'r37': 4, 'notes': 5, 'rcm': 7}.items():
        s = next((x for x in secs if x['open'] == t), None); ok(s, f'{f}: no page opens {t}')
        if s:
            await ev("id => hbOpen(id)", s['id']); await pg.wait_for_timeout(120); await pg.click('[data-hbo]'); await pg.wait_for_timeout(120)
            ok(await ev("flowCurrentTab()") == k and await ev("$('hbPage').offsetParent === null"), f'{f}: Open this screen, {t}')
    ok({s['open'] for s in secs} - {''} <= set('auto review single cg year vouchers r37 notes rcm'.split()), f + ': a page opens a screen that does not exist')
    await ev("showTab(1)"); await pg.click('#hbBtn'); await pg.click('#t2'); ok(await ev("flowCurrentTab()") == 2 and await ev("$('hbPage').offsetParent === null"), f + ': a tab does not close the handbook')
    # sealed work: the handbook still opens and closes
    await ev("() => { SEAL.seal = { hash: 'a'.repeat(64), at: new Date().toISOString() }; sealApplyLock(); }"); await pg.click('#hbBtn'); await pg.click('#hbBack'); ok(await ev("flowCurrentTab()") == 2, f + ': sealed'); await ev("() => { SEAL.seal = null; sealApplyLock(); }")
    # PDF
    await pg.click('#hbBtn')
    async with pg.expect_download(timeout=170000) as d: await pg.click('[data-hbp]')
    v = await d.value; path = await v.path(); size = os.path.getsize(path); ok(v.suggested_filename.endswith('.pdf') and size > 1e6, f'{f}: PDF {v.suggested_filename} {size}')
    ok(not errs, f'{f}: page errors {errs[:3]}'); ok(not net, f'{f}: network {net[:3]}')
    print(f, 'sections', len(secs), 'pictures', pics, 'PDF', round(size / 1e6, 1), 'MB'); await b.close()
async def main():
    H = {}
    for f in ('index.html', 'ITC_Desk_office.html'):
        s = open(os.path.join(ROOT, f), encoding='utf-8').read(); H[f] = re.search(r'<!-- HB:START -->.*?<!-- HB:END -->', s, re.S)[0]; t = re.search(r'id="hbData">(.*?)</script>', H[f], re.S)[1]; json.loads(t)
        ok(not re.search('icai', t, re.I), f + ': ICAI named in the handbook'); ok('\u2014' not in t and '\u2013' not in t, f + ': long dash')
        ok(all(open(os.path.join(ROOT, 'VERSION.txt')).read().strip() in x for x in (s, open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read())), f + ': version')
    ok(H['index.html'] == H['ITC_Desk_office.html'], 'the two files carry different handbooks')
    async with async_playwright() as p:
        for f in ('index.html', 'ITC_Desk_office.html'): await one(p, f)
    print('PASS' if not bad else f'FAIL ({len(bad)})')
asyncio.run(main())
