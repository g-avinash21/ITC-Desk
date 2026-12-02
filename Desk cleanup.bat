@echo off
rem Desk cleanup: removes leftover launcher files of ITC Desk, GSTR-9 Desk and Tally / Office Desk, and stops them
rem from starting every time Windows starts. It first shows what it found and changes nothing until you press Y.
rem Files go to the Recycle Bin (restore them from there if needed). It does not touch Tally, client data,
rem the installed ITC Desk (Desktop icon) or any other program.
title Desk cleanup
setlocal
set "SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t = [IO.File]::ReadAllText($env:SELF); Invoke-Expression $t.Substring($t.LastIndexOf('#' + 'PS-START'))"
echo.
pause
exit /b

#PS-START
$ErrorActionPreference = 'SilentlyContinue'
Write-Host ''
Write-Host ' Desk cleanup' -ForegroundColor Cyan
Write-Host ' Looking for leftover launchers of ITC Desk, GSTR-9 Desk and Tally / Office Desk...'
Write-Host ''

# Names these tools use. A bare "office" is matched only as office.bat / office (4).bat, never as Microsoft Office.
$tool = '(itc[ _-]?desk|itc[ _-]?assistant|gstr[ _-]?9c?[ _-]?desk|gstr[ _-]?9[ _-]?9c[ _-]?desk|tally[ _-]?desk|office[ _-]?desk|open[ _-]?tally[ _-]?desk)'
$startRx = $tool + '|\boffice ?(\(\d+\))?\.(bat|cmd)\b'
$fileRx = '^(' + $tool + '( ?(link|launcher|setup))?|office)( ?\(\d+\))?\.(bat|cmd)$'

$found = New-Object System.Collections.ArrayList
$w = New-Object -ComObject WScript.Shell

# 1. Started with Windows: Startup folders (this user, and all users)
foreach ($d in @([Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('CommonStartup'))) {
  if (-not $d -or -not (Test-Path -LiteralPath $d)) { continue }
  Get-ChildItem -LiteralPath $d -File | ForEach-Object {
    $txt = ''
    if ($_.Extension -eq '.lnk') { $sc = $w.CreateShortcut($_.FullName); $txt = $sc.TargetPath + ' ' + $sc.Arguments }
    elseif ($_.Extension -match '^\.(bat|cmd|vbs|ps1)$') { $txt = [IO.File]::ReadAllText($_.FullName) }
    if ($_.Name -match $startRx -or $txt -match $startRx) { [void]$found.Add([pscustomobject]@{ Kind = 'Starts with Windows'; Item = $_.FullName; Act = 'file' }) }
  }
}
# 2. Started with Windows: registry Run entries of this user
$rk = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$rp = Get-ItemProperty -Path $rk
if ($rp) { foreach ($n in $rp.PSObject.Properties) { if ($n.Name -match '^PS') { continue }; if ($n.Name -match $startRx -or ('' + $n.Value) -match $startRx) { [void]$found.Add([pscustomobject]@{ Kind = 'Starts with Windows (registry)'; Item = $n.Name; Act = 'run' }) } } }
# 3. Scheduled tasks
Get-ScheduledTask | ForEach-Object {
  $acts = ($_.Actions | ForEach-Object { '' + $_.Execute + ' ' + $_.Arguments }) -join ' '
  if ($_.TaskName -match $startRx -or $acts -match $startRx) { [void]$found.Add([pscustomobject]@{ Kind = 'Scheduled task'; Item = $_.TaskPath + $_.TaskName; Act = 'task'; Name = $_.TaskName; Path = $_.TaskPath }) }
}
# 4. Downloaded copies piling up: Downloads, Desktop, Documents
foreach ($d in @((Join-Path $env:USERPROFILE 'Downloads'), [Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('MyDocuments'))) {
  if (-not $d -or -not (Test-Path -LiteralPath $d)) { continue }
  Get-ChildItem -LiteralPath $d -File | Where-Object { $_.Name -match $fileRx -and $_.FullName -ne $env:SELF } | ForEach-Object { [void]$found.Add([pscustomobject]@{ Kind = 'Downloaded launcher copy'; Item = $_.FullName; Act = 'file' }) }
}

if (-not $found.Count) { Write-Host ' Nothing to clean: no leftover launchers, and none of these tools starts with Windows.' -ForegroundColor Green; return }

$found | Sort-Object Kind | Format-Table -AutoSize -Wrap Kind, Item | Out-String -Width 220 | Write-Host
Write-Host (' Found {0}. Startup entries are removed; files go to the Recycle Bin.' -f $found.Count)
Write-Host ' The installed ITC Desk (Desktop icon) stays; it starts the Tally link when you open it.'
$ans = Read-Host ' Clean up now? Type Y and press Enter (anything else = no)'
if ($ans -notmatch '^[Yy]') { Write-Host ' Nothing changed.'; return }

Add-Type -AssemblyName Microsoft.VisualBasic
$ok = 0; $bad = @()
foreach ($f in $found) {
  try {
    switch ($f.Act) {
      'file' { [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($f.Item, 'OnlyErrorDialogs', 'SendToRecycleBin') }
      'run' { Remove-ItemProperty -Path $rk -Name $f.Item -ErrorAction Stop }
      'task' { Unregister-ScheduledTask -TaskName $f.Name -TaskPath $f.Path -Confirm:$false -ErrorAction Stop }
    }
    $ok++
  } catch { $bad += $f.Item }
}
# A Tally link still running from an old copy keeps working until the PC restarts; nothing starts it again
Write-Host ''
Write-Host (' Done: {0} cleaned.' -f $ok) -ForegroundColor Green
if ($bad.Count) { Write-Host ' Could not change (needs "Run as administrator", or the file is in use):' -ForegroundColor Yellow; $bad | ForEach-Object { Write-Host ('   ' + $_) } }
Write-Host ' From now on nothing of these tools opens when the PC starts. Open ITC Desk from its Desktop icon.'
