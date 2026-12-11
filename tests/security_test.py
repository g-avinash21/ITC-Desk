# Text from Tally or a file (ledger, party, item, company names, GSTIN, Tally's error messages, a saved working)
# must never run as code in the page; copying must not claim success when the clipboard refuses.
import asyncio, os
from playwright.async_api import async_playwright
P = lambda tag: f'<img src=x data-t="{tag}" onerror="(window.__x=window.__x||[]).push(this.dataset.t)">'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        await pg.evaluate("window.print = () => {};")
        # the probe itself works
        await pg.evaluate("""(h) => { const d = document.createElement('div'); document.body.appendChild(d); d.innerHTML = h; }""", P('probe'))
        await pg.wait_for_timeout(200); probe = await pg.evaluate("(window.__x || []).slice()"); await pg.evaluate("window.__x = []")
        rows = [dict(date='2026-09-05', party=P('party'), ledger=P('ledger'), taxable=1000, igst=0, cgst=90, sgst=90, in2B=True, bucket='C2', how='auto', why=P('why'), inv=P('inv'), check=True),
                dict(date='2026-09-06', party=P('party2'), ledger=P('ledger2'), taxable=1000, igst=0, cgst=90, sgst=90, in2B=False, bucket='T4', how='auto', why=P('why2'), rcm=True)]
        await pg.evaluate("""(rows) => { $('meta_name').value = rows[0].party; importedRows = rows; $('imp_31a').value = 800000; $('imp_31c').value = 200000; pushImportToCalculator(false); }""", rows)
        await pg.evaluate("""(n) => { AUTO.companies = [{ name: n, port: 9000, gstin: n, sel: true, st: ['bad', 'Failed: ' + n] }]; autoRenderCompanies();
          AUTO.results = [{ name: n, gstin: n, month: n, error: n, at: '' }, { name: n, gstin: n, month: n, notes: [n], checkNames: [n], rev: 1, T: 1, a31: 1, c31: 1, vch: 0, state: collectState(), autoState: collectState(), maths: { ok: true } }];
          autoRenderResults(); try { yrSync(); } catch (e) {} }""", P('company'))
        n = await pg.evaluate("document.querySelectorAll('[role=tab]').length")
        for i in range(n):
            await pg.evaluate(f"document.querySelectorAll('[role=tab]')[{i}].click()"); await pg.wait_for_timeout(120)
        for fn in ['printReport', 'renderImporterTable']:
            await pg.evaluate(f"(typeof {fn} === 'function') && {fn}()"); await pg.wait_for_timeout(200)
        fired = sorted(set(await pg.evaluate("window.__x || []")))
        # clipboard refused: the message must not say "copied"
        msg = await pg.evaluate("""async () => { Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('denied')) }, configurable: true });
          document.execCommand = () => false; window.prompt = () => null; let said = ''; const n0 = window.notify; window.notify = m => { said = m; };
          await copyToClipboard('abc', 'Vouchers copied.'); window.notify = n0; return said; }""")
        ok = probe == ['probe'] and not fired and 'copied' not in msg.lower() and not errs
        print('probe', probe, '| code ran from', fired or 'nowhere', '| refused copy says:', msg, '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
