param(
  [ValidateSet('light', 'dark')]
  [string]$Mode = 'light',
  [string]$Label = 'startup-light',
  [string]$Serial = 'emulator-5560'
)

$ErrorActionPreference = 'Stop'
$adb = 'D:\ProgramData\Android\Sdk\platform-tools\adb.exe'
$output = Join-Path $PSScriptRoot 'startup-verification'
New-Item -ItemType Directory -Path $output -Force | Out-Null

function Invoke-Adb([string[]]$Arguments) {
  $result = & $adb -s $Serial @Arguments 2>&1
  if ($LASTEXITCODE -ne 0) { throw ($result -join "`n") }
  return $result
}

$night = if ($Mode -eq 'dark') { 'yes' } else { 'no' }
Invoke-Adb @('shell', 'cmd', 'uimode', 'night', $night) | Out-Null
Invoke-Adb @('shell', 'am', 'force-stop', 'com.azurekiln.qfli.pyflow') | Out-Null
Invoke-Adb @('shell', 'input', 'keyevent', '3') | Out-Null
Invoke-Adb @('logcat', '-c') | Out-Null
Start-Sleep -Milliseconds 800

$remote = "/sdcard/$Label.mp4"
$record = Start-Process -FilePath $adb -ArgumentList @(
  '-s', $Serial, 'shell', 'screenrecord', '--time-limit', '30',
  '--bit-rate', '6000000', $remote
) -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $output "$Label-record.txt") -RedirectStandardError (Join-Path $output "$Label-record-error.txt")
try {
  Start-Sleep -Milliseconds 600
  Invoke-Adb @('shell', 'am', 'start', '-W', '-n', 'com.azurekiln.qfli.pyflow/.MainActivity') |
    Set-Content -LiteralPath (Join-Path $output "$Label-launch.txt")
  if (-not $record.WaitForExit(40000)) { throw 'Screen recording did not finish' }
  if ($record.ExitCode -ne 0) { throw "Screen recording failed: $($record.ExitCode)" }
  Invoke-Adb @('pull', $remote, (Join-Path $output "$Label.mp4")) | Out-Null
  Invoke-Adb @('shell', 'uiautomator', 'dump', "/sdcard/$Label.xml") | Out-Null
  Invoke-Adb @('pull', "/sdcard/$Label.xml", (Join-Path $output "$Label-home.xml")) | Out-Null
  Invoke-Adb @('shell', 'screencap', '-p', "/sdcard/$Label.png") | Out-Null
  Invoke-Adb @('pull', "/sdcard/$Label.png", (Join-Path $output "$Label-home.png")) | Out-Null
  Invoke-Adb @('shell', 'dumpsys', 'window') |
    Select-String 'mCurrentFocus|mFocusedApp' |
    Set-Content -LiteralPath (Join-Path $output "$Label-window.txt")
  Invoke-Adb @('logcat', '-d', '-v', 'threadtime') |
    Set-Content -LiteralPath (Join-Path $output "$Label-logcat.txt")
  Write-Output "Capture complete: $Label ($Mode)"
} finally {
  if (-not $record.HasExited) { Stop-Process -Id $record.Id -Force }
}
