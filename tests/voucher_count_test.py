import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        r=await pg.evaluate("""async()=>{window.svYmd=x=>{const M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],y=t=>{const m=x.match(new RegExp('<'+t+' TYPE="Date">(\\\\d+)-([A-Z][a-z]{2})-(\\\\d{4})<'));return m?m[3]+String(M.indexOf(m[2])+1).padStart(2,'0')+m[1].padStart(2,'0'):null},a=y('SVFROMDATE'),b=y('SVTODATE');return a&&b?[a+b,a,b]:null};
          const log=[]; const per={3:2000,4:700,5:700,6:10,20:5}; let dropDay=null, countForm='d-MMM-yy';
          window.linkFetch=async(path,xml)=>{
            let body='';
            if(/ITCDeskCnt"/.test(xml)||/NAME="ITCDeskCnt"/.test(xml)){ log.push('count');
              body=Object.entries(per).map(([d,n])=>countForm==='ymd'?`<OBJ><DATE>202105${String(d).padStart(2,'0')}</DATE><COUNT>${n}</COUNT></OBJ>`:`<ITCDESKCNT><DATE>${d}-May-21</DATE><COUNT> ${n}</COUNT></ITCDESKCNT>`).join('');
            } else if(/ITCDeskPing/.test(xml)) body='<COMPANY NAME="Y"/>';
            else { const m=window.svYmd(xml); log.push(m[1].slice(6)+'-'+m[2].slice(6));
              const a=+m[1].slice(6), z=+m[2].slice(6);
              for(let d=a; d<=z; d++){ let n=per[d]||0; if(d===dropDay) n-=1; for(let i=0;i<n;i++) body+=`<VOUCHER><DATE>202105${String(d).padStart(2,'0')}</DATE><VOUCHERTYPENAME>Sales</VOUCHERTYPENAME></VOUCHER>`; } }
            return {ok:true,status:200,buf:new TextEncoder().encode('<ENVELOPE><COLLECTION>'+body+'</COLLECTION></ENVELOPE>')}; };
          window.pause=async()=>{};
          $('FY').value='2021'; buildMonths(); buildPeriodDropdown('May 2021'); const M=autoMonth();
          const V1=await autoVouchers({name:'Y',port:1},M); const r1={n:V1.length, req:[...log], check:V1.countCheck};
          log.length=0; dropDay=5; countForm='ymd';
          const V2=await autoVouchers({name:'Y',port:1},M); const r2={n:V2.length, req:[...log], check:V2.countCheck};
          log.length=0; window.linkFetch=(f=>async(path,xml)=>{ if(/NAME="ITCDeskCnt"/.test(xml)) throw new Error('Tally: unknown'); return f(path,xml); })(window.linkFetch);
          const V3=await autoVouchers({name:'Y',port:1},M); const r3={n:V3.length, req:log.slice(0,12), check:V3.countCheck};
          return {r1,r2,r3};
        }""")
        for k,v in r.items(): print(k, v)
        print(errs); await b.close()
asyncio.run(main())
