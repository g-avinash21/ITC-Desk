"""Calculation review, v1.0.42: quarter dates, year table, DRC-03 total, vouchers. Made-up figures only."""
import asyncio, os
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = r"""()=>{
 const o={}, r2=x=>Math.round(x*100)/100, n=t=>+String(t).replace(/[^\d.-]/g,'');
 const set=(k,v)=>{$(k).value=v;}, reset=()=>{clearClientWork(); importedRows=[]; imp3B=null; impTurnoverAnnual=false; $('headMode').checked=false; document.querySelectorAll('#mt input').forEach(e=>{e.value='';e.dataset.man='';e.dataset.auto='';}); ['imp_31a','imp_31b','imp_31c','imp_31e','E','F','X'].forEach(k=>set(k,'')); $('meta_cat').selectedIndex=0; set('meta_gstin','29AAAAA0000A1Z5');};
 const per=p=>{ $('meta_period').value=[...$('meta_period').options].find(x=>x.value.startsWith(p)).value; };
 $('FY').value='2026'; buildPeriodDropdown(); buildMonths();
 // 1. voucher date of a quarter and a year
 o.dates=['Q1','Q3','Q4','Full Year','November'].map(p=>{reset();per(p);return tallyVchCtx().ymd;});
 // 2. catch-up of a quarter
 const A=(x)=>Object.assign({name:'M',invDate:'2026-05-01',mode:'common',switchDate:'2026-05-01',gst:600000},x);
 o.catch=['Q1','Q4'].map(p=>{reset();per(p);cgAssets=[A()];return cgCatchupData().months.length;});
 // 3. no sales, no inputs, capital goods in use
 reset();per('November');cgAssets=[A()];calcAll();o.blk=window._calc1.blocked;
 // 4. Te in a month without a bill, and a register change after the import
 reset();per('Full Year');cgAssets=[A({invDate:'2026-04-01',switchDate:'2026-04-01'})];for(let i=0;i<12;i++){set('m'+i+'_a',50000);set('m'+i+'_c',50000);if(i!==4)set('m'+i+'_T',1000);}calcAll();o.te=r2(window._calc2.S.TE);
 cgAssets.push(A({invDate:'2026-04-01',switchDate:'2026-04-01'}));calcAll();o.te2=r2(window._calc2.S.TE);
 // 5. section 17(3) and Tie in the month row
 reset();per('September');cgAssets=[A({mode:'exempt_to_common',invDate:'2026-01-10',switchDate:'2026-09-10'})];set('T',10000);set('E',500000);set('F',1000000);set('m5_a',500000);set('m5_c',500000);set('m5_T',10000);set('adj_land',1000000);calcAll();
 o.s17=[r2(window._calc1.rev4B1),r2(window._calc2.S.RQ)];
 // 6. cess
 reset();per('November');importedRows=[{date:'2026-11-03',party:'A',ledger:'Office expenses',taxable:10000,cgst:900,sgst:900,igst:0,cess:5000,in2B:true,bucket:'C2',how:'user'},{date:'2026-11-03',party:'B',ledger:'Club',taxable:10000,cgst:1000,sgst:1000,igst:0,cess:3000,in2B:true,bucket:'T3',how:'user'}];set('imp_31a',50000);set('imp_31c',50000);pushImportToCalculator(false);
 o.cess=[r2(window._calc1.rev4B1),r2(window._calc2.S.RQ)];
 // 7, 8. DRC-03 total and one penalty
 const year=(f0,f1)=>{reset();per('Full Year');set('m0_a',900000);set('m0_c',100000);set('m0_T',100000);set('m0_fl',f0);set('m1_c',1000000);set('m1_T',10000);set('m1_fl',f1);set('UPTO','2027-04-30');set('PEN_MODE2',[...$('PEN_MODE2').options].find(x=>/10%/.test(x.textContent)).value);calc2();return n([...document.querySelectorAll('#res2 tr.tot')].pop().cells[2].textContent);};
 o.drc=year(60000,10000); o.drc2=year(9000,9900)>=41600+20000&&year(9000,9900)<41600+20000+2000;
 // 9. impossible and negative months
 const neg=(a,c,T,T4)=>{reset();per('Full Year');set('m0_a',a);set('m0_c',c);set('m0_T',T);if(T4)set('m0_T4',T4);calc2();return [!!window._calc2.rows[0].blocked,r2(window._calc2.S.D1)];};
 o.neg=[neg(-100000,300000,1800),neg(-50000,20000,10000),neg(100000,-20000,10000),neg(50000,50000,10000,12000)];
 // 10. turnover edited to below nil
 reset();per('November');importedRows=[{date:'2026-11-03',party:'A',ledger:'Office expenses',taxable:10000,cgst:5000,sgst:5000,igst:0,in2B:true,bucket:'C2',how:'user'}];set('imp_31a',50000);set('imp_31c',50000);turnTyped();const b4=r2(window._calc1.rev4B1);set('imp_31a',-60000);set('imp_31c',20000);turnTyped();o.below=[b4,window._calc1.blocked];
 ['a','b','c','e'].forEach(k=>set('imp_31'+k,''));turnTyped();o.emptied=[$('E').value,window._calc1.blocked];
 // 11. full year: Te at each month's own ratio
 reset();per('Full Year');cgAssets=[A({invDate:'2026-04-01',switchDate:'2026-04-01'})];for(let i=0;i<12;i++){set('m'+i+'_a',i<6?90000:50000);set('m'+i+'_c',i<6?10000:50000);set('m'+i+'_T',1000);}set('T',12000);set('E',360000);set('F',1200000);calcAll();o.teY=[r2(window._calc1.Te),r2(window._calc2.S.TE)];
 // 12. bank
 reset();per('November');$('meta_cat').value='bank';set('m7_a',90000);set('m7_c',10000);set('m7_T',10000);calc2();o.bank=[window._calc2.S.RQ,window._calc2.tu];$('meta_cat').selectedIndex=0;
 // 14. a debit note marked Ineligible in Tally
 reset();per('November');importedRows=[{date:'2026-11-03',party:'A',ledger:'Office expenses',taxable:100000,cgst:9000,sgst:9000,igst:0,in2B:true,bucket:'C2',how:'user'},{date:'2026-11-04',party:'B',ledger:'Club',taxable:-10000,cgst:-1000,sgst:-1000,igst:0,in2B:true,bucket:'T3',how:'tally',inelig:true,dn:true}];set('imp_31a',50000);set('imp_31c',50000);pushImportToCalculator(false);
 o.dn=[r2(window._calc1.rev4B1),(tallyVouchers(lastTallyData)||[]).map(v=>[v.comp,v.total])];
 // 13, 15. tax head of Te from the asset's own bill
 reset();per('November');cgAssets=[A({heads:{i:600000,c:0,s:0,z:0}})];importedRows=[{date:'2026-11-03',party:'A',ledger:'Office expenses',taxable:100000,cgst:9000,sgst:9000,igst:0,in2B:true,bucket:'C2',how:'user'}];set('imp_31a',50000);set('imp_31c',50000);pushImportToCalculator(false);
 {const v=(tallyVouchers(lastTallyData)||[]).find(x=>x.comp==='r43');o.head=v?v.lines.map(l=>[l.head,l.amt]):null;}
 return o}"""
WANT = {'dates': ['20260630', '20261231', '20270331', '20270331', '20261130'], 'catch': [0, 8], 'blk': True, 'te': 60000, 'te2': 120000, 's17': [105000, 105000], 'cess': [8400, 8400], 'drc': 0, 'drc2': True,
        'neg': [[True, 0], [True, 0], [False, 0], [True, 0]], 'below': [5000, True], 'emptied': ['', True], 'teY': [36000, 36000], 'bank': [5000, 0], 'dn': [7000, [['r42', 9000]]], 'head': [['i', 5000]]}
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
