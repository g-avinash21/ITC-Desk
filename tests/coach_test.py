import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1300,'height':900}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://' + __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'index.html')) + ''); await pg.wait_for_timeout(600); await pg.evaluate("localStorage.setItem('itcdesk_coach','1')")
        await pg.evaluate("""()=>{ flowSetMode('manual'); showTab(0); $('meta_name').value='Test Co'; importedRows=[
          {date:'2026-10-01',party:'Ramesh',ledger:'Shop Rent',taxable:50000,cgst:4500,sgst:4500,in2B:true,bucket:'C2',how:'auto'},
          {date:'2026-10-02',party:'Cash',ledger:'Freight Charges - RCM',taxable:9660,cgst:241.5,sgst:241.5,in2B:true,bucket:'C2',rcm:true,how:'auto'},
          {date:'2026-10-03',party:'Ravi',ledger:'GST Purchase @ 5%',taxable:100000,cgst:2500,sgst:2500,in2B:true,bucket:'T4',how:'auto'}];
          $('imp_31a').value=800000; $('imp_31c').value=200000; renderImporterTable(); pushImportToCalculator(false); }""")
        keys=await pg.evaluate("window._ledgerKeys"); print(keys)
        ri=keys.index('shop rent'); fi=keys.index('freight charges - rcm')
        await pg.evaluate(f"coachOpen({ri})"); print('nature', await pg.evaluate("COACH.a.nature"))
        await pg.evaluate("coachSet('own','y')"); t=await pg.inner_text('#coachDlg'); print('OWN:', 'owns these premises' in t, 'Use this bucket' in t)
        await pg.evaluate("coachSet('own','n'); coachSet('use','C2'); coachSetR('lreg','n'); coachSetR('treg','y'); coachSetR('comp','n'); coachSetR('dt','y')")
        t=await pg.inner_text('#coachDlg'); print('RENT:', 'Reverse charge is due, but Tally does not mark' in t, 'already has this ledger in C2' in t)
        
        await pg.evaluate("coachClose()")
        await pg.evaluate(f"coachOpen({fi})"); print('nature2', await pg.evaluate("COACH.a.nature"))
        await pg.evaluate("coachSetR('cn','n'); coachSet('use','T2')")
        t=await pg.inner_text('#coachDlg'); print('FREIGHT:', 'not valid as it stands' in t, 'Exempt' in t)
        before=await pg.evaluate("_calc1.rev4B1")
        await pg.evaluate("coachApply()"); await pg.wait_for_timeout(200)
        print('applied bucket', await pg.evaluate("importedRows[1].bucket"), 'rev', before, '->', await pg.evaluate("_calc1.rev4B1"))
        await pg.evaluate(f"coachOpen({fi})"); print('remembered', await pg.evaluate("JSON.stringify(COACH.a)"))
        print(errs); await b.close()
asyncio.run(main())
