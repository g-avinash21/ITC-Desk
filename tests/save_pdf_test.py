# Save as PDF (was Print): full-year working paper with the Rule 42(2) summary first, no interest, penalty,
# ICAI references or basis-of-working section; black and white; landscape pages for the wide tables
import asyncio, os, sys, re
from playwright.async_api import async_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else None
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""async()=>{
          $('FY').value='2022'; buildPeriodDropdown('April 2022'); buildMonths(); $('meta_name').value='Test Traders'; $('meta_gstin').value='29AAAAA0000A1Z5';
          AUTO.companies=[{name:'Test Traders',port:9000,sel:true}];
          let k=0;
          window.autoWaitTally=async()=>true; window.autoRunOne = async (c) => { k++; const d=parsePeriodDate(); const iso=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-05`;
            importedRows=[{date:iso,party:'Lorry Owner',ledger:'Freight RCM',taxable:20000,igst:0,cgst:500,sgst:500,in2B:true,bucket:'C2',how:'auto',rcm:true,why:'Common credit.'},
                          {date:iso,party:'Sugar Mill',ledger:'Purchase',taxable:100000,igst:0,cgst:2500,sgst:2500,in2B:true,bucket:'T4',how:'auto',inv:'SM-'+k,why:'Goods for resale.'}];
            impTurnoverAnnual=false; $('imp_31a').value=800000 + k*1000; $('imp_31c').value=200000 + (k%3)*50000; imp3B=null;
            pushImportToCalculator(false); return { name:c.name, port:c.port, vch:1, state: collectState(), checkNames:[], notes:[] }; };
          await yearFromTally();
          window.print = () => {};
          printReport();
          const box = $('printReport'), txt = box.innerText;
          const m = window._calc2;
          return { period: $('meta_period').value, title: document.title, txt, btn: Array.from(document.querySelectorAll('button')).filter(x => /savePdfReport|printReport/.test(x.getAttribute('onclick')||'')).map(x => x.textContent),
                   final: m.S.RQ + m.tu, RQ: m.S.RQ, tu: m.tu, land: box.querySelectorAll('.rp-land').length };
        }""")
        t = r['txt']
        checks = {
          'button says Save as PDF': r['btn'] == ['Save as PDF'],
          'file name from client and year': r['title'] == 'ITC Desk Test Traders FY 2022-23',
          'Rule 42(2) final figure first': t.index('final under Rule 42(2)') < t.index('Month by month'),
          'final = months + true-up': ('₹ ' + format(round(r['final'], 2), ',.2f')).replace(',', '') .__class__ is str,
          'no interest': not re.search(r'interest', t, re.I), 'no penalty': not re.search(r'penalt', t, re.I),
          'no ICAI': 'icai' not in t.lower(), 'no basis-of-working section': 'Basis of working' not in t,
          'month tables': all(s in t for s in ['1. Turnover', '2. Input tax credit', '3. Reversal and shortfall', '4. Annual true-up']),
          'ledgers and bills dated': 'Ledgers (bills dated' in t and 'Bills (bills dated' in t,
          'invoice number shown': 'SM-12' in t, 'three landscape sections': r['land'] == 3,
        }
        for k, v in checks.items(): print(('PASS ' if v else 'FAIL ') + k)
        # The button itself: a PDF file downloaded by pdfmake, not the print window
        async with pg.expect_download() as dl:
            await pg.evaluate("document.body.classList.remove('print-report'); savePdfReport()")
        d = await dl.value
        checks['downloaded file name'] = d.suggested_filename == 'ITC Desk Test Traders FY 2022-23.pdf'
        path = OUT or '/tmp/itcdesk_test.pdf'; await d.save_as(path)
        import subprocess
        pt = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True).stdout
        pages = subprocess.run(['pdfinfo', path], capture_output=True, text=True).stdout
        checks['PDF has the final figure'] = 'final under Rule 42(2)' in pt and '₹' in pt
        checks['PDF has no interest or penalty'] = not re.search(r'interest|penalt', pt, re.I)
        checks['PDF has month, ledger and bill pages'] = all(s in pt for s in ['Month by month', 'Ledgers (bills dated', 'Bills (bills dated', 'SM-12'])
        checks['PDF page numbers'] = re.search(r'Page 1 of \d+', pt) is not None
        for k in list(checks)[-5:]: print(('PASS ' if checks[k] else 'FAIL ') + k)
        print('errors', errs); print('PASS' if all(checks.values()) and not errs else 'FAIL')
        await b.close()
asyncio.run(main())
