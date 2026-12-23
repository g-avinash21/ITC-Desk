import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        r=await pg.evaluate("""async()=>{window.svYmd=x=>{const M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],y=t=>{const m=x.match(new RegExp('<'+t+' TYPE="Date">(\\\\d+)-([A-Z][a-z]{2})-(\\\\d{4})<'));return m?m[3]+String(M.indexOf(m[2])+1).padStart(2,'0')+m[1].padStart(2,'0'):null},a=y('SVFROMDATE'),b=y('SVTODATE');return a&&b?[a+b,a,b]:null};
          const reqs=[]; const empty=new DOMParser().parseFromString('<ENVELOPE><COLLECTION/></ENVELOPE>','text/xml');
          window.tallyAsk=async(port,xml,label)=>{ reqs.push({label, sv:(window.svYmd(xml)||[]).slice(1).join('-'), f:(xml.match(/NAME="ITCDeskQF">(.{0,90})/)||[])[1]}); return empty; };
          const c={name:'Y Co',port:1};
          await autoVchWhere(c,'NOT $IsCancelled','cg',1000,new Date(2017,3,1),new Date(2022,1,28));
          const cg=reqs.splice(0);
          await autoVchWhere(c,'NOT $IsCancelled','r37',1000,new Date(2021,9,13),new Date(2021,11,31));
          const r37=reqs.splice(0);
          $('FY').value='2021'; buildMonths(); buildPeriodDropdown('May 2021'); const M=autoMonth();
          try{ await autoVouchers(c,M);}catch(e){}
          const mv=reqs.splice(0).filter(x=>/vouchers/.test(x.label));
          return {cg:[cg.length,cg[0],cg[cg.length-1]], r37:r37.map(x=>x.sv), month:[M.label, mv.map(x=>x.sv)]};
        }""")
        print(r)
        # timeout message
        msg=await pg.evaluate("""async()=>{ const f=window.fetch; window.fetch=(u,o)=>new Promise((res,rej)=>{o.signal.addEventListener('abort',()=>rej(new DOMException('signal is aborted without reason','AbortError')));}); try{ await linkFetch('/tally','x',300);}catch(e){ window.fetch=f; return e.message;} }""")
        print(msg); print(errs); await b.close()
asyncio.run(main())
