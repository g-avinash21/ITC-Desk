import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'index.html')) + ''); await pg.wait_for_timeout(600)
        print('auto step1 has Full Year:', await pg.evaluate("autoPeriodSync(); Array.from($('auto_per').options).some(o=>/Full Year/.test(o.value))"))
        await pg.evaluate("showTab(3); yearFromTally()"); print('no tally msg:', (await pg.inner_text('#yearTallyMsg'))[:60])
        r=await pg.evaluate("""async()=>{
          $('FY').value='2021'; buildPeriodDropdown('September 2021'); buildMonths();
          AUTO.companies=[{name:'Year Co',port:9000,sel:true}];
          window.autoWaitTally=async()=>true; window.autoRunOne = async (c) => { const d=parsePeriodDate(); const iso=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-05`;
            importedRows=[{date:iso,party:'P',ledger:'Shop Rent',taxable:10000,igst:0,cgst:900,sgst:900,in2B:true,bucket:'C2',how:'auto'}];
            impTurnoverAnnual=false; $('imp_31a').value=800000; $('imp_31c').value=200000; imp3B={b1:{i:0,c:150,s:150,z:0}};
            pushImportToCalculator(false); return { name:c.name, port:c.port, vch:1, state: collectState(), checkNames:[], notes:[] }; };
          await yearFromTally();
          return { period: $('meta_period').value, rev: _calc1.rev4B1, msg: $('yearTallyMsg').textContent.slice(0,80), tab3: !$('p3').classList.contains('hide'), periodOk: AUTO.periodOk };
        }""")
        print(r, errs); await b.close()
asyncio.run(main())
