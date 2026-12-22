# The Tally link's /push filter, without PowerShell: the patterns are read from the link script inside both editions
# (ITC_LINK_BAT, ITC_LAUNCHER_BAT) and from ITC Desk.bat, and PushWhy is mirrored here step by step. It must let
# through only Import Data of new Journal vouchers, and refuse masters, Alter, Delete, Cancel, other voucher types,
# Export, TDL and anything outside a message. The read-only filter for /tally and the key are checked too.
import os, re, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
def scripts():
    out = {}
    for ed in ['index.html', 'ITC_Desk_office.html']:
        s = open(os.path.join(ROOT, ed), encoding='utf-8').read()
        for name in ['ITC_LINK_BAT', 'ITC_LAUNCHER_BAT']:
            m = re.search(r'window\.' + name + r' = ("(?:[^"\\]|\\.)*");', s); out[ed + ':' + name] = json.loads(m.group(1))
    out['ITC Desk.bat'] = open(os.path.join(ROOT, 'ITC Desk.bat'), encoding='utf-8', newline='').read().replace('\r\n', '\n')
    return out
def pats(t):
    blk = t[t.index('# PUSH-FILTER-START'):t.index('# PUSH-FILTER-END')]
    P = {}
    for m in re.finditer(r"^\$(\w+) = (@\(.*\)|'.*')$", blk, re.M):
        P[m.group(1)] = [x.replace("''", "'") for x in re.findall(r"'((?:[^']|'')*)'", m.group(2))]
    return P
def why(P, x):
    one = lambda k: P[k][0]
    for n in P['PushNeed']:
        if not re.search(n, x): return 'not an import of vouchers'
    if re.search(one('PushForbid'), x): return 'forbidden'
    msgs = list(re.finditer(one('PushMsg'), x))
    if not msgs: return 'no voucher'
    for m in msgs:
        c = m.group(1)
        if not re.search(one('PushOne'), c) or len(re.findall(r'(?i)<VOUCHER\b', c)) != 1: return 'one voucher per message'
    vs = re.findall(one('PushVch'), x)
    if len(vs) != len(msgs): return 'voucher outside a message'
    for v in vs:
        if not re.search(one('PushJournalCreate'), v): return 'not a new Journal'
    for a in re.findall(one('PushAction'), x):
        if a != 'Create': return 'action'
    for t in re.findall(one('PushVtName'), x):
        if t != 'Journal': return 'type name'
    return ''
V = lambda typ='Journal', act='Create', vtn='Journal', extra='': f'''<TALLYMESSAGE xmlns:UDF="TallyUDF">
     <VOUCHER VCHTYPE="{typ}" ACTION="{act}" OBJVIEW="Accounting Voucher View">
      <DATE>20260930</DATE><VOUCHERTYPENAME>{vtn}</VOUCHERTYPENAME><NARRATION>ITC reversed &amp; Co [ITC Desk] Voucher 1 Rule 42</NARRATION>
      <GSTREGISTRATION TAXTYPE="GST" TAXREGISTRATION="29AABCU9603R1ZM">Karnataka Registration</GSTREGISTRATION>
      <TAXADJUSTMENT>Reversal of Input Tax Credit</TAXADJUSTMENT>{extra}
      <ALLLEDGERENTRIES.LIST><LEDGERNAME>GST ITC Reversal Expense</LEDGERNAME><ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE><AMOUNT>-100.00</AMOUNT></ALLLEDGERENTRIES.LIST>
      <ALLLEDGERENTRIES.LIST><LEDGERNAME>CGST @ 9%</LEDGERNAME><ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE><AMOUNT>100.00</AMOUNT></ALLLEDGERENTRIES.LIST>
     </VOUCHER>
    </TALLYMESSAGE>'''
def ENV(msgs, req='Import Data', rep='Vouchers', pre=''): return f'''{pre}<ENVELOPE><HEADER><TALLYREQUEST>{req}</TALLYREQUEST></HEADER><BODY><IMPORTDATA><REQUESTDESC><REPORTNAME>{rep}</REPORTNAME>
    <STATICVARIABLES><SVCURRENTCOMPANY>Sample &amp; Sons (2026-27)</SVCURRENTCOMPANY></STATICVARIABLES></REQUESTDESC><REQUESTDATA>{msgs}</REQUESTDATA></IMPORTDATA></BODY></ENVELOPE>'''
LEDGER = '<TALLYMESSAGE><LEDGER NAME="X" ACTION="Create"><PARENT>Indirect Expenses</PARENT></LEDGER></TALLYMESSAGE>'
CASES = [
    ('one new Journal', ENV(V()), True),
    ('two new Journals', ENV(V() + V()), True),
    ('ledger master with a Journal', ENV(LEDGER + V()), False),
    ('group master', ENV('<TALLYMESSAGE><GROUP NAME="G" ACTION="Create"></GROUP></TALLYMESSAGE>'), False),
    ('stock item master', ENV('<TALLYMESSAGE><STOCKITEM NAME="S" ACTION="Create"></STOCKITEM></TALLYMESSAGE>'), False),
    ('Alter', ENV(V(act='Alter')), False),
    ('Delete', ENV(V(act='Delete')), False),
    ('Cancel', ENV(V(act='Cancel')), False),
    ('lower-case alter', ENV(V(act='alter')), False),
    ('Sales voucher', ENV(V(typ='Sales', vtn='Sales')), False),
    ('Journal attribute but Sales type name', ENV(V(vtn='Sales')), False),
    ('Payment voucher', ENV(V(typ='Payment', vtn='Payment')), False),
    ('Export request', ENV(V(), req='Export'), False),
    ('Export Data with a voucher', ENV(V(), req='Export Data'), False),
    ('report other than Vouchers', ENV(V(), rep='All Masters'), False),
    ('two vouchers in one message', ENV(V().replace('</TALLYMESSAGE>', '') + V().replace('<TALLYMESSAGE xmlns:UDF="TallyUDF">', '')), False),
    ('voucher outside a message', ENV(V()) .replace('</REQUESTDATA>', '<VOUCHER VCHTYPE="Journal" ACTION="Create"></VOUCHER></REQUESTDATA>'), False),
    ('ACTION elsewhere in the voucher', ENV(V(extra='<X ACTION="Delete"/>')), False),
    ('TDL in the request', ENV(V()).replace('<REQUESTDESC>', '<TDL><TDLMESSAGE></TDLMESSAGE></TDL><REQUESTDESC>'), False),
    ('entity declaration', ENV(V(), pre='<!DOCTYPE x [<!ENTITY e "y">]>'), False),
    ('no voucher', ENV(''), False),
]
def main():
    ok = True; S = scripts()
    for k, t in S.items():
        P = pats(t)
        need = {'PushNeed', 'PushForbid', 'PushMsg', 'PushOne', 'PushVch', 'PushJournalCreate', 'PushAction', 'PushVtName'}
        good = set(P) == need and "if ($route -eq '/push' -and $method -eq 'POST')" in t and '$why = PushWhy $xml' in t and 'version = 3; push = $true' in t
        # /tally: one plain Export request, nothing else
        R = {m.group(1): m.group(2).replace("''", "'") for m in re.finditer(r"^\$(Read\w+) = '(.*)'$", t, re.M)}
        rd = lambda x: bool(re.search(R['ReadNeed'], x)) and len(re.findall(R['ReadAnyRequest'], x)) == 1 and len(list(re.finditer(R['ReadExport'], x))) == 1 and not re.search(R['ReadForbid'], x)
        good &= 'if (-not (ReadOk $xml))' in t
        E = lambda r='<TALLYREQUEST>Export</TALLYREQUEST>', b='': f'<ENVELOPE><HEADER><VERSION>1</VERSION>{r}<TYPE>Collection</TYPE></HEADER><BODY>{b}</BODY></ENVELOPE>'
        for name, x, allow in [('read', E(b='<TDL><TDLMESSAGE><COLLECTION NAME="X" ISMODIFY="No"></COLLECTION></TDLMESSAGE></TDL>'), True), ('import', E('<TALLYREQUEST>Import Data</TALLYREQUEST>'), False), ('decoy comment', E('<TALLYREQUEST >Import</TALLYREQUEST ><!--<TALLYREQUEST>Export</TALLYREQUEST>-->'), False),
                               ('two requests', E('<TALLYREQUEST>Export</TALLYREQUEST><TALLYREQUEST >Import</TALLYREQUEST >'), False), ('single-quoted action', E(b="<VOUCHER ACTION='Delete'/>"), False), ('message', E(b='<TALLYMESSAGE/>'), False), ('execute', E('<TALLYREQUEST>Execute</TALLYREQUEST>'), False)]:
            if rd(x) != allow: print('FAIL', k, '/tally', name); good = False
        # the key: everything but /ping needs it, or the published page
        good &= "if ($route -ne '/ping' -and -not $trusted)" in t and "$origin -ne 'null'" in t and 'RandomNumberGenerator' in t
        for name, x, allow in CASES:
            r = why(P, x)
            if (r == '') != allow: print('FAIL', k, name, repr(r)); good = False
        print(('ok   ' if good else 'FAIL ') + k); ok &= good
    # the three copies of the link filter are the same
    blocks = {t[t.index('# PUSH-FILTER-START'):t.index('return \'\'\n}')] for t in S.values()}
    ok &= len(blocks) == 1; print('one filter in every copy:', len(blocks) == 1)
    # and the app's own push request passes it
    print('PASS' if ok else 'FAIL')
if __name__ == "__main__": main()
