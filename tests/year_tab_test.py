import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1500,'height':900}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(600)
        await pg.evaluate("showTab(3)")
        print('flowbar hidden:', await pg.evaluate("getComputedStyle($('flowbar')).display"))
        print('yr_fy options:', await pg.evaluate("Array.from($('yr_fy').options).map(o=>o.text).join('|')"))
        await pg.evaluate("yearFromTally()"); print('no find msg:', await pg.inner_text('#yearTallyMsg'))
        await pg.select_option('#yr_fy','2021')
        print('top FY now:', await pg.evaluate("$('FY').value"))
        r=await pg.evaluate("""async()=>{
          window.autoConnect = async()=>{ AUTO.companies=[{name:'A Co',port:9000,gstin:'29AAAAA0000A1Z5',sel:true},{name:'Year Co',port:9000,gstin:'29BBBBB0000B1Z5',sel:true}]; AUTO.ports=[9000]; };
          await yrFind(); const m1=$('yearTallyMsg').textContent; const opts=Array.from($('yr_co').options).map(o=>o.text);
          await yearFromTally(); const m2=$('yearTallyMsg').textContent;
          $('yr_co').value='1';
          window.autoWaitTally=async()=>true; window.autoRunOne = async (c) => { const d=parsePeriodDate(); const iso=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-05`;
            importedRows=[{date:iso,party:'P',ledger:'Shop Rent',taxable:10000,igst:0,cgst:900,sgst:900,in2B:true,bucket:'C2',how:'auto'}];
            impTurnoverAnnual=false; $('imp_31a').value=800000; $('imp_31c').value=200000; imp3B={b1:{i:0,c:150,s:150,z:0}};
            pushImportToCalculator(false); return { name:c.name, port:c.port, vch:1, state: collectState(), checkNames:[], notes:[] }; };
          await yearFromTally();
          return { m1, opts, m2, period: $('meta_period').value, rev: _calc1.rev4B1, msg: $('yearTallyMsg').textContent.slice(0,90), tab3: !$('p3').classList.contains('hide'), go: $('yr_go').disabled, filed: $('ann_filed') && $('ann_filed').value };
        }""")
        print(r)
        await pg.screenshot(path='yr.png', clip={'x':0,'y':150,'width':1500,'height':420})
        print('errors', errs); await b.close()
asyncio.run(main())
