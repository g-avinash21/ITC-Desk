import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        r=await pg.evaluate("""async()=>{
          const n={L:0,VT:0,V:0,cg:0,r37:0,wait:0,fail:0};
          window.autoLedgers=async()=>{n.L++; return {'purchase':{name:'Purchase',prim:'purchase accounts',head:null}};};
          window.autoVoucherTypes=async()=>{n.VT++; return {purchase:'Purchase'};};
          window.autoVouchers=async(c,M)=>{n.V++; if(M.label.startsWith('May') && !n.fail){n.fail++; throw new Error('connection reset');} return [];};
          window.autoGstr3b=async()=>{n.g3b=(n.g3b||0)+1; return null;}; window.autoVerifyBooks=async()=>{n.books=(n.books||0)+1; return {ok:true,ledgers:1};};
          window.autoCapitalGoods=async()=>{n.cg++; return {assets:[],notes:[]};};
          window.autoRule37=async()=>{n.r37++; return {bills:[],notes:[]};};
          window.tallyPing=async()=>{n.wait++; return true;};
          $('FY').value='2021'; buildMonths(); AUTO.companies=[{name:'Y Co',port:1,sel:true}]; yrSync(); $('yr_co').value='0'; $('yr_fy').value='2021';
          await yearFromTally(); return [n, $('yearTallyMsg').textContent.slice(0,120), AUTO.yr];
        }""")
        print(r); print(errs); await b.close()
asyncio.run(main())
