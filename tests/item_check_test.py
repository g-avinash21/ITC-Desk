import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        print('coach:', await pg.evaluate("[coachNatureGuess('Brokerage & Commission-Gst Paid'), coachNatureGuess('Directors Sitting Fees'), coachNatureGuess('Commission to Director'), coachNatureGuess('Brokerage & Commission-IGST Paid')]"))
        print('sim:', await pg.evaluate("[itemSimilar('Rice GTS Bullet(25kg)','GTS Bullet Rice Loose'), itemSimilar('Rice GTS Bullet(25kg)','Rice Sona Masoori Loose'), itemSimilar('Sugar S-30 (50kgs)','Sugar S-30 Loose'), itemSimilar('Dry Coconut(25kg)','Dry Coconut Loose'), itemSimilar('Rice Basmati India Gate(25kg)','Rice Basmati Loose')]"))
        r=await pg.evaluate("""async()=>{
          $('FY').value='2021'; buildMonths(); AUTO.companies=[{name:'Y Co',port:1,sel:true}]; yrSync(); $('yr_co').value='0'; $('yr_fy').value='2021';
          let k=0; window.autoWaitTally=async()=>true; window.autoRunOne = async(c)=>{ k++; const d=parsePeriodDate(); const iso=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-05';
            const rows=[{date:iso,party:'P',ledger:'Purchase',taxable:10000,igst:0,cgst:250,sgst:250,in2B:true,bucket:'T4',how:'auto',items:[{n:'Rice GTS Bullet(25kg)'}]},
                        {date:iso,party:'Q',ledger:'Purchase',taxable:5000,igst:0,cgst:0,sgst:0,noTax:true,in2B:true,bucket:'T4',how:'auto'},
                        {date:iso,party:'P',ledger:'Purchase',taxable:4000,igst:0,cgst:100,sgst:100,in2B:true,bucket:'T4',how:'auto',items:[{n:'Sugar S-30 (50kgs)'}]}];
            const sales = k==1 ? {ex:{},tx:{'Rice GTS Bullet(25kg)':12000,'Sugar S-30 (50kgs)':5000}} : k==3 ? {ex:{'Sugar S-30 (50kgs)':800,'GTS Bullet Rice Loose':3000},tx:{'Rice GTS Bullet(25kg)':9000}} : {ex:{},tx:{'Rice GTS Bullet(25kg)':9000,'Sugar S-30 (50kgs)':900}};
            itemsMark(rows, sales); importedRows=rows;
            $('imp_31a').value=900; $('imp_31c').value=100; imp3B=null; pushImportToCalculator(false); return {itemSales:sales,name:c.name,port:1,vch:1,state:collectState(),checkNames:[],notes:[]}; };
          await yearFromTally(); const r=importedRows.find(x=>x.ledger==='Purchase'&&!x.noTax); return [r.bucket, r.check, String(r.why||r.autoWhy||JSON.stringify(Object.keys(r)))]; }""")
        print(r); print(errs); await b.close()
asyncio.run(main())
