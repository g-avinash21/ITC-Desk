import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(600)
        for case,(c2a,c2b) in {'annual higher':(0,5176),'annual lower':(5176,0)}.items():
            r=await pg.evaluate(f"""()=>{{ $('FY').value='2022'; buildMonths();
              for(let k=0;k<12;k++){{ const set=(f,v)=>{{const e=$('m'+k+'_'+f); if(e) e.value=v;}};
                set('a', k<6?100000:300000); set('c', k<6?80000:20000); set('b',0); set('e',0);
                const c2 = k===0?{c2a}:(k===11?{c2b}:0); set('T',c2); set('T1',0);set('T2',0);set('T3',0);set('T4',0);set('Tc',0); }}
              calcAll(); showTab(3);
              const t=$('res2').innerText; return [t.match(/Total DRC-03 payable[^\\n]*\\n?[^\\n]*/)?.[0], t.match(/Audit Note:[^\\n]*/)?.[0].slice(0,230), t.match(/Net Annual True-Up[^\\n]*/)?.[0]]; }}""")
            print(case, r)
        print(errs); await b.close()
asyncio.run(main())
