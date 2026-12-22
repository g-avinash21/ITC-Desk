@echo off
rem ITC Desk launcher: double-click to open ITC Desk. It also starts the Tally link in the background,
rem so Auto mode can read from TallyPrime on this computer. The link reads from Tally, and writes only
rem new Journal vouchers you choose to push from the Vouchers tab. Stop it from ITC Desk (Auto > Stop link) or restart the PC.
setlocal
title ITC Desk
cd /d "%~dp0"
rem "ITC Desk.bat link" (used when Windows starts) only starts the Tally link, without opening the page
set "LINKONLY="
if /i "%~1"=="link" set "LINKONLY=1"

rem 0. Install once. A copy run from Downloads puts itself in one fixed folder, makes a Desktop icon "ITC Desk",
rem    starts the Tally link with Windows, moves its downloaded copies (ITC Desk.bat, ITC Desk (4).bat ...) to the
rem    Recycle Bin and hands over to the installed copy. After that, nobody needs to download it again.
set "INST=%LOCALAPPDATA%\ITC Desk"
set "SELF=%~f0"
set "SRCDIR=%~dp0"
if /i "%~dp0"=="%INST%\" goto installed
echo.
echo  Installing ITC Desk on this computer (only once)...
if not exist "%INST%" mkdir "%INST%"
copy /y "%~f0" "%INST%\ITC Desk.bat" >nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "$i = $env:INST; $src = $env:SRCDIR; $pg = Get-ChildItem -LiteralPath $src -File | Where-Object { $_.Name -match '^(itc[ _-]?desk.*|index)\.html?$' } | Sort-Object LastWriteTime -Descending | Select-Object -First 1; $dst = Join-Path $i 'ITC_Desk.html'; if ($pg -and (-not (Test-Path $dst) -or $pg.LastWriteTime -gt (Get-Item $dst).LastWriteTime)) { Copy-Item -LiteralPath $pg.FullName $dst -Force }; $w = New-Object -ComObject WScript.Shell; $d = $w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'ITC Desk.lnk')); $d.TargetPath = (Join-Path $i 'ITC Desk.bat'); $d.WorkingDirectory = $i; $d.WindowStyle = 7; $t = [IO.File]::ReadAllText($env:SELF); $ia = $t.IndexOf('ICO-' + 'START'); $ib = $t.IndexOf('ICO-' + 'END'); $ico = Join-Path $i 'ITC Desk.ico'; if ($ia -gt 0 -and $ib -gt $ia) { try { [IO.File]::WriteAllBytes($ico, [Convert]::FromBase64String(($t.Substring($ia + 9, $ib - $ia - 9) -replace '[^A-Za-z0-9+/=]', ''))) } catch { } }; if (Test-Path $ico) { $d.IconLocation = $ico } else { $d.IconLocation = 'shell32.dll,165' }; $d.Save(); $st = [Environment]::GetFolderPath('Startup'); $lp = Join-Path $i 'ITC Desk link.ps1'; [IO.File]::WriteAllText($lp, $t.Substring($t.LastIndexOf('#' + 'PS-START'))); $k = $w.CreateShortcut((Join-Path $st 'ITC Desk link.lnk')); $k.TargetPath = (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'); $k.Arguments = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File ' + [char]34 + $lp + [char]34; $k.WorkingDirectory = $i; $k.WindowStyle = 7; if (Test-Path $ico) { $k.IconLocation = $ico }; $k.Save(); Remove-Item -LiteralPath (Join-Path $st 'ITC Desk link.bat') -ErrorAction SilentlyContinue; Add-Type -AssemblyName Microsoft.VisualBasic; $dl = @($src, (Join-Path $env:USERPROFILE 'Downloads')) | Select-Object -Unique; Get-ChildItem -LiteralPath $dl -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^ITC Desk ?(\(\d+\))?\.bat$' -and $_.FullName -ne $env:SELF } | ForEach-Object { try { [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($_.FullName, 'OnlyErrorDialogs', 'SendToRecycleBin') } catch { } }"
echo  Done: a Desktop icon "ITC Desk", and the Tally link starts with Windows (hidden, no window).
echo  From now on open ITC Desk from that icon. No need to download this file again.
rem The copy running now goes to the Recycle Bin a few seconds after it hands over
start "" /min powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 5; Add-Type -AssemblyName Microsoft.VisualBasic; try { [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($env:SELF, 'OnlyErrorDialogs', 'SendToRecycleBin') } catch { }"
start "" "%INST%\ITC Desk.bat" %*
exit /b
:installed
echo.
echo  ITC Desk launcher
echo  Folder: %~dp0
echo.

rem 1. Find ITC Desk: the highest version (the number in its footer, "ITC Desk v1.0.15") among the pages here and
rem    any ITC_Desk*.html in Downloads (wherever Windows keeps it), OneDrive Downloads or the Desktop. A newer one is
rem    copied in here, so the Desktop icon always opens the latest version, whatever the files' dates say.
rem 0b. When this computer is online, fetch the latest ITC Desk from GitHub if it is newer than the copy here.
rem    It only downloads (VERSION.txt, then the page if newer); nothing is sent. Offline, this step is skipped.
set "LDIR=%~dp0"
powershell -NoProfile -Command "$i = $env:LDIR; try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $w = New-Object Net.WebClient; $w.Proxy = [Net.WebRequest]::DefaultWebProxy; $r = 'https://raw.githubusercontent.com/g-avinash21/ITC-Desk/main/'; $v = $w.DownloadString($r + 'VERSION.txt').Trim(); $num = { param($t) $m = [regex]::Match($t, '(\d+)\.(\d+)\.(\d+)'); if ($m.Success) { [int]$m.Groups[1].Value * 1000000 + [int]$m.Groups[2].Value * 1000 + [int]$m.Groups[3].Value } else { 0 } }; $best = 0; Get-ChildItem -LiteralPath $i -File | Where-Object { $_.Name -match '^(itc[ _-]?desk.*|index)\.html?$' } | ForEach-Object { $m = [regex]::Match([IO.File]::ReadAllText($_.FullName), 'ITC Desk v(\d+\.\d+\.\d+)'); if ($m.Success) { $x = & $num $m.Groups[1].Value; if ($x -gt $best) { $best = $x } } }; if ((& $num $v) -gt $best) { Write-Host (' Updating ITC Desk to v' + $v + ' from GitHub...'); $t = Join-Path $i 'ITC_Desk_update.tmp'; $w.DownloadFile($r + 'ITC_Desk_office.html', $t); if ([IO.File]::ReadAllText($t) -match ('ITC Desk v' + [regex]::Escape($v))) { Move-Item -LiteralPath $t (Join-Path $i 'ITC_Desk.html') -Force; Write-Host ' Updated.' } else { Remove-Item -LiteralPath $t -Force } } } catch { }"
set "PAGE="
for /f "usebackq delims=" %%F in (`powershell -NoProfile -Command "$i = $env:LDIR; $dl = @((Join-Path $env:USERPROFILE 'Downloads'), [Environment]::GetFolderPath('Desktop')); try { $dl += (New-Object -ComObject Shell.Application).Namespace('shell:Downloads').Self.Path } catch { }; if ($env:OneDrive) { $dl += (Join-Path $env:OneDrive 'Downloads') }; $c = @(Get-ChildItem -LiteralPath $i -File | Where-Object { $_.Name -match '^(itc[ _-]?desk.*|index)\.html?$' }) + @($dl | Select-Object -Unique | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | ForEach-Object { Get-ChildItem -LiteralPath $_ -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^itc[ _-]?desk.*\.html?$' } }); $ver = { param($f) try { $m = [regex]::Match([IO.File]::ReadAllText($f.FullName), 'ITC Desk v(\d+)\.(\d+)\.(\d+)'); if ($m.Success) { return [int]$m.Groups[1].Value * 1000000 + [int]$m.Groups[2].Value * 1000 + [int]$m.Groups[3].Value } } catch { }; return 0 }; $n = $c | Sort-Object @{ Expression = { & $ver $_ }; Descending = $true }, @{ Expression = { $_.LastWriteTime }; Descending = $true } | Select-Object -First 1; if (-not $n) { exit }; if ($n.DirectoryName.TrimEnd([char]92) -ne $i.TrimEnd([char]92)) { Copy-Item -LiteralPath $n.FullName (Join-Path $i 'ITC_Desk.html') -Force; (Get-Item (Join-Path $i 'ITC_Desk.html')).LastWriteTime = Get-Date; 'ITC_Desk.html' } else { $n.Name }"`) do if not defined PAGE set "PAGE=%%F"
set "ONLINE=https://g-avinash21.github.io/ITC-Desk/"

rem 2. Start the Tally link, unless it is already running
set "BATFILE=%~f0"
rem The link script lives in the install folder; Windows starts it from there, hidden, with no window at all
set "LINKPS=%INST%\ITC Desk link.ps1"
set "LINKLOG=%TEMP%\ITC Desk link.log"
rem A link that is waiting for Tally's answer (it leaves a "busy" file) is working, not stuck: it is left alone.
rem Ask the link itself (/ping). A link that holds the port but does not answer (stuck, or an older copy started
rem with Windows) is stopped and started fresh. Another program on port 9800 is named, not stopped.
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 'http://127.0.0.1:9800/ping'; $m = [regex]::Match($r.Content, 'version\W+(\d+)'); if ($r.Content -match 'ITC Tally link' -and $m.Success -and [int]$m.Groups[1].Value -ge 3) { exit 0 }; if ($r.Content -match 'ITC Tally link') { try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 'http://127.0.0.1:9800/quit' | Out-Null } catch { }; Start-Sleep -Milliseconds 800; exit 2 } } catch { }; $h = @(Get-NetTCPConnection -LocalPort 9800 -State Listen -ErrorAction SilentlyContinue); if (-not $h.Count) { exit 1 }; $b = Join-Path $env:INST 'ITC Desk busy.txt'; if ((Test-Path -LiteralPath $b) -and (Get-Item -LiteralPath $b).LastWriteTime -gt (Get-Date).AddMinutes(-6)) { exit 0 }; foreach ($c in $h) { $p = Get-Process -Id $c.OwningProcess -ErrorAction SilentlyContinue; if ($p -and $p.ProcessName -match '^(powershell|pwsh)$') { Stop-Process -Id $p.Id -Force } else { Write-Host ('  Port 9800 is used by another program: ' + $p.ProcessName); exit 3 } }; Start-Sleep -Milliseconds 800; exit 2"
if errorlevel 3 goto portbusy
if not errorlevel 1 goto linkok
if errorlevel 2 echo  An older Tally link (not answering, or an earlier version) was stopped.
echo  Starting the Tally link in the background...
powershell -NoProfile -Command "$s = [IO.File]::ReadAllText($env:BATFILE); [IO.File]::WriteAllText($env:LINKPS, $s.Substring($s.LastIndexOf('#' + 'PS-START')))"
start "" /min powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command "& $env:LINKPS *> $env:LINKLOG"
powershell -NoProfile -Command "for ($i = 0; $i -lt 24; $i++) { try { $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 'http://127.0.0.1:9800/ping'; if ($r.Content -match 'ITC Tally link') { exit 0 } } catch { Start-Sleep -Milliseconds 500 } }; exit 1"
if errorlevel 1 goto linkvisible
:linkok
echo  The Tally link is running.
if defined LINKONLY exit /b

rem 3. Starting with Windows is set up by the install step above
:openpage

rem 4. Open ITC Desk
if not defined PAGE goto nopage
echo  Opening %PAGE% in your browser...
start "" "%~dp0%PAGE%"
echo.
echo  Done. This window closes by itself; the link keeps running in the background.
timeout /t 5 >nul
exit /b

:linkvisible
echo.
echo  The Tally link could not start in the background (antivirus or PowerShell settings may block it).
if exist "%LINKLOG%" type "%LINKLOG%"
echo  Running it in this window instead. KEEP THIS WINDOW OPEN while you use Auto mode.
echo.
if defined PAGE start "" "%~dp0%PAGE%"
if not defined PAGE echo  No ITC Desk file in this folder: opening the online copy.
if not defined PAGE start "" "%ONLINE%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%LINKPS%"
pause
exit /b

:portbusy
echo.
echo  The Tally link cannot start: another program is using port 9800 (named above).
echo  Close that program, or restart the computer, then double-click this file again.
echo.
pause
exit /b

:nopage
echo.
echo  No ITC Desk file in this folder, so the online copy is opening:
echo  %ONLINE%
echo  The Tally link is running, so Auto mode works there too.
echo  (To work offline, keep ITC_Desk.html in this folder.)
start "" "%ONLINE%"
timeout /t 8 >nul
exit /b

#PS-START
$ErrorActionPreference = 'Stop'
$Port = 9800
# Pages allowed to use the link: ITC Desk opened from a file, or its published page
$Allowed = @('null', 'https://g-avinash21.github.io')
# The secret key of this computer. Only two pages may read or write Tally: ITC Desk's published page (a browser always
# names it truthfully) and ITC Desk opened from its own folder, which reads the key from the file beside it. Any other
# website, or a frame hidden in one, cannot read that file, so the link answers it with nothing but "running".
$Dir = Join-Path $env:LOCALAPPDATA 'ITC Desk'
if (-not (Test-Path -LiteralPath $Dir)) { New-Item -ItemType Directory -Path $Dir -Force | Out-Null }
$KeyFile = Join-Path $Dir 'ITC Desk key.js'; $BusyFile = Join-Path $Dir 'ITC Desk busy.txt'
$Key = ''
try { $Key = [regex]::Match([IO.File]::ReadAllText($KeyFile), '[0-9a-f]{32}').Value } catch { }
if (-not $Key) {
  $kb = New-Object byte[] 16; $rng = [Security.Cryptography.RandomNumberGenerator]::Create(); $rng.GetBytes($kb)
  $Key = -join ($kb | ForEach-Object { $_.ToString('x2') })
  [IO.File]::WriteAllText($KeyFile, "window.ITC_LINK_KEY = '$Key';")
}
function Busy([bool]$on) { try { if ($on) { [IO.File]::WriteAllText($BusyFile, 'busy') } else { [IO.File]::Delete($BusyFile) } } catch { } }
Busy $false
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
try { $listener.Start() } catch { Write-Host " Port $Port is in use: the Tally link may already be running."; return }
Write-Host " Running on http://127.0.0.1:$Port  (only this computer can reach it)"
Write-Host ""

function Send($stream, [int]$code, [string]$origin, [byte[]]$body, [string]$type) {
  $reason = @{200='OK';204='No Content';400='Bad Request';403='Forbidden';404='Not Found';502='Bad Gateway'}[$code]
  $h = "HTTP/1.1 $code $reason`r`n"
  if ($origin) { $h += "Access-Control-Allow-Origin: $origin`r`nVary: Origin`r`n" }
  $h += "Access-Control-Allow-Methods: GET, POST, OPTIONS`r`nAccess-Control-Allow-Headers: Content-Type`r`nAccess-Control-Allow-Private-Network: true`r`n"
  if (-not $body) { $body = [byte[]]@() }
  if ($type) { $h += "Content-Type: $type`r`n" }
  $h += "Content-Length: $($body.Length)`r`nConnection: close`r`n`r`n"
  $hb = [Text.Encoding]::ASCII.GetBytes($h)
  $stream.Write($hb, 0, $hb.Length)
  if ($body.Length) { $stream.Write($body, 0, $body.Length) }
}
function Json($o) { [Text.Encoding]::UTF8.GetBytes(($o | ConvertTo-Json -Compress -Depth 5)) }
# PUSH-FILTER-START: the only writes the link lets through (ITC Desk's tests read these patterns)
$PushNeed = @('(?i)<TALLYREQUEST>\s*Import Data\s*</TALLYREQUEST>', '(?i)<REPORTNAME>\s*Vouchers\s*</REPORTNAME>')
$PushForbid = '(?i)<!|<\?xml-stylesheet|<TDL|<(LEDGER|GROUP|STOCKITEM|STOCKGROUP|STOCKCATEGORY|UNIT|GODOWN|COSTCENTRE|COSTCATEGORY|CURRENCY|VOUCHERTYPE|COMPANY|BUDGET|EMPLOYEE|EMPLOYEEGROUP|ATTENDANCETYPE|SCENARIO|TAXUNIT|TAXCLASSIFICATION|PAYHEAD|PRICELEVEL)[\s/>]|<TALLYREQUEST>\s*(Export|Execute)'
$PushMsg = '(?is)<TALLYMESSAGE\b[^>]*>(.*?)</TALLYMESSAGE>'
$PushOne = '(?is)^\s*<VOUCHER\b[^>]*>.*</VOUCHER>\s*$'
$PushVch = '(?i)<VOUCHER\b[^>]*>'
$PushJournalCreate = '(?i)^<VOUCHER\b(?=[^>]*\bVCHTYPE\s*=\s*"Journal")(?=[^>]*\bACTION\s*=\s*"Create")[^>]*>$'
$PushAction = '(?i)\bACTION\s*=\s*"([^"]*)"'
$PushVtName = '(?i)<VOUCHERTYPENAME>\s*([^<]*?)\s*</VOUCHERTYPENAME>'
# PUSH-FILTER-END
# READ-FILTER-START: what /tally lets through: one plain Export request, nothing that writes or runs anything
$ReadNeed = '(?i)^\s*(<\?xml[^>]*\?>\s*)?<ENVELOPE>'
$ReadAnyRequest = '(?i)<\s*TALLYREQUEST'
$ReadExport = '(?i)<TALLYREQUEST>\s*Export(\s+Data)?\s*</TALLYREQUEST>'
$ReadForbid = '(?i)<!|<\s*(TALLYMESSAGE|IMPORTDATA|REQUESTDATA|FUNCTION|ACTIONS?)\b|\bACTION\s*=|<TYPE>\s*(Action|Function|TDLAction)'
# READ-FILTER-END
function ReadOk([string]$x) { return ($x -match $ReadNeed) -and ([regex]::Matches($x, $ReadAnyRequest).Count -eq 1) -and ([regex]::Matches($x, $ReadExport).Count -eq 1) -and ($x -notmatch $ReadForbid) }
function PushWhy([string]$x) {
  foreach ($n in $PushNeed) { if ($x -notmatch $n) { return 'not an import of vouchers' } }
  if ($x -match $PushForbid) { return 'only Journal vouchers may be written: no masters and no other requests' }
  $msgs = [regex]::Matches($x, $PushMsg)
  if ($msgs.Count -lt 1) { return 'no voucher in the request' }
  foreach ($m in $msgs) { $c = $m.Groups[1].Value; if ($c -notmatch $PushOne -or [regex]::Matches($c, '(?i)<VOUCHER\b').Count -ne 1) { return 'each message must hold one voucher and nothing else' } }
  $vs = [regex]::Matches($x, $PushVch)
  if ($vs.Count -ne $msgs.Count) { return 'a voucher outside a message' }
  foreach ($v in $vs) { if ($v.Value -notmatch $PushJournalCreate) { return 'only new Journal vouchers (ACTION Create) may be written' } }
  foreach ($a in [regex]::Matches($x, $PushAction)) { if ($a.Groups[1].Value -cne 'Create') { return 'only ACTION Create is allowed' } }
  foreach ($t in [regex]::Matches($x, $PushVtName)) { if ($t.Groups[1].Value -cne 'Journal') { return 'only Journal vouchers may be written' } }
  return ''
}

while ($true) {
  $client = $listener.AcceptTcpClient()
  try {
    $s = $client.GetStream(); $s.ReadTimeout = 20000
    $ms = New-Object IO.MemoryStream; $buf = New-Object byte[] 65536; $hEnd = -1
    while ($hEnd -lt 0) {
      $n = $s.Read($buf, 0, $buf.Length); if ($n -le 0) { break }
      $ms.Write($buf, 0, $n)
      $hEnd = [Text.Encoding]::ASCII.GetString($ms.ToArray()).IndexOf("`r`n`r`n")
    }
    if ($hEnd -lt 0) { continue }
    $all = $ms.ToArray()
    $head = [Text.Encoding]::ASCII.GetString($all, 0, $hEnd)
    $lines = $head -split "`r`n"
    $parts = $lines[0] -split ' '
    $method = $parts[0]; $path = $parts[1]
    $hdr = @{}
    foreach ($l in $lines[1..($lines.Length - 1)]) { $i = $l.IndexOf(':'); if ($i -gt 0) { $hdr[$l.Substring(0, $i).Trim().ToLower()] = $l.Substring($i + 1).Trim() } }
    $origin = $hdr['origin']
    $len = 0; if ($hdr['content-length']) { $len = [int]$hdr['content-length'] }
    $body = New-Object IO.MemoryStream
    $have = $all.Length - ($hEnd + 4)
    if ($have -gt 0) { $body.Write($all, $hEnd + 4, $have) }
    while ($body.Length -lt $len) { $n = $s.Read($buf, 0, $buf.Length); if ($n -le 0) { break }; $body.Write($buf, 0, $n) }
    $bodyBytes = $body.ToArray()

    if ($origin -and ($Allowed -notcontains $origin)) { Send $s 403 $null (Json @{ error = "This page is not allowed to read Tally: $origin" }) 'application/json'; Write-Host " Refused a request from $origin"; continue }
    $ao = $origin
    if ($method -eq 'OPTIONS') { Send $s 204 $ao $null $null; continue }

    $q = @{}
    if ($path.Contains('?')) { foreach ($kv in $path.Split('?')[1].Split('&')) { $p = $kv.Split('='); if ($p.Length -eq 2) { $q[$p[0]] = [Uri]::UnescapeDataString($p[1]) } } }
    $route = $path.Split('?')[0]
    # The key, or the published page: without either, only /ping answers
    $keyOk = ($q['k'] -and ($q['k'] -ceq $Key)); $trusted = $keyOk -or ($origin -and $origin -ne 'null')
    $wait = 0; if ($q['t'] -match '^\d{1,7}$') { $wait = [int]$q['t'] }
    if ($route -ne '/ping' -and -not $trusted) { Send $s 403 $ao (Json @{ error = 'Open ITC Desk from its Desktop icon: this page has no key for the Tally link.'; key = $false }) 'application/json'; Write-Host " Refused $route without the key"; continue }

    if ($route -eq '/quit') { Send $s 200 $ao (Json @{ ok = $true; stopped = $true }) 'application/json'; $client.Close(); $listener.Stop(); return }
    if ($route -eq '/ping') { Send $s 200 $ao (Json @{ ok = $true; name = 'ITC Tally link'; version = 3; push = $true; key = [bool]$trusted }) 'application/json'; continue }

    if ($route -eq '/scan') {
      $from = 9000; $to = 9010
      if ($q['from']) { $from = [int]$q['from'] }; if ($q['to']) { $to = [int]$q['to'] }
      if ($to - $from -gt 40) { $to = $from + 40 }
      $found = @()
      foreach ($p in $from..$to) {
        $tc = New-Object System.Net.Sockets.TcpClient
        $ar = $tc.BeginConnect('127.0.0.1', $p, $null, $null)
        $ok = $ar.AsyncWaitHandle.WaitOne(250)
        if ($ok -and $tc.Connected) {
          $tc.Close()
          $txt = ''
          try {
            $r = [System.Net.HttpWebRequest]::Create("http://127.0.0.1:$p/"); $r.Proxy = $null; $r.Timeout = 3000
            $resp = $r.GetResponse(); $sr = New-Object IO.StreamReader($resp.GetResponseStream()); $txt = $sr.ReadToEnd(); $resp.Close()
          } catch { $txt = '' }
          if ($txt.Length -gt 200) { $txt = $txt.Substring(0, 200) }
          $found += @{ port = $p; reply = $txt }
        } else { $tc.Close() }
      }
      Send $s 200 $ao (Json @{ ports = @($found) }) 'application/json'; continue
    }

    if ($route -eq '/push' -and $method -eq 'POST') {
      # Writes: new Journal vouchers only, from ITC Desk itself, after the user confirmed them on the page
      if (-not $origin) { Send $s 403 $null (Json @{ error = 'Refused: a push must come from ITC Desk.' }) 'application/json'; Write-Host ' Refused a push with no page origin'; continue }
      $tp = 9000; if ($q['port']) { $tp = [int]$q['port'] }
      $xml = [Text.Encoding]::UTF8.GetString($bodyBytes)
      $why = PushWhy $xml
      if ($why) { Send $s 403 $ao (Json @{ error = "Refused: $why." }) 'application/json'; Write-Host " Refused a push: $why"; continue }
      $nv = [regex]::Matches($xml, $PushVch).Count
      try {
        $r = [System.Net.HttpWebRequest]::Create("http://127.0.0.1:$tp/"); $r.Proxy = $null
        $r.Method = 'POST'; $r.ContentType = 'text/xml;charset=utf-8'; $r.Timeout = 120000; $r.ReadWriteTimeout = 120000; Busy $true
        $rs = $r.GetRequestStream(); $rs.Write($bodyBytes, 0, $bodyBytes.Length); $rs.Close()
        $resp = $r.GetResponse(); $out = New-Object IO.MemoryStream; $resp.GetResponseStream().CopyTo($out); $resp.Close()
        Send $s 200 $ao $out.ToArray() 'application/octet-stream'
        Write-Host (" {0} Pushed {1} Journal voucher(s) to Tally on port {2}" -f (Get-Date -Format 'dd-MM-yyyy HH:mm'), $nv, $tp)
      } catch {
        Send $s 502 $ao (Json @{ error = "Tally on port $tp did not answer: $($_.Exception.Message)" }) 'application/json'
        Write-Host (" Push to Tally on port {0} failed: {1}" -f $tp, $_.Exception.Message)
      }
      continue
    }

    if ($route -eq '/tally' -and $method -eq 'POST') {
      $tp = 9000; if ($q['port']) { $tp = [int]$q['port'] }
      $xml = [Text.Encoding]::UTF8.GetString($bodyBytes)
      # Read-only: only Export requests; nothing that imports, creates, alters or deletes
      if (-not (ReadOk $xml)) {
        Send $s 403 $ao (Json @{ error = 'Refused: ITC Tally link only reads from Tally.' }) 'application/json'; Write-Host ' Refused a request that was not read-only'; continue
      }
      try {
        $r = [System.Net.HttpWebRequest]::Create("http://127.0.0.1:$tp/"); $r.Proxy = $null
        $r.Method = 'POST'; $r.ContentType = 'text/xml;charset=utf-8'; $tm = 300000; if ($wait -ge 1000 -and $wait -lt $tm) { $tm = $wait }; $r.Timeout = $tm; $r.ReadWriteTimeout = $tm; Busy $true
        $rs = $r.GetRequestStream(); $rs.Write($bodyBytes, 0, $bodyBytes.Length); $rs.Close()
        $resp = $r.GetResponse(); $out = New-Object IO.MemoryStream; $resp.GetResponseStream().CopyTo($out); $resp.Close()
        Send $s 200 $ao $out.ToArray() 'application/octet-stream'
        Write-Host (" Read from Tally on port {0}: {1:N0} bytes" -f $tp, $out.Length)
      } catch {
        Send $s 502 $ao (Json @{ error = "Tally on port $tp did not answer: $($_.Exception.Message)" }) 'application/json'
      }
      continue
    }
    Send $s 404 $ao (Json @{ error = 'Not found' }) 'application/json'
  } catch {
    Write-Host " Error: $($_.Exception.Message)"
  } finally { Busy $false; $client.Close() }
}
<# Desktop icon of ITC Desk (ico, base64), written once by the install step
ICO-START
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
ICO-END #>
