import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        r=await pg.evaluate("""async()=>{window.svYmd=x=>{const M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],y=t=>{const m=x.match(new RegExp('<'+t+' TYPE="Date">(\\\\d+)-([A-Z][a-z]{2})-(\\\\d{4})<'));return m?m[3]+String(M.indexOf(m[2])+1).padStart(2,'0')+m[1].padStart(2,'0'):null},a=y('SVFROMDATE'),b=y('SVTODATE');return a&&b?[a+b,a,b]:null};
          const log=[]; let n=0;
          // mock Tally: the 2nd slice of May runs out of time once; Tally then needs 1 ping to come back
          window.linkFetch=async(path,xml,ms)=>{ n++;
            const sv=(window.svYmd(xml)||[]).slice(1).join('-'), ping=/ITCDeskPing/.test(xml);
            log.push(ping?'ping':sv);
            if(sv==='20210505-20210508') throw new Error('Tally did not answer within 5 minutes. It may be busy');
            const vs = sv && sv.slice(0,8)===sv.slice(9) ? `<VOUCHER><DATE>${sv.slice(0,8)}</DATE><VOUCHERTYPENAME>Sales</VOUCHERTYPENAME></VOUCHER>` : '';
            return {ok:true,status:200,buf:new TextEncoder().encode('<ENVELOPE><COLLECTION>'+vs+'</COLLECTION></ENVELOPE>')}; };
          window.pause=async()=>{};
          $('FY').value='2021'; buildMonths(); buildPeriodDropdown('May 2021'); const M=autoMonth();
          const V=await autoVouchers({name:'Y Co',port:1},M);
          return {V:V.length, log, busy:[...TALLY_BUSY]};
        }""")
        print(r); print(errs); await b.close()
asyncio.run(main())
