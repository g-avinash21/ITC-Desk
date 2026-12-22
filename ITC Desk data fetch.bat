@echo off
rem ITC Desk data fetch: reads one company's ledgers and one financial year's vouchers from TallyPrime and saves
rem Tally's answers in one zip file on the Desktop, to send for checking. It only reads from Tally (Export requests):
rem it never creates, alters or deletes anything in Tally. It asks Tally for four days at a time, with a short pause
rem between, so Tally keeps responding. Nothing is sent anywhere else.
title ITC Desk data fetch
setlocal
set "SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t = [IO.File]::ReadAllText($env:SELF); Invoke-Expression $t.Substring($t.LastIndexOf('#' + 'PS-START'))"
echo.
pause
exit /b

#PS-START
$ErrorActionPreference = 'Stop'
Write-Host ''
Write-Host ' ITC Desk data fetch' -ForegroundColor Cyan
Write-Host ' Reads from TallyPrime only. Nothing in Tally is changed.'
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
Write-Host " Tally found on port $port. Companies loaded:"
for ($i = 0; $i -lt $names.Count; $i++) { Write-Host ('   ' + ($i + 1) + '. ' + $names[$i]) }
Write-Host ''
$pick = 1
if ($names.Count -gt 1) { $pick = [int](Read-Host ' Type the number of the company') }
if ($pick -lt 1 -or $pick -gt $names.Count) { Write-Host ' No such number.' -ForegroundColor Red; return }
$company = $names[$pick - 1]
$fy = [int](Read-Host ' Financial year: type the first year (for FY 2022-23 type 2022)')
if ($fy -lt 2017 -or $fy -gt 2040) { Write-Host ' Not a year.' -ForegroundColor Red; return }

# 2. Work folder and the requests
$safe = ($company -replace '[^A-Za-z0-9 _-]', '').Trim(); if (-not $safe) { $safe = 'Company' }
$tag = "ITC_Desk_data_${safe}_FY$fy-$(($fy + 1) % 100)"
$dir = Join-Path $env:TEMP $tag
if (Test-Path $dir) { Remove-Item $dir -Recurse -Force }
New-Item -ItemType Directory -Path $dir | Out-Null
$log = New-Object System.Collections.Generic.List[string]
$log.Add("company=$company"); $log.Add("port=$port"); $log.Add("fy=$fy"); $log.Add('started=' + (Get-Date -Format s))

function Save([string]$file, [string]$xml, [string]$what) {
  $t0 = Get-Date
  for ($try = 1; $try -le 2; $try++) {
    try {
      $b = Ask $port $xml 300000
      [IO.File]::WriteAllBytes((Join-Path $dir $file), $b)
      $log.Add("$file ok bytes=$($b.Length) ms=$([int]((Get-Date) - $t0).TotalMilliseconds)")
      return $true
    } catch {
      $log.Add("$file try $try failed: $($_.Exception.Message)")
      Write-Host "   $what : Tally did not answer ($($_.Exception.Message)). Waiting 20 s, then trying once more..." -ForegroundColor Yellow
      Start-Sleep -Seconds 20
    }
  }
  return $false
}

Write-Host ''
Write-Host " Reading $company, FY $fy-$(($fy + 1) % 100). Tally stays usable; this takes a few minutes." -ForegroundColor Cyan
[void](Save 'companies.xml' $compReq 'companies')
[void](Save 'ledgers.xml' (Req 'ITCDeskLedgers' $company '<COLLECTION NAME="ITCDeskLedgers" ISMODIFY="No"><TYPE>Ledger</TYPE><FETCH>Name, Parent, TaxType, GSTDutyHead</FETCH><COMPUTE>PrimaryGroup:$_PrimaryGroup</COMPUTE></COLLECTION>') 'ledgers')
[void](Save 'voucher_types.xml' (Req 'ITCDeskVchTypes' $company '<COLLECTION NAME="ITCDeskVchTypes" ISMODIFY="No"><TYPE>VoucherType</TYPE><FETCH>Name, Parent</FETCH></COLLECTION>') 'voucher types')
Write-Host '   Ledgers and voucher types read.'

$fetch = 'Date, VoucherTypeName, VoucherNumber, Reference, ReferenceDate, PartyLedgerName, IsReverseChargeApplicable, TaxAdjustment, IsCancelled, IsOptional, AllLedgerEntries.LedgerName, AllLedgerEntries.Amount, LedgerEntries.LedgerName, LedgerEntries.Amount, AllInventoryEntries.AccountingAllocations.LedgerName, AllInventoryEntries.AccountingAllocations.Amount, Narration'
$mon = @('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
$failed = 0
for ($k = 0; $k -lt 12; $k++) {
  $first = (Get-Date -Year $fy -Month 4 -Day 1).Date.AddMonths($k)
  $last = $first.AddMonths(1).AddDays(-1).Day
  Write-Host ('   ' + $first.ToString('MMMM yyyy') + '...') -NoNewline
  for ($d1 = 1; $d1 -le $last; $d1 += 4) {
    $d2 = [Math]::Min($d1 + 3, $last)
    $m = $mon[$first.Month - 1]; $y = $first.Year
    $ymd1 = '{0}{1:00}{2:00}' -f $y, $first.Month, $d1; $ymd2 = '{0}{1:00}{2:00}' -f $y, $first.Month, $d2
    $tdl = '<COLLECTION NAME="ITCDeskVch" ISMODIFY="No"><TYPE>Voucher</TYPE><FETCH>' + $fetch + '</FETCH><FILTER>ITCDeskInDays</FILTER></COLLECTION><SYSTEM TYPE="Formulae" NAME="ITCDeskInDays">$Date &gt;= $$Date:"' + $d1 + '-' + $m + '-' + $y + '" AND $Date &lt;= $$Date:"' + $d2 + '-' + $m + '-' + $y + '"</SYSTEM>'
    $sv = '<SVFROMDATE>' + $ymd1 + '</SVFROMDATE><SVTODATE>' + $ymd2 + '</SVTODATE>'
    if (-not (Save "vch_$ymd1.xml" (Req 'ITCDeskVch' $company $tdl $sv) "$d1-$d2 $m")) { $failed++ }
    Start-Sleep -Milliseconds 400
  }
  Write-Host ' done'
}

# 3. One zip on the Desktop
$log.Add('finished=' + (Get-Date -Format s)); $log.Add("failed_parts=$failed")
[IO.File]::WriteAllLines((Join-Path $dir 'fetch_log.txt'), $log)
$zip = Join-Path ([Environment]::GetFolderPath('Desktop')) ($tag + '.zip')
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path (Join-Path $dir '*') -DestinationPath $zip
Remove-Item $dir -Recurse -Force
Write-Host ''
if ($failed) { Write-Host " $failed part(s) could not be read (Tally did not answer). The rest is saved." -ForegroundColor Yellow }
Write-Host " Saved on the Desktop: $tag.zip" -ForegroundColor Green
Write-Host ' Send this file for checking. It holds this company''s ledgers and vouchers for the year.'
Start-Process explorer.exe "/select,`"$zip`""
