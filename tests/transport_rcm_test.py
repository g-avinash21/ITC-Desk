# Goods transport (Porter, Rapido Parcel, two-wheeler delivery) is not blocked credit; passenger rides are (made-up data only)
# Law: s.17(5)(a), (ab), (b)(i); s.9(3) with Notification 13/2017-CT(R) entries 1, 2, 14, 15; s.9(5) with Notification 17/2017-CT(R);
# Notification 12/2017-CT(R) entry 18
import asyncio, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = [os.path.join(HERE, '..', 'index.html'), os.path.join(HERE, '..', 'ITC_Desk_office.html')]

# name: (bucket without reverse charge, bucket under reverse charge, check without RCM or None for any)
CASES = {
  'Transportation Charges RCM': ('C2', 'C2'), 'Porter': ('C2', 'C2'), 'Porter Bike Charges': ('C2', 'C2'),
  'Two Wheeler Transport': ('C2', 'C2'), 'Bike Transport': ('C2', 'C2'), 'Rapido Parcel': ('C2', 'C2'),
  'Tempo Charges': ('C2', 'C2'), 'Bike Delivery Charges': ('C2', 'C2'), 'Cargo Bike Rent': ('C2', 'C2'),
  'Goods Vehicle Hire': ('C2', 'C2'), 'Shifting Charges': ('C2', 'C2'),
  'Rapido': ('C2', 'C2'), 'Rapido Bike': ('C2', 'C2'),
  'Rapido Bike Taxi': ('T3', 'T3'), 'Rapido Ride': ('T3', 'T3'), 'Ola Cab': ('T3', 'T3'), 'Taxi Charges': ('T3', 'T3'), 'Car Hire': ('T3', 'T3'),
  'Car Repair': ('T3', None), 'Delivery Bike Repair': ('T3', None), 'Bike Insurance': ('T3', None),
  'Food License Fee': ('C2', None), 'Staff Lunch': ('T3', None), 'Computer Repair Charges': ('C2', None), 'Computer Purchase': ('Tc', None),
}

async def main():
    fails = []
    def ok(c, w):
        if not c: fails.append(w)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for f in FILES:
            n = os.path.basename(f); pg = await b.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + os.path.abspath(f)); await pg.wait_for_timeout(700)
            r = await pg.evaluate("""(N) => { const out = {}; $('meta_period').value = 'September 2026'; $('imp_31a').value = 100000; $('imp_31c').value = 10000;
              for (const rcm of [false, true]) {
                importedRows = N.map((x, i) => ({ date: '2026-09-05', party: 'Party ' + i, ledger: x, taxable: 1000, igst: 0, cgst: 25, sgst: 25, in2B: true, bucket: autoClassifyLedger(x), how: 'auto', rcm, src: 'tally', rcmCalc: rcm }));
                judgeBuckets(); importedRows.forEach(r => { out[r.ledger + '|' + rcm] = [r.bucket, !!r.check, r.why || '']; }); }
              return out; }""", list(CASES))
            for name, (fb, rb) in CASES.items():
                got = r[name + '|false']
                ok(got[0] == fb, '%s: %s forward charge -> %s, want %s (%s)' % (n, name, got[0], fb, got[2][:80]))
                if rb:
                    got = r[name + '|true']
                    ok(got[0] == rb, '%s: %s reverse charge -> %s, want %s (%s)' % (n, name, got[0], rb, got[2][:80]))
            # Ambiguous Rapido is common credit but a Check, and says how to decide
            for k in ['Rapido|false', 'Rapido Bike|true']:
                ok(r[k][1] and 'Rapido Parcel' in r[k][2] and '9(5)' in r[k][2], n + ': ambiguous Rapido why/check %r' % r[k])
            ok('17(5)(a)' in r['Porter Bike Charges|false'][2] and not r['Porter Bike Charges|false'][1], n + ': Porter why %r' % r['Porter Bike Charges|false'])
            ok('Notification 13/2017-CT(R), entry 1' in r['Porter|true'][2], n + ': RCM goods transport why')
            ok('9(5)' in r['Ola Cab|true'][2], n + ': Ola under RCM should say the app pays under 9(5)')
            # Notes: reverse charge marked on a ride or a courier; reverse charge missing on GTA / advocate
            notes = await pg.evaluate("""() => ({ ride: rcmDoubt({ rcm: true, name: 'Rapido Ride' }), courier: rcmDoubt({ rcm: true, name: 'Courier Charges' }),
              porter: rcmDoubt({ rcm: true, name: 'Porter' }), gta: rcmMissingNote({ rcm: false, name: 'Freight Charges' }),
              adv: rcmMissingNote({ rcm: false, name: 'Advocate Fees' }), sec: rcmMissingNote({ rcm: false, name: 'Security Deposit' }),
              done: rcmMissingNote({ rcm: true, name: 'Advocate Fees' }), stat: rcmMissingNote({ rcm: false, name: 'Printing and Stationery' }),
              narrPorter: EV_NARR.find(x => x[0].test('Porter bike charges for delivery to customer')) ? 1 : 0,
              narrCar: EV_NARR.find(x => x[0].test('car repair at showroom'))?.[1] || '' })""")
            ok('9(5)' in notes['ride'], n + ': no warning for RCM on a ride')
            ok('not</b> under reverse charge' in notes['courier'], n + ': no warning for RCM on courier')
            ok('a ride booked' not in notes['porter'] and '09/2026-CT(R)' in notes['porter'], n + ': Porter under RCM should say the app pays, not be called a ride')
            ok('entry 1' in notes['gta'] and 'entry 18' in notes['gta'], n + ': missing-RCM note for freight')
            ok('entry 2' in notes['adv'], n + ': missing-RCM note for advocate')
            ok(notes['sec'] == '' and notes['done'] == '' and notes['stat'] == '', n + ': missing-RCM note where it does not belong %r' % notes)
            ok(notes['narrPorter'] == 0 and notes['narrCar'] == 'T3', n + ': narration rule %r' % notes)
            # Goods transport marked Ineligible in Tally: kept as T3 (Tally reverses it), with how to fix it in Tally
            h = await pg.evaluate("""() => { importedRows = [{ date: '2026-09-05', party: 'Porter', ledger: 'Transportation Charges RCM', taxable: 1000, igst: 0, cgst: 25, sgst: 25, in2B: true, bucket: 'T3', how: 'tally', inelig: true, why: INELIG_WHY, rcm: true, rcmCalc: true, src: 'tally' }];
              judgeBuckets(); renderImporterTable(); return { b: importedRows[0].bucket, t: $('impLedgerSummary').innerText, why: importedRows[0].why }; }""")
            ok(h['b'] == 'T3', n + ': Ineligible mark from Tally not kept')
            ok('goods transport' in h['t'] and 'Eligible for Input Tax Credit' in h['t'], n + ': no Tally fix steps for transport marked Ineligible')
            ok('GST Rate & Related Details' in h['why'], n + ': INELIG_WHY lacks the fix')
            ok(not errs, n + ': page errors %r' % errs)
            await pg.close()
        await b.close()
    print('fail list:', fails); print('PASS' if not fails else 'FAILED')
asyncio.run(main())
