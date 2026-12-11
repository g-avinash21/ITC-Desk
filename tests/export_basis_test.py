import asyncio, sys
from playwright.async_api import async_playwright
F = sys.argv[1] if len(sys.argv) > 1 else __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'index.html'))
JS=open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'evidence_test.py')).read().split('JS = r"""')[1].split('"""')[0]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(accept_downloads=True); pg=await ctx.new_page(); errs=[]
        pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://'+F); await pg.wait_for_timeout(600)
        await pg.evaluate(JS)
        async with pg.expect_download() as d: await pg.evaluate("exportExcel()")
        path = await (await d.value).path()
        import openpyxl, shutil; shutil.copy(path, "/tmp/x.xlsx"); wb = openpyxl.load_workbook("/tmp/x.xlsx"); print(wb.sheetnames)
        ws = wb['Basis of working']; print([[c.value for c in r] for r in ws.iter_rows(max_row=7)])
        print([c.value for c in wb['Ledgers'][1]])
        await pg.evaluate("printReport()"); await pg.wait_for_timeout(300)
        html = await pg.evaluate("document.getElementById('printReport').innerText")
        assert not any('ICAI' in str(c.value or '') for ws_ in wb for r_ in ws_.iter_rows() for c in r_), 'ICAI text in the Excel export'
        assert 'Basis of working' not in html and 'Basis of working' in wb.sheetnames and not errs, errs  # kept in Excel, left out of the PDF (v1.0.20)
        print('PASS'); await b.close()
asyncio.run(main())
