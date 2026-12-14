# Small fixes from the v1.0.23 review, each checked on made-up data:
# 1. Save as PDF says "Saved" only once the file is written; if pdfmake fails later, the print window opens instead
# 2. Amounts written the way Tally and Excel show negatives, (-)1,234.00 and (1,234.00), and with Rs. or INR, are read
# 3. A dropped CSV that the reader trips on still finishes the drop (the earlier import is put back), not a stuck page
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""async () => {
          const out = {}; const said = []; const n0 = window.notify; window.notify = m => said.push(m);
          // 1
          loadSep2026TallyDemo(); let printed = 0; const pr0 = window.printReport; window.printReport = () => { printed++; };
          const cp = pdfMake.createPdf; pdfMake.createPdf = () => ({ download: () => Promise.reject(new Error('font missing')) });
          said.length = 0; savePdfReport(); await new Promise(r => setTimeout(r, 100));
          out.pdf = { said: said.slice(), printed };
          pdfMake.createPdf = cp; window.printReport = pr0;
          // 2
          out.nums = ['(-)1,234.50', '(1,234.50)', 'Rs. 1,23,456.00', '1,234.00 INR', '-500', '1,234.00 Cr', '(-)200.00 Dr', '', 'abc', 12.5].map(cleanNum);
          // 3
          const keep = importedRows.length;
          const t0 = window.parseTallySheetRows; window.parseTallySheetRows = () => { throw new Error('bad row'); };
          await new Promise(res => { window._afterUpload = res; processUploadedFiles([new File(['a,b\\n1,2'], 'broken.csv', { type: 'text/csv' })]); setTimeout(res, 1500); });
          window.parseTallySheetRows = t0;
          out.drop = { rows: importedRows.length, keep, banner: ($('importStatusBanner') || {}).innerText || '' };
          window.notify = n0;
          return out;
        }""")
        pdf_ok = not any(s.startswith('Saved') for s in r['pdf']['said']) and r['pdf']['printed'] == 1 and any('Could not write the PDF' in s for s in r['pdf']['said'])
        nums_ok = r['nums'] == [-1234.5, -1234.5, 123456, 1234, -500, 1234, 200, 0, 0, 12.5]
        drop_ok = r['drop']['rows'] == r['drop']['keep'] and r['drop']['keep'] > 0
        print('pdf', r['pdf'], '| numbers', r['nums'], '| drop', r['drop']['rows'], 'of', r['drop']['keep'], '| errors', errs[:2])
        print('PASS' if pdf_ok and nums_ok and drop_ok and not errs else 'FAIL'); await b.close()
asyncio.run(main())
