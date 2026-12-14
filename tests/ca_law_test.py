# Law and accuracy checks from the CA review (made-up figures only)
import asyncio, os, re
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = [os.path.join(HERE, '..', 'index.html'), os.path.join(HERE, '..', 'ITC_Desk_office.html')]

def app_of(path):
    s = open(path, encoding='utf-8').read()
    i = s.find('const $ = id =>'); return s[i:s.find('</script>', i)], s

async def main():
    fails = []
    def ok(cond, what):
        if not cond: fails.append(what)
    # Both copies carry the same app
    a1, s1 = app_of(FILES[0]); a2, s2 = app_of(FILES[1])
    ok(a1 == a2, 'app script differs between index.html and ITC_Desk_office.html')
    for s, n in ((s1, 'index'), (s2, 'office')):
        ok('freight up to ₹750 per consignee or ₹1,500 per vehicle' not in s, n + ': RCM guide still lists the ₹750 / ₹1,500 GTA exemption as current')
        ok('ended on 18-07-2022 (Notification 04/2022-CT(R))' in s, n + ': RCM guide lacks the end of the small-freight exemption')
        ok('Explanation 3 to Rule 43 (Notification 38/2023-CT, from 01-10-2023)' in s, n + ': duty-free shop hint not cited to Explanation 3')
        ok('Expl. 1 (w.e.f. 01.10.2023)' not in s, n + ': old duty-free citation left')
        ok(s.count("c.F, '3.1(a) + (b) + (c) + (e) + section 17(3) items'") == 2, n + ': report label for F leaves out the section 17(3) items that F includes')
        ok('Explanation to section 17(3), Finance Act, 2023' in s, n + ': E and F note on Schedule III items missing')
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.abspath(FILES[0])); await pg.wait_for_timeout(700)
        r = await pg.evaluate("""() => {
          const iso = d => d ? d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0') : null;
          const out = {};
          // Section 16(4) / 16(5)
          out.d1718 = iso(sec164Deadline('2017-08-10')); out.d2021 = iso(sec164Deadline('2021-03-31'));
          out.d2122 = iso(sec164Deadline('2021-04-01')); out.d2223 = iso(sec164Deadline('2023-03-15'));
          // Penalty: section 74A(5)(ii) has no minimum; up to FY 2023-24, section 122(2)(b) gives one
          out.pen74A = computeGSTPenalty(5000, '74A_fraud_100', 2024).penalty;
          out.pen74 = computeGSTPenalty(5000, '74A_fraud_100', 2023).penalty;
          out.pen74Abig = computeGSTPenalty(50000, '74A_fraud_100', 2025).penalty;
          out.penNF = computeGSTPenalty(50000, '74A_nonfraud', 2025).penalty;
          // Reverse charge checks on ledgers that are not on the reverse charge list
          const d = n => rcmDoubt({ rcm: true, name: n });
          out.brok = d('Brokerage & Commission - RCM'); out.veh = d('Vehicle Maintenance-Rcm');
          out.adv = d('Advocate Fee-Rcm'); out.ins = d('Insurance agent commission RCM'); out.notrcm = rcmDoubt({ rcm: false, name: 'Brokerage' });
          out.fr = d('Freight charges RCM');
          return out;
        }""")
        ok(r['d1718'] == '2021-11-30', 'FY 2017-18 bill: s.16(5) limit should be 30-11-2021, got %s' % r['d1718'])
        ok(r['d2021'] == '2021-11-30', 'FY 2020-21 bill: s.16(5) limit should be 30-11-2021, got %s' % r['d2021'])
        ok(r['d2122'] == '2022-11-30', 'FY 2021-22 bill: limit 30-11-2022, got %s' % r['d2122'])
        ok(r['d2223'] == '2023-11-30', 'FY 2022-23 bill: limit 30-11-2023, got %s' % r['d2223'])
        ok(abs(r['pen74A'] - 5000) < 0.01, '74A fraud order penalty on 5,000 should be 5,000, got %s' % r['pen74A'])
        ok(abs(r['pen74'] - 20000) < 0.01, 'section 74 fraud order penalty on 5,000 should be 20,000 (122(2)(b)), got %s' % r['pen74'])
        ok(abs(r['pen74Abig'] - 50000) < 0.01, '74A fraud penalty 50,000, got %s' % r['pen74Abig'])
        ok(abs(r['penNF'] - 20000) < 0.01, '74A non-fraud penalty min 20,000, got %s' % r['penNF'])
        ok('54(g)' in r['brok'] and 'not</b> under reverse charge' in r['brok'], 'brokerage under RCM not flagged')
        ok('17(5)(ab)' in r['veh'], 'vehicle repair under RCM not flagged')
        ok(r['adv'] == '' and r['ins'] == '' and r['notrcm'] == '' and r['fr'] == '', 'RCM doubt shown where it should not be: %r' % [r['adv'][:40], r['ins'][:40], r['notrcm'][:40], r['fr'][:40]])
        # Rule 37: bills whose 180 days ended before 01-10-2022 fell under the old Rule 37(3)
        r37 = await pg.evaluate("""() => {
          const run = (inv, cut) => { r37Bills = [{ party: 'A', billNo: '1', invDate: inv, gross: 11800, itc: 1800, paid180: 0, statusOverride: 'auto' }];
            $('r37_cutoff').value = cut; $('r37_util').value = 'from181'; renderR37Table(); return $('resRule37Summary').innerText; };
          const old = run('2022-01-10', '2022-12-31'), border = run('2022-04-03', '2022-12-31'), neu = run('2022-04-04', '2022-12-31');
          $('r37_util').value = 'fromAvail'; renderR37Table(); const cons = $('resRule37Summary').innerText;
          return { old: /old Rule 37\\(3\\)/.test(old), border: /old Rule 37\\(3\\)/.test(border), neu: /old Rule 37\\(3\\)/.test(neu), cons: /old Rule 37\\(3\\)/.test(cons) };
        }""")
        ok(r37['old'] and r37['border'], 'old Rule 37(3) warning missing for a bill whose 180 days ended before 01-10-2022: %r' % r37)
        ok(not r37['neu'], 'old Rule 37(3) warning shown for a bill whose 180 days ended on 01-10-2022')
        ok(not r37['cons'], 'old Rule 37(3) warning shown although interest is already from availment')
        # The second opinion on the arithmetic: zero-rated supplies and section 17(3) items, as in the working
        m = await pg.evaluate("""() => {
          $('meta_period').value = 'September 2026';
          importedRows = [{ date: '2026-09-05', party: 'P', ledger: 'Office rent', taxable: 10000, igst: 0, cgst: 900, sgst: 900, in2B: true, bucket: 'C2', how: 'user', src: 'tally' }];
          $('imp_31a').value = 60000; $('imp_31b').value = 20000; $('imp_31c').value = 20000; $('imp_31e').value = '';
          pushImportToCalculator(false); $('adj_rcm').value = 5000; calcAll();
          const v = autoVerifyMaths(); const k = window._calc1;
          return { ok: v.ok, mine: v.mine, theirs: v.theirs, E: k.E, F: k.F, D1: k.D1 };
        }""")
        ok(abs(m['E'] - 25000) < 0.01 and abs(m['F'] - 105000) < 0.01, 'E and F with exports and outward RCM: %r' % m)
        ok(abs(m['D1'] - 1800 * 25000 / 105000) < 0.01, 'D1 hand check: %r' % m)
        ok(m['ok'], 'arithmetic second opinion fails for a client with exports or section 17(3) items: %r' % m)
        ok(not errs, 'page errors: %r' % errs)
        await b.close()
    print('fail list:', fails)
    print('PASS' if not fails else 'FAILED')

asyncio.run(main())

# Rule 37(1): supplies under reverse charge are outside the 180-day rule (Auto mode reads bills from Tally)
async def rcm37():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + os.path.abspath(FILES[0])); await pg.wait_for_timeout(700)
        r = await pg.evaluate("""async () => {
          const P = s => new DOMParser().parseFromString(s, 'text/xml');
          const vch = (no, party, bill, rcm) => `<VOUCHER><DATE>20250110</DATE><VOUCHERTYPENAME>Purchase</VOUCHERTYPENAME><VOUCHERNUMBER>${no}</VOUCHERNUMBER><PARTYLEDGERNAME>${party}</PARTYLEDGERNAME><ISREVERSECHARGEAPPLICABLE>${rcm ? 'Yes' : 'No'}</ISREVERSECHARGEAPPLICABLE>
            <ALLLEDGERENTRIES.LIST><LEDGERNAME>${party}</LEDGERNAME><AMOUNT>11800</AMOUNT><BILLALLOCATIONS.LIST><NAME>${bill}</NAME><BILLTYPE>New Ref</BILLTYPE><AMOUNT>11800</AMOUNT></BILLALLOCATIONS.LIST></ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST><LEDGERNAME>Expense</LEDGERNAME><AMOUNT>-10000</AMOUNT></ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST><LEDGERNAME>Input CGST</LEDGERNAME><AMOUNT>-900</AMOUNT></ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST><LEDGERNAME>Input SGST</LEDGERNAME><AMOUNT>-900</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>`;
          window.tallyAsk = async (port, req, label) => /bills payable/.test(label)
            ? P(`<ENVELOPE><COLLECTION><BILL NAME="F1"><PARENT>Fwd Supplier</PARENT><BILLDATE>20250110</BILLDATE><CLOSINGBALANCE>11800</CLOSINGBALANCE></BILL><BILL NAME="R1"><PARENT>Rcm Supplier</PARENT><BILLDATE>20250110</BILLDATE><CLOSINGBALANCE>11800</CLOSINGBALANCE></BILL></COLLECTION></ENVELOPE>`)
            : P(`<ENVELOPE>${vch('1', 'Fwd Supplier', 'F1', false)}${vch('2', 'Rcm Supplier', 'R1', true)}</ENVELOPE>`);
          window.pause = async () => {};
          AUTO.companies = [];
          const L = { 'input cgst': { name: 'Input CGST', head: 'c' }, 'input sgst': { name: 'Input SGST', head: 's' }, 'fwd supplier': { party: true }, 'rcm supplier': { party: true }, 'expense': {} };
          $('FY').value = '2025'; $('meta_period').value = 'September 2025';
          const out = await autoRule37({ name: 'X', port: 1 }, autoMonth(), L);
          return out.bills.map(x => x.party + ':' + x.itc);
        }""")
        print('rule 37 bills', r, errs)
        await b.close()
        return r == ['Fwd Supplier:1800'] and not errs
print('rcm37 PASS' if asyncio.run(rcm37()) else 'rcm37 FAILED')
