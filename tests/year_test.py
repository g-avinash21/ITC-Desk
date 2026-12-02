import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'index.html')) + ''); await pg.wait_for_timeout(600)
        r=await pg.evaluate("""async()=>{
          $('FY').value='2021'; buildPeriodDropdown('Full Year FY 2021-22'); buildMonths(); $('meta_name').value='Year Co';
          window.autoRunOne = async (c) => {
            const d=parsePeriodDate(); const iso=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-05`;
            importedRows=[{date:iso,party:'P',ledger:'Shop Rent',taxable:10000,igst:0,cgst:900,sgst:900,in2B:true,bucket:'C2',how:'auto'},
                          {date:iso,party:'Q',ledger:'GST Purchase @ 5%',taxable:100000,igst:0,cgst:2500,sgst:2500,in2B:true,bucket:'T4',how:'auto'}];
            impTurnoverAnnual=false; $('imp_31a').value=800000; $('imp_31b').value=''; $('imp_31c').value=200000; $('imp_31e').value='';
            imp3B={b1:{i:0,c:150,s:150,z:0}};
            pushImportToCalculator(false);
            return { name:c.name, vch:2, state: collectState(), checkNames:[], notes:['ok'] };
          };
          const res = await autoRunYear({name:'Year Co', port:9000});
          return { period: $('meta_period').value, rows: importedRows.length, T: _calc1.T, C2: _calc1.C2, E: _calc1.E, F: _calc1.F, rev: _calc1.rev4B1, filed: $('ann_filed').value, m0a: $('m0_a').value, m5c: $('m5_c').value, yrTot: (document.getElementById('tot')||{}).textContent, m11T: $('m11_T').value, vch: res.vch, month: res.month };
        }""")
        print(r); print(errs)
        await b.close()
asyncio.run(main())
