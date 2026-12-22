@echo off
rem ITC Desk study: reads clients' books from TallyPrime, studies them for what can make ITC Desk go wrong, hides
rem every name, and saves one zip per client in "ITC Desk study" on the Desktop, to send for improving ITC Desk.
rem It only reads from Tally (Export requests): it never creates, alters or deletes anything in Tally. Nothing is
rem sent anywhere: you send the zips yourself, after reading the report inside each one.
title ITC Desk study
setlocal
set "SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t = [IO.File]::ReadAllText($env:SELF); Invoke-Expression $t.Substring($t.LastIndexOf('#' + 'PS-START'))"
echo.
pause
exit /b

#PS-START
$ErrorActionPreference = 'Stop'
Write-Host ''
Write-Host ' ITC Desk study' -ForegroundColor Cyan
Write-Host ' Reads from TallyPrime only. Nothing in Tally is changed. Client and party names are hidden in what it saves.'
Write-Host ''

function Esc([string]$s) { [System.Security.SecurityElement]::Escape($s) }
function Req([string]$id, [string]$company, [string]$tdl, [string]$sv) {
  $c = ''; if ($company) { $c = '<SVCURRENTCOMPANY>' + (Esc $company) + '</SVCURRENTCOMPANY>' }
  return '<ENVELOPE><HEADER><VERSION>1</VERSION><TALLYREQUEST>Export</TALLYREQUEST><TYPE>Collection</TYPE><ID>' + $id + '</ID></HEADER><BODY><DESC><STATICVARIABLES><SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>' + $c + $sv + '</STATICVARIABLES><TDL><TDLMESSAGE>' + $tdl + '</TDLMESSAGE></TDL></DESC></BODY></ENVELOPE>'
}
# Send one request to Tally and return the raw bytes of its answer
$script:viaLink = $false
function Ask([int]$port, [string]$xml, [int]$ms) {
  # Same way as the ITC Desk link: straight to Tally on this PC, never through the Windows proxy. If Tally cannot be
  # reached directly, the requests go through the ITC Desk link (port 9800), the way ITC Desk itself reads Tally.
  $url = 'http://127.0.0.1:' + $port + '/'; if ($script:viaLink) { $url = 'http://127.0.0.1:9800/tally?port=' + $port; try { $url += '&k=' + [regex]::Match([IO.File]::ReadAllText((Join-Path $env:LOCALAPPDATA 'ITC Desk\ITC Desk key.js')), '[0-9a-f]{32}').Value } catch { } }
  $req = [System.Net.HttpWebRequest]::Create($url); $req.Proxy = $null
  $req.Method = 'POST'; $req.ContentType = 'text/xml;charset=utf-8'; $req.Timeout = $ms; $req.ReadWriteTimeout = $ms
  $body = [Text.Encoding]::UTF8.GetBytes($xml); $req.ContentLength = $body.Length
  $s = $req.GetRequestStream(); $s.Write($body, 0, $body.Length); $s.Close()
  $resp = $req.GetResponse(); $rs = $resp.GetResponseStream(); $ms2 = New-Object IO.MemoryStream
  $rs.CopyTo($ms2); $resp.Close()
  return ,$ms2.ToArray()
}
function AsText([byte[]]$b) {
  if ($b.Length -ge 2 -and $b[0] -eq 0xFF -and $b[1] -eq 0xFE) { return [Text.Encoding]::Unicode.GetString($b, 2, $b.Length - 2) }
  if ($b.Length -ge 4 -and $b[1] -eq 0 -and $b[3] -eq 0) { return [Text.Encoding]::Unicode.GetString($b) }
  return [Text.Encoding]::UTF8.GetString($b)
}
function Unesc([string]$s) { return $s.Replace('&lt;', '<').Replace('&gt;', '>').Replace('&quot;', '"').Replace('&apos;', "'").Replace('&amp;', '&') }

# 1. Find Tally (ports 9000 to 9010) and its loaded companies
$compReq = Req 'ITCDeskCompanies' '' '<COLLECTION NAME="ITCDeskCompanies" ISMODIFY="No"><TYPE>Company</TYPE><FETCH>Name, StartingFrom, BooksFrom</FETCH></COLLECTION>'
# Company names: TallyPrime writes them either as <COMPANY NAME="..."> or as a <NAME> line inside each company
function CompanyNames([string]$t) {
  $out = @()
  foreach ($blk in [regex]::Matches($t, '<COMPANY[\s>][\s\S]*?</COMPANY>')) {
    $b = $blk.Value; $n = ''
    $a = [regex]::Match($b, '^<COMPANY[^>]*\sNAME="([^"]*)"'); if ($a.Success) { $n = $a.Groups[1].Value }
    if (-not $n) { $e = [regex]::Match($b, '<NAME[^>]*>([^<]*)</NAME>'); if ($e.Success) { $n = $e.Groups[1].Value } }
    $n = (Unesc $n).Trim(); if ($n -and $out -notcontains $n) { $out += $n }
  }
  return ,$out
}
$port = 0; $names = @(); $seen = @()
# Ask Windows whether Tally is running and which ports it is listening on; those are tried first
$tallyProc = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^tally' })
if (-not $tallyProc.Count) {
  Write-Host ' TallyPrime is not running on this PC.' -ForegroundColor Red
  Write-Host ' Open TallyPrime, load the company, and run this again.'
  return
}
$listen = @()
try { $listen = @(Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object { $tallyProc.Id -contains $_.OwningProcess } | ForEach-Object { [int]$_.LocalPort } | Sort-Object -Unique) } catch { }
if ($listen.Count) { Write-Host (' Tally is running and listening on port ' + ($listen -join ', ') + '.') }
else { Write-Host ' Tally is running, but Windows shows it listening on no port: its Connectivity setting is not active yet.' -ForegroundColor Yellow }
$ports = @($listen) + @(9000..9010 | Where-Object { $listen -notcontains $_ })
foreach ($p in $ports) {
  $wait = 3000; if ($listen -contains $p -or ($p -eq 9000 -and -not $listen.Count)) { $wait = 30000; Write-Host " Asking Tally on port $p for its companies (up to 30 seconds if Tally is busy)..." }
  try {
    $t = AsText (Ask $p $compReq $wait)
    $found = CompanyNames $t
    if ($found.Count) { $port = $p; $names = $found; break }
    $seen += "port ${p}: Tally answered, but no company is loaded (first part of its answer: " + ($t.Substring(0, [Math]::Min(200, $t.Length)) -replace '\s+', ' ') + ')'
  } catch { if ($p -eq 9000 -or $listen -contains $p) { $seen += "port ${p}: $($_.Exception.Message)" } }
}
if (-not $port) {
  # Not reachable directly: try through the ITC Desk link, which ITC Desk itself uses
  try {
    $script:viaLink = $true
    $t = AsText (Ask 9000 $compReq 30000); $found = CompanyNames $t
    if ($found.Count) { $port = 9000; $names = $found; Write-Host ' Reading through the ITC Desk link.' } else { $script:viaLink = $false; $seen += 'ITC Desk link: answered, but no company was listed' }
  } catch { $script:viaLink = $false; $seen += "ITC Desk link (port 9800): $($_.Exception.Message). Open ITC Desk from its Desktop icon to start the link." }
}
if (-not $port) {
  Write-Host ' TallyPrime was not found.' -ForegroundColor Red
  foreach ($x in $seen) { Write-Host (' ' + $x) -ForegroundColor Yellow }
  if (-not $listen.Count) {
    Write-Host ' Tally is open but not serving other programs. In Tally: F1 (Help) > Settings > Connectivity > Client/Server configuration:'
    Write-Host ' TallyPrime is acting as: Both, Port: 9000. Save, then close Tally completely and open it again (the setting starts only after a restart).'
  } else {
    Write-Host ' Tally is listening but did not answer: it may be busy (an ITC Desk read, a report, or a message box on its screen).'
    Write-Host ' Look at the Tally window, close any message box, wait until Tally responds, and run this again.'
  }
  return
}

$fetch = 'Date, VoucherTypeName, VoucherNumber, Reference, ReferenceDate, PartyLedgerName, IsReverseChargeApplicable, TaxAdjustment, IsCancelled, IsOptional, AllLedgerEntries.LedgerName, AllLedgerEntries.Amount, LedgerEntries.LedgerName, LedgerEntries.Amount, AllInventoryEntries.AccountingAllocations.LedgerName, AllInventoryEntries.AccountingAllocations.Amount, Narration'
Write-Host " Tally found on port $port. Companies loaded:"
for ($i = 0; $i -lt $names.Count; $i++) { Write-Host ('   ' + ($i + 1) + '. ' + $names[$i]) }
Write-Host ''
$picks = @(1)
if ($names.Count -gt 1) {
  $ans = Read-Host ' Type the numbers of the companies to study (for example 1,3,4), or ALL'
  if ($ans -match '^\s*all\s*$') { $picks = 1..$names.Count } else { $picks = @($ans -split '[,\s]+' | Where-Object { $_ -match '^\d+$' } | ForEach-Object { [int]$_ } | Where-Object { $_ -ge 1 -and $_ -le $names.Count } | Select-Object -Unique) }
}
if (-not $picks.Count) { Write-Host ' No company chosen.' -ForegroundColor Red; return }
$fy = [int](Read-Host ' Financial year: type the first year (for FY 2022-23 type 2022)')
if ($fy -lt 2017 -or $fy -gt 2040) { Write-Host ' Not a year.' -ForegroundColor Red; return }

$outDir = Join-Path ([Environment]::GetFolderPath('Desktop')) 'ITC Desk study'
New-Item -ItemType Directory -Path $outDir -Force | Out-Null
$keyFile = Join-Path $outDir 'KEEP IN OFFICE - client codes.txt'
$mon = @('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')

# ---------- Reading XML from Tally, whatever characters it holds ----------
function LoadXml([string]$text) {
  $set = New-Object Xml.XmlReaderSettings; $set.CheckCharacters = $false; $set.DtdProcessing = 'Ignore'
  $r = [Xml.XmlReader]::Create((New-Object IO.StringReader $text), $set)
  $d = New-Object Xml.XmlDocument; $d.Load($r); $r.Close(); return $d
}
function Kid($n, [string]$tag) { if (-not $n) { return '' }; $x = $n.SelectSingleNode($tag); if ($x) { return $x.InnerText.Trim() }; return '' }
function Amt($n) { $t = Kid $n 'AMOUNT'; $v = 0.0; [void][double]::TryParse(($t -replace '[^0-9.\-]', ''), [ref]$v); return $v }

# ---------- Hiding who the client and its parties are ----------
# Kept: ledgers of purchases, sales, expenses, incomes, GST, fixed assets, and stock items (what is bought and sold).
# Hidden: the company, every party, bank, cash, capital, loan and deposit ledger, GSTINs, PANs, phone numbers,
# e-mails, addresses, and any word of a hidden name inside a narration.
$PARTYGRP = 'sundry|bank|cash|capital|loan|branch|deposit|suspense|investment'
function Study-Company([string]$company, [int]$idx) {
  $code = 'C' + ([BitConverter]::ToString((New-Object Security.Cryptography.SHA256Managed).ComputeHash([Text.Encoding]::UTF8.GetBytes($company + '|ITC Desk'))) -replace '-', '').Substring(0, 6)
  $dir = Join-Path $env:TEMP ('ITC_Desk_study_' + $code); if (Test-Path $dir) { Remove-Item $dir -Recurse -Force }
  New-Item -ItemType Directory -Path $dir | Out-Null
  $raw = @{}; $log = New-Object System.Collections.Generic.List[string]
  $log.Add("code=$code"); $log.Add("fy=$fy"); $log.Add('started=' + (Get-Date -Format s))
  function Get1([string]$file, [string]$xml, [string]$what, [int]$ms = 300000) {
    $t0 = Get-Date
    for ($try = 1; $try -le 2; $try++) {
      try { $b = Ask $port $xml $ms; $raw[$file] = AsText $b; $log.Add("$file ok bytes=$($b.Length) ms=$([int]((Get-Date) - $t0).TotalMilliseconds)"); return $true }
      catch { $log.Add("$file try $try failed: $($_.Exception.Message)"); Write-Host "   $what : Tally did not answer. Waiting 20 s, then trying once more..." -ForegroundColor Yellow; Start-Sleep -Seconds 20 }
    }
    return $false
  }
  Write-Host ''
  Write-Host " [$idx] Reading company $code, FY $fy-$(($fy + 1) % 100). Tally stays usable; this takes a few minutes." -ForegroundColor Cyan
  [void](Get1 'companies.xml' $compReq 'companies' 30000)
  [void](Get1 'ledgers.xml' (Req 'ITCDeskLedgers' $company '<COLLECTION NAME="ITCDeskLedgers" ISMODIFY="No"><TYPE>Ledger</TYPE><FETCH>Name, Parent, TaxType, GSTDutyHead</FETCH><COMPUTE>PrimaryGroup:$_PrimaryGroup</COMPUTE></COLLECTION>') 'ledgers')
  [void](Get1 'voucher_types.xml' (Req 'ITCDeskVchTypes' $company '<COLLECTION NAME="ITCDeskVchTypes" ISMODIFY="No"><TYPE>VoucherType</TYPE><FETCH>Name, Parent</FETCH></COLLECTION>') 'voucher types')
  $failed = 0
  for ($k = 0; $k -lt 12; $k++) {
    $first = (Get-Date -Year $fy -Month 4 -Day 1).Date.AddMonths($k); $last = $first.AddMonths(1).AddDays(-1).Day
    $m = $mon[$first.Month - 1]; $y = $first.Year; $ym = '{0}{1:00}' -f $y, $first.Month
    Write-Host ('   ' + $first.ToString('MMMM yyyy') + '...') -NoNewline
    for ($d1 = 1; $d1 -le $last; $d1 += 4) {
      $d2 = [Math]::Min($d1 + 3, $last)
      $ymd1 = '{0}{1:00}' -f $ym, $d1; $ymd2 = '{0}{1:00}' -f $ym, $d2
      $tdl = '<COLLECTION NAME="ITCDeskVch" ISMODIFY="No"><TYPE>Voucher</TYPE><FETCH>' + $fetch + '</FETCH><FILTER>ITCDeskInDays</FILTER></COLLECTION><SYSTEM TYPE="Formulae" NAME="ITCDeskInDays">$Date &gt;= $$Date:"' + $d1 + '-' + $m + '-' + $y + '" AND $Date &lt;= $$Date:"' + $d2 + '-' + $m + '-' + $y + '"</SYSTEM>'
      if (-not (Get1 "vch_$ymd1.xml" (Req 'ITCDeskVch' $company $tdl ('<SVFROMDATE>' + $ymd1 + '</SVFROMDATE><SVTODATE>' + $ymd2 + '</SVTODATE>')) "$d1-$d2 $m")) { $failed++ }
      Start-Sleep -Milliseconds 400
    }
    # Tally's own figures for the month, to check ITC Desk against: the total of every ledger, and the number of vouchers
    $sv = '<SVFROMDATE>' + $ym + '01</SVFROMDATE><SVTODATE>' + $ym + ('{0:00}' -f $last) + '</SVTODATE>'
    $src = '<COLLECTION NAME="ITCDeskSrc" ISMODIFY="No"><TYPE>Voucher</TYPE><FILTER>ITCDeskInMonthReal</FILTER></COLLECTION><SYSTEM TYPE="Formulae" NAME="ITCDeskInMonthReal">$Date &gt;= $$Date:"1-' + $m + '-' + $y + '" AND $Date &lt;= $$Date:"' + $last + '-' + $m + '-' + $y + '" AND NOT $IsOptional</SYSTEM>'
    [void](Get1 "tally_totals_$ym.xml" (Req 'ITCDeskAggL' $company ($src + '<COLLECTION NAME="ITCDeskAggL" ISMODIFY="No"><SOURCECOLLECTION>ITCDeskSrc</SOURCECOLLECTION><WALK>AllLedgerEntries</WALK><BY>ITCLed:$LedgerName</BY><AGGRCOMPUTE>ITCAmt:SUM:$Amount</AGGRCOMPUTE></COLLECTION>') $sv) 'Tally totals' 120000)
    [void](Get1 "tally_itemtotals_$ym.xml" (Req 'ITCDeskAggI' $company ($src + '<COLLECTION NAME="ITCDeskAggI" ISMODIFY="No"><SOURCECOLLECTION>ITCDeskSrc</SOURCECOLLECTION><WALK>AllInventoryEntries, AccountingAllocations</WALK><BY>ITCLed:$LedgerName</BY><AGGRCOMPUTE>ITCAmt:SUM:$Amount</AGGRCOMPUTE></COLLECTION>') $sv) 'Tally totals of stock lines' 120000)
    $cnt = '<COLLECTION NAME="ITCDeskCntEx" ISMODIFY="No"><TYPE>Voucher</TYPE><FILTER>ITCDeskCntDays</FILTER></COLLECTION><COLLECTION NAME="ITCDeskCnt" ISMODIFY="No"><SOURCECOLLECTION>ITCDeskCntEx</SOURCECOLLECTION><BY>Date : $Date</BY><AGGRCOMPUTE>Count : SUM : $$Number:1</AGGRCOMPUTE></COLLECTION><SYSTEM TYPE="Formulae" NAME="ITCDeskCntDays">$Date &gt;= $$Date:"1-' + $m + '-' + $y + '" AND $Date &lt;= $$Date:"' + $last + '-' + $m + '-' + $y + '"</SYSTEM>'
    [void](Get1 "tally_count_$ym.xml" (Req 'ITCDeskCnt' $company $cnt $sv) 'Tally voucher count' 60000)
    Write-Host ' done'
  }
  $log.Add("failed_parts=$failed")

  # ---------- The study: what in these books can make ITC Desk go wrong ----------
  Write-Host '   Studying the books...'
  $L = @{}; $hide = @{}; $nP = 0
  try {
    $ld = LoadXml $raw['ledgers.xml']
    foreach ($lg in $ld.SelectNodes('//LEDGER')) {
      $n = $lg.GetAttribute('NAME'); if (-not $n) { $n = Kid $lg 'NAME' }; if (-not $n) { continue }
      $prim = (Kid $lg 'PRIMARYGROUP').ToLower(); $par = (Kid $lg 'PARENT').ToLower(); $duty = (Kid $lg 'GSTDUTYHEAD').ToLower()
      $gst = ($par -match 'duties|gst|tax' -or $prim -match 'duties') -and ($duty -or $n -match '(?i)\b(igst|cgst|sgst|utgst|cess)\b|integrated|central tax|state tax')
      $L[$n.ToLower()] = @{ name = $n; prim = $prim; par = $par; gst = $gst }
      if (-not $gst -and ($prim -match $PARTYGRP -or $par -match $PARTYGRP) -and $par -notmatch 'duties|tax') { $nP++; $ps = 'Party ' + $nP.ToString('0000'); $hide[$n] = $ps
        foreach ($al in $lg.SelectNodes('.//NAME')) { $a = $al.InnerText.Trim(); if ($a -and -not $hide.ContainsKey($a)) { $hide[$a] = $ps } } }
    }
  } catch { $log.Add('ledgers unreadable: ' + $_.Exception.Message) }
  $vt = @{}
  try { $vd = LoadXml $raw['voucher_types.xml']; $by = @{}; foreach ($v in $vd.SelectNodes('//VOUCHERTYPE')) { $n = $v.GetAttribute('NAME'); if (-not $n) { $n = Kid $v 'NAME' }; $by[$n] = Kid $v 'PARENT' }
    foreach ($n in @($by.Keys)) { $b = $n; $g = 0; while ($by[$b] -and $by[$b] -ne $b -and $g -lt 10) { $b = $by[$b]; $g++ }; $vt[$n.ToLower()] = $b.ToLower() } } catch { }
  $isGst = { param($n) $x = $L[[string]$n.ToLower()]; return ($x -and $x.gst) }
  $isParty = { param($n) return $hide.ContainsKey([string]$n) }
  $S = [ordered]@{}; foreach ($k in 'vouchers', 'purchase', 'sales', 'journal', 'payment', 'debitnote', 'creditnote', 'withItems', 'purWithItems', 'purNoItems', 'narrFilled', 'narrVehicle', 'jnlGstNoAdj', 'jnlGstNoAdjTax', 'blindShare', 'rcmNoDetail', 'rcmNamedNoGst', 'rcmNamedValue', 'salesMixed', 'salesItemsNoTaxability', 'loadBills', 'loadLinkable', 'gstUnreg', 'ineligible', 'cancelled', 'optional', 'gstPayOnly') { $S[$k] = 0 }
  $mine = @{}; $examples = @{}
  function Ex([string]$k, [string]$t) { if (-not $examples[$k]) { $examples[$k] = New-Object System.Collections.Generic.List[string] }; if ($examples[$k].Count -lt 5) { $examples[$k].Add($t) } }
  $loadRe = '(?i)freight|cartage|carriage|transport|lorry|truck|tempo|hamali|coolie|loading|unloading|\bgta\b'
  $vehRe = '(?i)\b[A-Z]{2}[\s\-.]*\d{1,2}[\s\-.]*[A-Z]{0,3}[\s\-.]*\d{3,4}\b'
  foreach ($f in @($raw.Keys | Where-Object { $_ -like 'vch_*' } | Sort-Object)) {
    try { $doc = LoadXml $raw[$f] } catch { $log.Add("$f unreadable: " + $_.Exception.Message); continue }
    foreach ($v in $doc.SelectNodes('//VOUCHER')) {
      $S.vouchers++
      $type = Kid $v 'VOUCHERTYPENAME'; $b = $vt[$type.ToLower()]; if (-not $b) { $b = $type.ToLower() }
      $no = Kid $v 'VOUCHERNUMBER'; $dt = Kid $v 'DATE'; $tag = "$dt $type $no"
      if ((Kid $v 'ISCANCELLED') -match 'Yes') { $S.cancelled++; continue }
      if ((Kid $v 'ISOPTIONAL') -match 'Yes') { $S.optional++; continue }
      $lines = @($v.SelectNodes('ALLLEDGERENTRIES.LIST')); if (-not $lines.Count) { $lines = @($v.SelectNodes('LEDGERENTRIES.LIST')) }
      $inv = @($v.SelectNodes('ALLINVENTORYENTRIES.LIST') | Where-Object { Kid $_ 'STOCKITEMNAME' }) + @($v.SelectNodes('INVENTORYENTRIES.LIST') | Where-Object { Kid $_ 'STOCKITEMNAME' })
      $narr = Kid $v 'NARRATION'; $adj = Kid $v 'TAXADJUSTMENT'; $party = Kid $v 'PARTYLEDGERNAME'
      $rcm = (Kid $v 'ISREVERSECHARGEAPPLICABLE') -match 'Yes' -or ($v.OuterXml -match '<GSTOVRDNISREVCHARGEAPPL[^>]*>\s*(Yes|Applicable)')
      if ($narr) { $S.narrFilled++; if ($narr -match $vehRe) { $S.narrVehicle++ } }
      if ($inv.Count) { $S.withItems++ }
      if ($v.OuterXml -match '<GSTOVRDNINELIGIBLEITC[^>]*>\s*(Yes|Applicable)') { $S.ineligible++ }
      # Our own totals by ledger, to set against Tally's
      $ym = 'x'; if ($dt.Length -ge 6) { $ym = $dt.Substring(0, 6) }
      $tl = $v.SelectNodes('ALLLEDGERENTRIES.LIST'); if (-not $tl.Count) { $tl = $v.SelectNodes('LEDGERENTRIES.LIST | ALLINVENTORYENTRIES.LIST/ACCOUNTINGALLOCATIONS.LIST | INVENTORYENTRIES.LIST/ACCOUNTINGALLOCATIONS.LIST') }
      foreach ($e in $tl) {
        $n = Kid $e 'LEDGERNAME'; if (-not $n) { continue }
        $k2 = "$ym|$n"; $mine[$k2] = [double]$mine[$k2] + (Amt $e)
      }
      $gstDr = 0.0; $gstAny = $false
      foreach ($e in $lines) { $n = Kid $e 'LEDGERNAME'; if (& $isGst $n) { $gstAny = $true; $a = Amt $e; if ($a -lt 0) { $gstDr += -$a } } }
      $exp = @($lines | Where-Object { $n = Kid $_ 'LEDGERNAME'; $n -and -not (& $isGst $n) -and -not (& $isParty $n) -and $n -ne $party -and (Amt $_) -lt 0 -and $n -notmatch '(?i)round'})
      if ($b -match 'purchase') {
        $S.purchase++; if ($inv.Count) { $S.purWithItems++ } elseif ($gstDr -gt 0) { $S.purNoItems++ }
        if ($exp.Count -gt 1 -and $gstDr -gt 0) {
          $unk = @($exp | Where-Object { -not $_.SelectSingleNode('.//RATEDETAILS.LIST/GSTRATE') -and (Kid $_ 'LEDGERNAME') -notmatch '\d+(\.\d+)?\s*%' })
          if ($unk.Count) { $S.blindShare++; Ex 'blindShare' $tag }
        }
        $rt = Kid $v 'GSTREGISTRATIONTYPE'
        if ($gstDr -gt 0 -and -not $rcm -and $rt -match '(?i)unregistered|consumer|composition') { $S.gstUnreg++; Ex 'gstUnreg' $tag }
      }
      if ($b -match 'debit note') { $S.debitnote++ }
      if ($b -match 'credit note') { $S.creditnote++ }
      if ($b -match 'journal') {
        $S.journal++
        if ($gstAny -and $adj -notmatch '(?i)input tax credit|reversal') { $S.jnlGstNoAdj++; $S.jnlGstNoAdjTax += $gstDr; Ex 'jnlGstNoAdj' $tag }
      }
      if ($b -match 'payment') {
        $S.payment++
        if ($rcm -and -not (Kid $v 'PARTYGSTIN') -and -not (Kid $v 'GSTREGISTRATIONTYPE') -and -not (Kid $v 'STATENAME') -and -not (Kid $v 'PLACEOFSUPPLY')) { $S.rcmNoDetail++; Ex 'rcmNoDetail' $tag }
        if ($gstAny -and -not $exp.Count) { $S.gstPayOnly++ }
      }
      if ($b -match 'payment|journal|receipt' -and -not $gstAny -and -not $rcm) {
        foreach ($e in $lines) { $n = Kid $e 'LEDGERNAME'; if ($n -match '(?i)(^|[\s\-_(])rcm\b|reverse\s*charge') { $S.rcmNamedNoGst++; $S.rcmNamedValue += -(Amt $e); Ex 'rcmNamedNoGst' "$tag : $n" } }
      }
      foreach ($e in $exp) { $n = Kid $e 'LEDGERNAME'; if ($n -match $loadRe) { $S.loadBills++; if ($narr -match $vehRe -or (Kid $v 'REFERENCE') -or ($party -and $L[$party.ToLower()] -and $L[$party.ToLower()].prim -notmatch 'bank|cash')) { $S.loadLinkable++ }; break } }
      if ($b -match 'sales' -and -not $rcm) {
        $S.sales++
        $goods = 0.0; foreach ($x in $inv) { $goods += [Math]::Abs((Amt $x)) }
        $gstCr = 0.0; foreach ($e in $lines) { if (& $isGst (Kid $e 'LEDGERNAME')) { $a = Amt $e; if ($a -gt 0) { $gstCr += $a } } }
        if ($goods -gt 0 -and $gstCr -gt 0.01 -and ($gstCr / $goods) -lt 0.045) { $S.salesMixed++; Ex 'salesMixed' $tag }
        if ($inv.Count -and @($inv | Where-Object { -not (Kid $_ 'GSTOVRDNTAXABILITY') -and -not (Kid $_ 'TAXABILITY') }).Count) { $S.salesItemsNoTaxability++ }
      }
    }
  }
  # Every voucher read? Our ledger totals against Tally's own, month by month (GST, purchase, sales and expense ledgers)
  $diff = New-Object System.Collections.Generic.List[string]; $tallyN = 0
  # Tally's totals: all ledger entries, plus the stock lines' ledgers when Tally does not already count them there
  $readTot = { param($f) $o = @{}; if ($raw[$f]) { try { $d = LoadXml $raw[$f]; foreach ($r in $d.SelectNodes('//COLLECTION/*')) { $n = Kid $r 'ITCLED'; if (-not $n) { continue }; $tv = 0.0; [void][double]::TryParse(((Kid $r 'ITCAMT') -replace '[^0-9.\-]', ''), [ref]$tv); $o[$n] = [double]$o[$n] + $tv } } catch { } }; return $o }
  foreach ($f in @($raw.Keys | Where-Object { $_ -like 'tally_totals_*' } | Sort-Object)) {
    $ym = $f.Substring(13, 6)
    $tot = & $readTot $f; $ti = & $readTot "tally_itemtotals_$ym.xml"
    if (-not (@($ti.Keys).Count -gt 0 -and @($ti.Keys | Where-Object { -not $tot.ContainsKey($_) }).Count -eq 0)) { foreach ($n in @($ti.Keys)) { $tot[$n] = [double]$tot[$n] + $ti[$n] } }
    foreach ($n in @($tot.Keys)) {
      if (& $isParty $n) { continue }
      $tv = $tot[$n]; $tallyN++
      $mv = [double]$mine["$ym|$n"]
      if ([Math]::Abs([Math]::Abs($tv) - [Math]::Abs($mv)) -gt 1) { $diff.Add("$ym  $n : Tally $([Math]::Round($tv, 2))  read $([Math]::Round($mv, 2))") }
    }
  }
  $cntT = 0
  foreach ($f in @($raw.Keys | Where-Object { $_ -like 'tally_count_*' })) { foreach ($m2 in [regex]::Matches($raw[$f], '<COUNT[^>]*>\s*([\d.]+)')) { $cntT += [int][double]$m2.Groups[1].Value } }
  $pc = { param($a, $b) if ($b) { return [Math]::Round(100.0 * $a / $b) } else { return 0 } }
  $rep = New-Object System.Collections.Generic.List[string]
  $rep.Add("ITC Desk study, company $code, FY $fy-$(($fy + 1) % 100)   (names of the client and its parties are hidden)")
  $rep.Add('')
  $rep.Add("Vouchers read: $($S.vouchers)" + $(if ($cntT) { "   Tally counts: $cntT" + $(if ($cntT -gt $S.vouchers) { '   <-- NOT ALL READ' } else { '' }) } else { '' }) + $(if ($failed) { "   ($failed part(s) not answered by Tally)" } else { '' }))
  $rep.Add("Purchase $($S.purchase), sales $($S.sales), journal $($S.journal), payment $($S.payment), debit notes $($S.debitnote), credit notes $($S.creditnote), cancelled $($S.cancelled), optional $($S.optional)")
  $rep.Add("Books: $(& $pc $S.purWithItems $S.purchase)% of purchase bills carry stock items; GST purchase bills without items: $($S.purNoItems)")
  $rep.Add("Narration filled on $(& $pc $S.narrFilled $S.vouchers)% of vouchers; a vehicle number in $($S.narrVehicle)")
  $rep.Add('')
  $rep.Add('Where ITC Desk may go wrong on these books (each is checked when the data is studied with ITC Desk):')
  $chk = @(
    @('jnlGstNoAdj', "Journals touching GST ledgers without the GST stat adjustment: $($S.jnlGstNoAdj) (GST Rs $([Math]::Round($S.jnlGstNoAdjTax, 2))). ITC Desk leaves these out."),
    @('blindShare', "Purchase bills with more than one purchase or expense line and no GST rate on a line: $($S.blindShare). The bill's tax is shared by value."),
    @('rcmNoDetail', "Reverse charge payments without the party's GST details: $($S.rcmNoDetail). Tally's GSTR-3B may leave them out."),
    @('rcmNamedNoGst', "Lines on RCM-named ledgers in payments or journals without GST lines: $($S.rcmNamedNoGst) (value Rs $([Math]::Round($S.rcmNamedValue, 2))). ITC Desk estimates their tax at 5% or 18%."),
    @('salesMixed', "Sales bills charging GST below 4.5% of the goods (taxable and exempt goods on one bill): $($S.salesMixed)."),
    @('x', "Sales bills with stock items but no taxability on the items: $($S.salesItemsNoTaxability)."),
    @('x', "Freight, loading and hamali bills: $($S.loadBills); with something to link them to a purchase (bill number, vehicle number or supplier): $($S.loadLinkable)."),
    @('gstUnreg', "GST purchase bills from suppliers Tally shows as unregistered or composition: $($S.gstUnreg)."),
    @('x', "Lines marked Ineligible ITC: $($S.ineligible). Payments of GST itself: $($S.gstPayOnly).")
  )
  foreach ($c in $chk) { $rep.Add(' - ' + $c[1]); if ($examples[$c[0]]) { $rep.Add('     e.g. ' + ($examples[$c[0]] -join '; ')) } }
  $rep.Add('')
  $rep.Add("Every voucher read, ledger by ledger against Tally's own totals ($tallyN ledger-months compared): " + $(if ($diff.Count) { "$($diff.Count) differ" } else { 'all agree' }))
  foreach ($x in ($diff | Select-Object -First 40)) { $rep.Add('   ' + $x) }

  # ---------- Hide names, then save ----------
  if ($hide.Count -eq 0) {
    Write-Host '   The party names could not be hidden, so nothing was saved for this company.' -ForegroundColor Red
    Write-Host ('   ' + ($log | Where-Object { $_ -match 'unreadable' } | Select-Object -First 1))
    Remove-Item $dir -Recurse -Force; return
  }
  $gstinRe = [regex]'\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b'; $panRe = [regex]'\b[A-Z]{5}\d{4}[A-Z]\b'
  $gmap = @{}
  $words = New-Object 'System.Collections.Generic.HashSet[string]'
  $common = 'transport|transports|logistics|roadways|carriers|carrier|freight|cargo|movers|traders|trading|enterprises|enterprise|company|industries|agencies|agency|stores|store|limited|private|pvt|ltd|and|the|sons|brothers|bank|account|cash|capital|loan|loans|india|corporation|services|service|mills|foods|steel|cement|rice|sri|shri|new|co'
  foreach ($n in @($hide.Keys) + @($company)) { foreach ($w in ($n -split '[^A-Za-z]+')) { if ($w.Length -ge 4 -and $w -notmatch "^(?i)($common)$") { [void]$words.Add($w.ToLower()) } } }
  $hideX = @{}; foreach ($k in $hide.Keys) { $hideX[[Security.SecurityElement]::Escape($k)] = $hide[$k]; $hideX[$k] = $hide[$k] }
  $coX = @([Security.SecurityElement]::Escape($company), $company)
  $fyName = 'Client ' + $code
  $mfy = [regex]::Match($company, '(20\d\d)\s*[-\u2013]\s*(20)?(\d\d)\b'); if ($mfy.Success) { $fyName += ', ' + $mfy.Value }
  # Any value that is exactly a hidden name, in any tag (ledger lines, bill-wise and bank details, aliases)
  $valRe = [regex]'(>|\sNAME=")([^<"\s][^<"]*)(<|")'
  $Clean = {
    param([string]$t)
    $t = $valRe.Replace($t, { param($m) $v = $m.Groups[2].Value; if ($hideX.ContainsKey($v)) { return $m.Groups[1].Value + $hideX[$v] + $m.Groups[3].Value }; if ($coX -contains $v) { return $m.Groups[1].Value + $fyName + $m.Groups[3].Value }; return $m.Value })
    $t = $gstinRe.Replace($t, { param($m) $g = $m.Value; if (-not $gmap[$g]) { $script:gN++; $gmap[$g] = $g.Substring(0, 2) + 'HIDDN' + $script:gN.ToString('0000') + 'X1Z' + '5' }; return $gmap[$g] })
    $t = $panRe.Replace($t, 'HIDDN0000X')
    $t = [regex]::Replace($t, '(<(NARRATION|[A-Z.]*ADDRESS[A-Z.]*|[A-Z]*PHONE[A-Z]*|[A-Z]*MOBILE[A-Z]*|[A-Z]*EMAIL[A-Z]*|[A-Z]*PINCODE|BASICBUYERNAME|CONSIGNEENAME|BUYERNAME|PARTYNAME|PARTYMAILINGNAME|LEDGERCONTACT|BASICSHIPDOCUMENTNO|ACCOUNTNUMBER|IFSCODE)\b[^>]*>)([^<]*)(<)', {
      param($m) $tg = $m.Groups[2].Value; $v = $m.Groups[3].Value
      if ($tg -ne 'NARRATION') { if ($v.Trim()) { return $m.Groups[1].Value + 'hidden' + $m.Groups[4].Value }; return $m.Value }
      $v = [regex]::Replace($v, '\b\d{10,}\b', '##########'); $v = [regex]::Replace($v, '[\w.+-]+@[\w-]+\.[\w.]+', 'hidden@mail')
      $v = [regex]::Replace($v, '[A-Za-z]+', { param($w) if ($words.Contains($w.Value.ToLower())) { return 'xxx' }; return $w.Value })
      return $m.Groups[1].Value + $v + $m.Groups[4].Value })
    return $t
  }
  foreach ($f in @($raw.Keys)) { [IO.File]::WriteAllText((Join-Path $dir $f), (& $Clean $raw[$f]), (New-Object Text.UTF8Encoding $false)) }
  $repText = (& $Clean ($rep -join "`r`n"))
  [IO.File]::WriteAllText((Join-Path $dir 'study_report.txt'), $repText, (New-Object Text.UTF8Encoding $false))
  $log.Add('finished=' + (Get-Date -Format s))
  [IO.File]::WriteAllLines((Join-Path $dir 'fetch_log.txt'), $log)
  $zip = Join-Path $outDir "ITC Desk study $code FY$fy.zip"
  if (Test-Path $zip) { Remove-Item $zip -Force }
  Compress-Archive -Path (Join-Path $dir '*') -DestinationPath $zip
  Remove-Item $dir -Recurse -Force
  Add-Content -Path $keyFile -Value ("$code = $company (FY $fy-$(($fy + 1) % 100), studied " + (Get-Date -Format 'dd-MM-yyyy') + ')')
  Write-Host ''
  Write-Host $repText
  Write-Host ''
  Write-Host "   Saved: ITC Desk study\ITC Desk study $code FY$fy.zip" -ForegroundColor Green
}

$i = 0
foreach ($p in $picks) { $i++; try { Study-Company $names[$p - 1] $i } catch { Write-Host (" Company $p could not be studied: " + $_.Exception.Message) -ForegroundColor Red } }
Write-Host ''
Write-Host ' Done. Send the zip files in the "ITC Desk study" folder on the Desktop.' -ForegroundColor Green
Write-Host ' Client and party names, GSTINs, PANs, phone numbers, e-mails and addresses are hidden in them.'
Write-Host ' Do NOT send "KEEP IN OFFICE - client codes.txt": it says which code is which client.'
Start-Process explorer.exe "`"$outDir`""
