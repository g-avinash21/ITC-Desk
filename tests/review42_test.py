"""v1.0.42 full review: faults found and fixed. Made-up data only."""
import asyncio, os
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = r"""()=>{
 const o={}, L={'gst purchase 18.0%':{name:'GST Purchase 18.0%',prim:'purchase accounts',head:null},'gst purchase 5.0%':{name:'GST Purchase 5.0%',prim:'purchase accounts',head:null},'cgst':{name:'CGST',prim:'duties & taxes',head:'c'},'sgst':{name:'SGST',prim:'duties & taxes',head:'s'},'freight':{name:'Freight',prim:'indirect expenses',head:null},'x':{name:'X',prim:'sundry creditors',head:null,party:true}};
 ['Sales Export','GST Sales 18.0%','Sales @ 0%','Sales 0.00%','Sales Local','Export Quality Rice Sales'].forEach(n=>L[n.toLowerCase()]={name:n,prim:'sales accounts',head:null});
 const vb=x=>Object.assign({_i:0,type:'Purchase',date:'2026-11-05',no:'1',ref:'',party:'X',adj:'',lines:[],inv:[],tot:{}},x);
 o.split=autoPurchaseRows([vb({lines:[{led:'GST Purchase 18.0%',amt:-1000},{led:'GST Purchase 5.0%',amt:-1000},{led:'CGST',amt:-115},{led:'SGST',amt:-115},{led:'X',amt:2230}]})],L,{purchase:'Purchase'}).rows.map(r=>r.cgst);
 const sale=(led,tax)=>{const t=autoSalesSummary([vb({type:'Sales',lines:[{led,amt:1000}].concat(tax?[{led:'CGST',amt:90},{led:'SGST',amt:90}]:[]).concat([{led:'X',amt:-1000-(tax?180:0)}])})],L,{sales:'Sales'});return [t.a,t.b,t.c]};
 o.s180=sale('GST Sales 18.0%',1); o.s0=sale('Sales @ 0%',1); o.s000=sale('Sales 0.00%',1); o.exp=sale('Sales Export',0); o.loc=sale('Sales Local',0); o.expq=sale('Export Quality Rice Sales',0);
 const rt={i:5,c:2.5,s:2.5};
 o.rcm=autoRcmRows([vb({type:'Purchase',rcm:true,rcmAny:true,lines:[{led:'Freight',amt:-1000,rate:rt},{led:'X',amt:1000}]}),vb({_i:1,type:'Debit Note',rcm:true,rcmAny:true,lines:[{led:'Freight',amt:400,rate:rt},{led:'X',amt:-400}]})],L,{purchase:'Purchase','debit note':'Debit Note'},'29AAAAA0000A1Z5').rows.map(r=>r.cgst);
 const g=computeSingleCG({invDate:'2025-04-10',switchDate:'2026-04-10',gst:60000,mode:'taxable_to_common'},new Date(2026,4,1)); o.r43=[g.tcAdded,g.tm]; const g0=computeSingleCG({invDate:'2025-04-10',switchDate:'2026-04-10',gst:60000,mode:'taxable_to_common'},new Date(2026,2,1)); o.r43b=[g0.tcAdded,g0.tm];
 clearClientWork(); importedRows=[]; calcAll(); o.novch=/No voucher yet/.test($('p4').textContent); o.fill=[...document.querySelectorAll('#p4 button.p')].filter(b=>/Tally|voucher/i.test(b.textContent)).map(b=>b.id);
 $('T').value='900'; ['E','F'].forEach(k=>$(k).value=''); calcAll(); const t=[...document.querySelectorAll('#res1 .tile')].find(x=>/Net ITC/.test(x.textContent)); o.nwo=/Not worked out yet/.test(t?t.textContent:'');
 return o}"""
WANT = {'novch': True, 'fill': ['tpXml'], 'split': [90, 25], 's180': [1000, 0, 0], 's0': [0, 0, 1000], 's000': [0, 0, 1000], 'exp': [0, 1000, 0], 'loc': [0, 0, 1000], 'expq': [0, 0, 1000], 'rcm': [25, -10], 'r43': [60000, 1000], 'r43b': [0, 0], 'nwo': True}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ('index.html', 'ITC_Desk_office.html'):
            pg = await b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.join(ROOT, f)); await pg.wait_for_timeout(700)
            r = await pg.evaluate(JS)
            for k, w in WANT.items(): print('PASS' if r[k] == w else 'FAIL', f, k, r[k])
            print('PASS' if not errs else 'FAIL', f, 'no page errors', errs)
        await b.close()
asyncio.run(main())
