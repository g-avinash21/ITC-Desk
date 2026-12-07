import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1400,'height':900}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        dlg=[]
        async def ond(d): dlg.append(d.message[:90]); await d.accept()
        pg.on('dialog', lambda d: asyncio.ensure_future(ond(d)))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        await pg.evaluate("showTab(3)")
        # quote handling
        print(await pg.evaluate("[tdlOkName('Sample Agro Food\"s'), tdlStr('A\"b'), tdlOkName('K.S. Sample Traders')]"))
        await pg.select_option('#yr_fy','2022')
        r=await pg.evaluate("""async()=>{
          window.autoConnect = async()=>{ AUTO.companies=[{name:'Sample Traders, 2021-2022',port:9000,from:'20210401',to:'20220331',gstin:'29AAAAA0000A1Z5',sel:true},{name:'Other Co',port:9000,sel:true}]; AUTO.ports=[9000]; };
          await yrFind(); $('yr_co').value='0'; $('yr_fy').value='2022'; yrPickFy();
          window.autoWaitTally=async()=>true; window.autoRunOne = async (c) => { await new Promise(r=>setTimeout(r,150)); astepSet(2); await new Promise(r=>setTimeout(r,150)); const d=parsePeriodDate(); const iso=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-05`;
            importedRows=[{date:iso,party:'P',ledger:'Shop Rent',taxable:10000,igst:0,cgst:900,sgst:900,in2B:true,bucket:'C2',how:'auto'}];
            impTurnoverAnnual=false; $('imp_31a').value=800000; $('imp_31c').value=200000; imp3B={b1:{i:0,c:150,s:150,z:0}};
            pushImportToCalculator(false); return { name:c.name, port:c.port, vch:1, state: collectState(), checkNames:[], notes:[] }; };
          window.__p = yearFromTally(); return 1; }""")
        await pg.wait_for_timeout(1100)
        print('mid:', await pg.evaluate("[$('yr_num').textContent, $('yr_now').textContent, $('yr_sub').textContent, $('yr_prog').classList.contains('hide'), $('yr_bar').style.strokeDashoffset]"))
        await pg.screenshot(path='yr4.png', clip={'x':0,'y':300,'width':1400,'height':300})
        await pg.evaluate("YR.req = Date.now()-75000; yrDraw()")
        print('stuck:', await pg.evaluate("[$('yr_prog').classList.contains('stuck'), $('yr_wait').textContent.slice(0,60)]"))
        await pg.screenshot(path='yr5.png', clip={'x':0,'y':300,'width':1400,'height':300})
        await pg.evaluate("window.__p")
        print('end:', await pg.evaluate("[$('meta_period').value, _calc1.rev4B1, $('yr_prog').classList.contains('hide'), $('yearTallyMsg').textContent.slice(0,70)]"))
        print('dialogs', dlg, 'errors', errs); await b.close()
asyncio.run(main())
