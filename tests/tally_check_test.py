import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(accept_downloads=True); pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://'+__import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","index.html"))+''); await pg.wait_for_timeout(500)
        await pg.evaluate("""()=>{
          AUTO.companies=[{name:'Sample Traders Pvt Ltd',port:9000,sel:true,from:'20210401',to:'20220331'}]; AUTO.ports=[9000];
          let free=true;
          window.tallyAsk=async(port,xml,label)=>{ AUTO.log.push({step:label,ms:5,bytes:100,ok:free}); if(!free) throw new Error('timeout'); return new DOMParser().parseFromString('<X/>','text/xml'); };
          window.autoLedgers=async()=>{AUTO.log.push({step:'ledgers',ms:900,bytes:50000,ok:true}); return {'purchase':{name:'Purchase',prim:'purchase accounts',head:null},'cgst':{name:'CGST',prim:'duties & taxes',head:'c'},'ravi "kumar"':{name:'Ravi "Kumar"',prim:'sundry creditors',head:null,party:true}};};
          window.autoVoucherTypes=async()=>({purchase:'Purchase',sales:'Sales'});
          window.autoVouchers=async()=>[{type:'Purchase',lines:[{led:'Purchase',amt:-1000},{led:'CGST',amt:-25},{led:'Ravi "Kumar"',amt:1025}],inv:[{item:'Rice GTS Bullet',tax:'Taxable',amt:1000}]},{type:'Sales',lines:[],inv:[{item:'Loose rice',tax:'Exempt',amt:500}]}];
          window.tallyPing=async()=>free; window.autoRule37=async()=>{ free=false; throw new Error('Tally: Bad formula "Ravi Kumar"'); };
          window.autoCapitalGoods=async()=>({assets:[],notes:[]});
        }""")
        async with pg.expect_download() as d:
            await pg.evaluate("autoTallyCheck()")
        dl=await d.value; path=await dl.path(); txt=open(path).read()
        print('leaks:', [w for w in ['Ravi','Kumar','Rice GTS','Loose'] if w in txt])
        r=json.loads(txt); c=r['companies'][0]
        print(c['company'], c.get('stoppedHere'), [(s['label'], s['ok'], s['tallyAnswersAfter']) for s in c['steps']])
        print(c['steps'][2]['samplePurchase'], c['steps'][2]['stockLineTaxability'], c['steps'][3]['error'])
        print(await pg.inner_text('#auto_status'), errs); await b.close()
asyncio.run(main())
