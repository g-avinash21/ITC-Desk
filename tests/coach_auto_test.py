import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://' + __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'index.html')) + ''); await pg.wait_for_timeout(600); await pg.evaluate("localStorage.setItem('itcdesk_coach','1')")
        load="""()=>{ flowSetMode('manual'); showTab(0); $('meta_name').value='Test Co'; importedRows=[
          {date:'2026-10-01',party:'Ramesh',ledger:'Shop Rent',taxable:50000,cgst:4500,sgst:4500,in2B:true,bucket:'C2',how:'auto',pgstin:'29ABCDE1234F1Z5'},
          {date:'2026-10-02',party:'Cash',ledger:'Freight Charges - RCM',taxable:9660,cgst:241.5,sgst:241.5,in2B:true,bucket:'C2',rcm:true,how:'auto'}];
          $('imp_31a').value=800000; $('imp_31c').value=200000; renderImporterTable(); pushImportToCalculator(false); }"""
        await pg.evaluate(load)
        keys=await pg.evaluate("window._ledgerKeys"); ri=keys.index('shop rent'); fi=keys.index('freight charges - rcm')
        await pg.evaluate(f"coachOpen({ri})"); print('lreg from tally', await pg.evaluate("JSON.stringify(COACH.a)"))
        await pg.evaluate("coachClose()")
        await pg.evaluate(f"coachOpen({fi})"); await pg.evaluate("coachSetR('cn','n'); coachSet('use','T2'); coachSave(); coachClose(); renderImporterTable()")
        print('bucket before auto', await pg.evaluate("importedRows[1].bucket"))
        t=await pg.inner_text('#impLedgerSummary'); print('flag in summary', 'not valid as it stands' in t)
        await pg.evaluate("coachAutoToggle(true)"); await pg.wait_for_timeout(100)
        print('after auto on', await pg.evaluate("importedRows[1].bucket"))
        await pg.evaluate(load); print('re-read', await pg.evaluate("importedRows[1].bucket"), await pg.evaluate("importedRows[0].bucket"))
        await pg.evaluate("coachAutoToggle(false)"); await pg.evaluate(load); print('auto off re-read', await pg.evaluate("importedRows[1].bucket"))
        print(errs); await b.close()
asyncio.run(main())
