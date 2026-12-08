import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        dl=[]
        async def ond(d): dl.append(d.message[:70]); await d.accept()
        pg.on('dialog', lambda d: asyncio.ensure_future(ond(d)))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        r=await pg.evaluate("""async()=>{
          $('FY').value='2021'; buildMonths(); AUTO.companies=[{name:'Y Co',port:1,sel:true}]; yrSync(); $('yr_co').value='0'; $('yr_fy').value='2021';
          const seen=[]; let failMay=true;
          window.autoWaitTally=async()=>true;
          window.autoRunOne=async(c)=>{ const d=parsePeriodDate(); const lbl=FULL_MONTHS[(d.getMonth()+9)%12]; seen.push(lbl);
            if(lbl==='May' && failMay) throw new Error('Tally did not answer within 5 minutes');
            const iso=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-05';
            importedRows=[{date:iso,party:'P',ledger:'Shop Rent',taxable:10000,igst:0,cgst:900,sgst:900,in2B:true,bucket:'C2',how:'auto'}];
            $('imp_31a').value=800000; $('imp_31c').value=200000; imp3B={b1:{i:0,c:150,s:150,z:0}};
            pushImportToCalculator(false); return {name:c.name,port:1,vch:1,state:collectState(),checkNames:[],notes:[]}; };
          await yearFromTally(); const first=[...seen], msg1=$('yearTallyMsg').textContent.slice(0,80);
          seen.length=0; failMay=false;
          await yearFromTally();
          return {first, msg1, second:[...seen], rev:_calc1.rev4B1, filed:$('ann_filed')&&$('ann_filed').value, kept: AUTO.yrDone};
        }""")
        print(r); print(dl); print(errs); await b.close()
asyncio.run(main())
