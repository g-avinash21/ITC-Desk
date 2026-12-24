# Opening the page and visiting every tab makes no request to the assistant (127.0.0.1:8080); its status says
# "Not checked yet" without an error, and the privacy badge is drawn from the saved address alone. The only request
# allowed on its own is the Tally link's ping (127.0.0.1:9190/itc-link). Clicking Test does contact the assistant.
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(); errs = []; net = []
        await ctx.add_init_script("try { localStorage.setItem('r42_ai', JSON.stringify({ url: 'http://127.0.0.1:8080', model: 'x' })); } catch (e) {}")
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('request', lambda r: (not r.url.startswith(('file:', 'data:', 'blob:'))) and net.append(r.url))
        await pg.route('**/*', lambda route: route.abort() if not route.request.url.startswith(('file:', 'data:', 'blob:')) else route.continue_())
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(1500)
        n = await pg.evaluate("document.querySelectorAll('[role=tab]').length")
        for i in range(n):
            await pg.evaluate(f"document.querySelectorAll('[role=tab]')[{i}].click()"); await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(1500)
        st = await pg.evaluate("[($('ai_status') || {}).textContent || '', ($('ai_status') || {}).style.color, ($('privBadge') || {}).textContent || '', ($('ai_url') || {}).value]")
        before = list(net)
        await pg.evaluate("aiTest()"); await pg.wait_for_timeout(800)
        ai_open = [u for u in before if ':8080' in u]; other = [u for u in before if ':8080' not in u and '127.0.0.1:9190/itc-link/' not in u]
        tested = any(':8080' in u for u in net[len(before):])
        ok = not ai_open and not other and 'not checked yet' in st[0].lower() and 'bad' not in (st[1] or '') and st[3] == 'http://127.0.0.1:8080' and ': on' in st[2].lower() and tested and not errs
        print('requests on opening and tabs:', sorted(set(before)), '| status', st, '| Test contacts the assistant:', tested, '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
