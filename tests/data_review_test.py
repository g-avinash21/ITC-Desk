"""Data reading review, v1.0.42: faults found with a mocked Tally and made-up files."""
import asyncio, os
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = r"""async()=>{
 const o={}, r2=x=>Math.round(x*100)/100;
 const L={}; [['Purchase','purchase accounts'],['IGST Purchase @ 18%','purchase accounts'],['Late Fees','indirect expenses'],['Legal Fees','indirect expenses'],['Freight','indirect expenses'],['Bank','bank accounts'],['Sales','sales accounts'],['Sales Exempt','sales accounts'],['Packing Recovered','indirect incomes'],['Rent Received','indirect incomes'],['Machine','fixed assets',null,false,true],['CGST','duties & taxes','c'],['SGST','duties & taxes','s'],['IGST','duties & taxes','i'],['Output CGST','duties & taxes','c'],['Output SGST','duties & taxes','s'],['X','sundry creditors',null,true],['Cust','sundry debtors',null,true],['Cab Charges','indirect expenses'],['Local Conveyance','indirect expenses']].forEach(([n,p,h,party,asset])=>L[n.toLowerCase()]={name:n,prim:p,head:h||null,party:!!party,asset:!!asset});
 const base={purchase:'Purchase',payment:'Payment',sales:'Sales','debit note':'Debit Note','credit note':'Credit Note',receipt:'Receipt',journal:'Journal','purchase order':'Purchase Order'};
 const V=x=>Object.assign({_i:0,type:'Purchase',date:'2026-11-05',no:'1',ref:'',party:'X',adj:'',narr:'',lines:[],inv:[],bills:[],tot:{}},x), ln=a=>a.map(([led,amt,z])=>Object.assign({led,amt},z||{}));
 const pr=x=>r2(autoPurchaseRows([V(x)],L,base).rows.reduce((a,r)=>a+(r.igst||0)+(r.cgst||0)+(r.sgst||0),0)), sl=x=>{const t=autoSalesSummary([V(Object.assign({type:'Sales',party:'Cust'},x))],L,base);return [r2(t.a),r2(t.c)]};
 o.latefee=pr({type:'Payment',party:'Bank',lines:ln([['Output CGST',-50000],['Output SGST',-50000],['Late Fees',-200],['Bank',100200]])});
 o.expPay=pr({type:'Payment',party:'Bank',lines:ln([['Legal Fees',-1000],['CGST',-90],['SGST',-90],['Bank',1180]])});
 o.dnCust=[pr({type:'Debit Note',party:'Cust',lines:ln([['Cust',-11800],['Sales',10000],['Output CGST',900],['Output SGST',900]])}), sl({type:'Debit Note',lines:ln([['Cust',-11800],['Sales',10000],['Output CGST',900],['Output SGST',900]])})];
 o.cnPur=sl({type:'Credit Note',party:'X',lines:ln([['Purchase',-1000],['CGST',-90],['SGST',-90],['X',1180]])});
 o.itemLine=sl({inv:[{item:'A',led:'Sales',amt:1000,tax:'Taxable'}],lines:ln([['Sales',1000],['Sales Exempt',500],['CGST',90],['SGST',90],['Cust',-1680]])});
 o.recv=autoSalesNotes(autoSalesSummary([V({type:'Receipt',party:'Bank',lines:ln([['Bank',-59000],['Rent Received',50000],['Output CGST',4500],['Output SGST',4500]])})],L,base)).some(n=>/Receipt or Journal/.test(n));
 const rt={i:5,c:2.5,s:2.5}; o.pax=(r=>[r.rows.length,r.pax.length])(autoRcmRows([V({rcm:true,rcmAny:true,lines:ln([['Cab Charges',-1000,{rate:rt}],['X',1000]])}),V({_i:1,rcm:true,rcmAny:true,lines:ln([['Local Conveyance',-1000,{rate:rt}],['X',1000]])})],L,base,'29AAAAA0000A1Z5'));
 // Tally XML
 const xl=(n,a)=>`<ALLLEDGERENTRIES.LIST><LEDGERNAME>${n}</LEDGERNAME><AMOUNT>${a}</AMOUNT></ALLLEDGERENTRIES.LIST>`, xml=(t,ls)=>`<ENVELOPE><VOUCHER VCHTYPE="${t}"><DATE>20261105</DATE><VOUCHERTYPENAME>${t}</VOUCHERTYPENAME><PARTYLEDGERNAME>X</PARTYLEDGERNAME>${ls.map(z=>xl(...z)).join('')}</VOUCHER></ENVELOPE>`;
 const px=(t,ls)=>{importedRows=[];parseTallyXML(xml(t,ls),'a.xml');return importedRows.reduce((a,r)=>[r2(a[0]+(r.igst||0)+(r.cgst||0)+(r.sgst||0)),r2(a[1]+(r.cess||0))],[0,0])};
 o.xmlIgst=px('Purchase',[['IGST Purchase @ 18%',-100000],['Input IGST',-18000],['X',118000]]);
 o.xmlCess=px('Purchase',[['Purchase A',-100000],['Input CGST',-14000],['Input SGST',-14000],['Input Cess',-12000],['X',140000]]);
 o.xmlOrder=px('Purchase Order',[['Purchase A',-100000],['Input IGST',-18000],['X',118000]]);
 o.fx=vAmt('$1000.00 @ ₹ 83.00/$ = ₹ 83000.00'); o.fx2=vAmt('-250.50');
 // files
 const drop=fs=>new Promise(r=>{window._afterUpload=r;processUploadedFiles(fs.map(([n,j])=>new File([typeof j==='string'?j:JSON.stringify(j)],n,{type:'application/json'})))});
 const b2=(p,it)=>({data:{gstin:'29AAAAA0000A1Z5',rtnprd:p,docdata:{b2b:[{ctin:'29BBBBB0000B1Z4',trdnm:'S',inv:[Object.assign({inum:'1',dt:'05-11-2026',rev:'N',itcavl:'Y'},it||{items:[{txval:1000,cgst:90,sgst:90,cess:100,rt:18}]})]}]}}});
 const T=()=>r2(+$('T').value);
 await drop([['a.json',b2('112026')],['a (1).json',b2('112026')]]); o.twice=[T(),impNotes.some(n=>/read once/.test(n))];
 await drop([['a.json',b2('112026',{txval:1000,cgst:50,sgst:50})]]); o.noItems=T();
 const b3=(p,g)=>({gstin:g||'29AAAAA0000A1Z5',ret_period:p,sup_details:{osup_det:{txval:500000},osup_nil_exmp:{txval:500000}}});
 await drop([['a.json',b2('112026')],['b.json',b3('092026')]]); o.clash=[$('imp_31a').value,impNotes.some(n=>/different months/.test(n))];
 await drop([['a.json',b2('112026')],['b.json',b3('112026')]]); o.same=$('imp_31a').value;
 // period changed after the read
 o.guard0=periodMismatch(); buildPeriodDropdown('October 2026'); calcAll(); o.guard=[!!periodMismatch(),!!$('perGuard')]; buildPeriodDropdown('November 2026'); calcAll(); o.guard2=!!$('perGuard');
 // examples never stay
 loadCGExample(); loadR37BulkDemo(); await drop([['a.json',b2('112026')]]); o.demo=[cgAssets.length,r37Bills.length];
 // FY change and back
 $('m2_a').value='777'; $('FY').value='2025'; fyChanged(); const gone=$('m2_a').value; $('FY').value='2026'; fyChanged(); o.fy=[gone,$('m2_a').value];
 importedRows=[{ledger:'constructor',party:'p',date:'2026-11-01',cgst:9,sgst:9,igst:0,taxable:100,in2B:true,bucket:'C2'}]; try{judgeBuckets();o.ctor=importedRows[0].bucket}catch(e){o.ctor=e.message}
 o.date=[normDate('05-11-2026 10:20'),normDate('46331')];
 // Rule 37: a bill kept under two references
 const M={y:2026,m:10,from:'20261101'}; window.autoSameReg=()=>[]; window.tallyAsk=async()=>new DOMParser().parseFromString('<ENVELOPE><COLLECTION>'+['A','B'].map(n=>`<BILLS NAME="${n}"><PARENT>X</PARENT><BILLDATE>20260110</BILLDATE><CLOSINGBALANCE>59000</CLOSINGBALANCE></BILLS>`).join('')+'</COLLECTION></ENVELOPE>','text/xml');
 window.autoVchWhere=async(cc,f,l)=>/capital/.test(l)?[V({party:'X',date:'2026-05-05',lines:ln([['Machine',-300000],['Machine',-300000],['CGST',-54000],['SGST',-54000],['X',708000]])}),V({type:'Debit Note',no:'9',date:'2026-06-05',lines:ln([['Machine',300000],['CGST',27000],['SGST',27000],['X',-354000]])}),V({no:'7',date:'2026-06-06',lines:ln([['Machine',-100000,{inelig:true}],['CGST',-9000],['SGST',-9000],['X',118000]])})]:[V({party:'X',date:'2026-01-10',lines:ln([['Purchase',-100000],['CGST',-9000],['SGST',-9000],['X',118000]]),bills:[{name:'A',type:'New Ref',amt:59000},{name:'B',type:'New Ref',amt:59000}]})];
 o.r37=(await autoRule37({name:'C',port:1},M,L)).bills.map(b=>b.itc); o.cg=(await autoCapitalGoods({name:'C',port:1},M,L)).assets.map(a=>a.gst);
 return o}"""
WANT = {'latefee': 0, 'expPay': 180, 'dnCust': [0, [10000, 0]], 'cnPur': [0, 0], 'itemLine': [1000, 500], 'recv': True, 'pax': [1, 1], 'xmlIgst': [18000, 0], 'xmlCess': [28000, 12000], 'xmlOrder': [0, 0], 'fx': 83000, 'fx2': -250.5,
        'twice': [280, True], 'noItems': 100, 'clash': ['', True], 'same': '500000', 'guard0': '', 'guard': [True, True], 'guard2': False, 'demo': [0, 0], 'fy': ['', '777'], 'ctor': 'C2', 'date': ['2026-11-05', '2026-11-05'], 'r37': [9000, 9000], 'cg': [54000, 54000, -54000]}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in ('index.html', 'ITC_Desk_office.html'):
            pg = await b.new_page(timezone_id='Asia/Kolkata'); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.join(ROOT, f)); await pg.wait_for_timeout(700)
            r = await pg.evaluate(JS)
            for k, w in WANT.items(): print('PASS' if r.get(k) == w else 'FAIL', f, k, r.get(k), '' if r.get(k) == w else 'want %r' % (w,))
            print('PASS' if not errs else 'FAIL', f, 'no page errors', errs)
        await b.close()
asyncio.run(main())
