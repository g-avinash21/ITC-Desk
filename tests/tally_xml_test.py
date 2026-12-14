# Tally XML both ways. Export: every journal is well-formed and balances, also when a bucket is negative for the month
# (only a debit note on blocked items: the amount was written "--900.00"). Import of a Tally XML file: a bank named
# "State Bank of India" or "Central Bank" is not GST, a year-end set-off journal or a GST payment is not credit, credits
# to tax ledgers are not credit, and item invoices (LEDGERENTRIES) are read. Made-up vouchers only.
import asyncio, os, json
from playwright.async_api import async_playwright
VCH = '''<ENVELOPE><BODY><DATA><TALLYMESSAGE>
<VOUCHER VCHTYPE="Payment"><DATE>20260905</DATE><PARTYLEDGERNAME>STATE BANK OF INDIA CA-1234</PARTYLEDGERNAME>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Bank Charges</LEDGERNAME><AMOUNT>-1000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>CGST</LEDGERNAME><AMOUNT>-90.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>SGST</LEDGERNAME><AMOUNT>-90.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>STATE BANK OF INDIA CA-1234</LEDGERNAME><AMOUNT>1180.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>
<VOUCHER VCHTYPE="Payment"><DATE>20260906</DATE>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Central Bank of India OD</LEDGERNAME><AMOUNT>-500.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Cash</LEDGERNAME><AMOUNT>500.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>
<VOUCHER VCHTYPE="Payment"><DATE>20260920</DATE>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Output CGST</LEDGERNAME><AMOUNT>-7000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>CGST</LEDGERNAME><AMOUNT>-3000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Bank</LEDGERNAME><AMOUNT>10000.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>
<VOUCHER VCHTYPE="Journal"><DATE>20260930</DATE><TAXADJUSTMENT></TAXADJUSTMENT>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>CGST</LEDGERNAME><AMOUNT>-25000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>SGST</LEDGERNAME><AMOUNT>-25000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>IGST</LEDGERNAME><AMOUNT>50000.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>
<VOUCHER VCHTYPE="Purchase"><DATE>20260910</DATE><PARTYLEDGERNAME>Delta Mills</PARTYLEDGERNAME>
 <LEDGERENTRIES.LIST><LEDGERNAME>Delta Mills</LEDGERNAME><AMOUNT>11800.00</AMOUNT></LEDGERENTRIES.LIST>
 <LEDGERENTRIES.LIST><LEDGERNAME>Input CGST @ 9%</LEDGERNAME><AMOUNT>-900.00</AMOUNT></LEDGERENTRIES.LIST>
 <LEDGERENTRIES.LIST><LEDGERNAME>Input SGST @ 9%</LEDGERNAME><AMOUNT>-900.00</AMOUNT></LEDGERENTRIES.LIST>
 <ALLINVENTORYENTRIES.LIST><STOCKITEMNAME>Widget</STOCKITEMNAME><AMOUNT>-10000.00</AMOUNT><ACCOUNTINGALLOCATIONS.LIST><LEDGERNAME>Purchase @ 18%</LEDGERNAME><AMOUNT>-10000.00</AMOUNT></ACCOUNTINGALLOCATIONS.LIST></ALLINVENTORYENTRIES.LIST></VOUCHER>
<VOUCHER VCHTYPE="Purchase"><DATE>20260911</DATE><PARTYLEDGERNAME>Epsilon &amp; Co</PARTYLEDGERNAME><ISCANCELLED>Yes</ISCANCELLED>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Purchase @ 18%</LEDGERNAME><AMOUNT>-5000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>IGST</LEDGERNAME><AMOUNT>-900.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>
<VOUCHER VCHTYPE="Purchase"><DATE>20260912</DATE><PARTYLEDGERNAME>Zeta Imports</PARTYLEDGERNAME>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Zeta Imports</LEDGERNAME><AMOUNT>5900.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>Interstate Purchase @ 18%</LEDGERNAME><AMOUNT>-5000.00</AMOUNT></ALLLEDGERENTRIES.LIST>
 <ALLLEDGERENTRIES.LIST><LEDGERNAME>IGST</LEDGERNAME><AMOUNT>-900.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>
</TALLYMESSAGE></DATA></BODY></ENVELOPE>'''
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto('file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))); await pg.wait_for_timeout(600)
        r = await pg.evaluate("""async (xml) => {
          // import
          importedRows = []; parseTallyXML(xml, 'daybook.xml');
          const imp = importedRows.map(r => [r.ledger, r.igst, r.cgst, r.sgst, r.taxable]);
          // export with a negative blocked bucket
          $('meta_gstin').value = '29AABCU9603R1ZM';
          const mk = (bucket, c, ledger) => ({ date: '2026-09-10', party: 'P & "Q" <R>', ledger, taxable: Math.abs(c) / 0.09, igst: 0, cgst: c, sgst: c, in2B: true, bucket, how: 'file' });
          importedRows = [mk('C2', 9000, 'Rent @ 18%'), mk('T4', 9000, 'Purchase @ 18%'), mk('T3', -450, 'Motor car repairs @ 18%'), mk('T2', 900.333, 'Packing <exempt> & co @ 18%')];
          $('imp_31a').value = 800000; $('imp_31c').value = 200000; pushImportToCalculator(false); calcAll();
          const blobs = []; const oc = URL.createObjectURL; URL.createObjectURL = x => { blobs.push(x); return oc(x); };
          const ck = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () {};
          exportTallyXMLVoucher(); HTMLAnchorElement.prototype.click = ck; URL.createObjectURL = oc;
          const txt = blobs.length ? await blobs[0].text() : '';
          const doc = new DOMParser().parseFromString(txt, 'application/xml');
          const vs = [...doc.getElementsByTagName('VOUCHER')].map(v => [...v.getElementsByTagName('ALLLEDGERENTRIES.LIST')].map(e => ({ a: e.getElementsByTagName('AMOUNT')[0].textContent, d: e.getElementsByTagName('ISDEEMEDPOSITIVE')[0].textContent })));
          return { imp, perr: doc.getElementsByTagName('parsererror').length, vs, rev: window._calc1.rev4B1 };
        }""", VCH)
        imp = {x[0]: x[1:] for x in r['imp']}
        bal = all(abs(sum(float(e['a']) for e in v)) < 0.005 for v in r['vs'])
        signs = all((float(e['a']) < 0) == (e['d'] == 'Yes') for v in r['vs'] for e in v)
        numeric = all(e['a'].count('-') <= 1 for v in r['vs'] for e in v)
        total = sum(-float(v[0]['a']) for v in r['vs'])
        ok = (sorted(imp) == ['Bank Charges', 'Interstate Purchase @ 18%', 'Purchase @ 18%'] and imp['Bank Charges'][:3] == [0, 90, 90] and imp['Purchase @ 18%'][:3] == [0, 900, 900]
              and imp['Interstate Purchase @ 18%'][:3] == [900, 0, 0] and r['perr'] == 0 and len(r['vs']) == 2 and bal and signs and numeric and abs(total - r['rev']) < 0.005 and not errs)
        print('import', r['imp'], '| export', r['vs'], '| balanced', bal, 'signs', signs, '| errors', errs[:2])
        print('PASS' if ok else 'FAIL'); await b.close()
asyncio.run(main())
