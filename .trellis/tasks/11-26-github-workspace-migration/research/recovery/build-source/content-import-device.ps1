param(
  [ValidateSet('capture', 'tap', 'input', 'back', 'swipe')]
  [string]$Action = 'capture',
  [string]$Label = 'screen',
  [string]$Text,
  [string]$Description,
  [string]$Serial = 'emulator-5560',
  [int]$Index = 0,
  [int]$X = 0,
  [int]$Y = 0
)

$ErrorActionPreference = 'Stop'
$adb = 'D:\ProgramData\Android\Sdk\platform-tools\adb.exe'
$serial = $Serial
$output = Join-Path $PSScriptRoot 'content-import-device'
New-Item -ItemType Directory -Path $output -Force | Out-Null

function Invoke-Adb([string[]]$Arguments) {
  $result = & $adb -s $serial @Arguments 2>&1
  if ($LASTEXITCODE -ne 0) { throw ($result -join "`n") }
  return $result
}

function Read-Ui {
  Invoke-Adb @('shell', 'uiautomator', 'dump', '/sdcard/qfli-content-import.xml') | Out-Null
  $xml = Invoke-Adb @('shell', 'cat', '/sdcard/qfli-content-import.xml')
  return [xml]($xml -join "`n")
}

switch ($Action) {
  'tap' {
    if ($X -eq 0 -and $Y -eq 0) {
      $ui = Read-Ui
      $nodes = @($ui.SelectNodes('//node') | Where-Object {
        ($Text -and $_.GetAttribute('text') -eq $Text) -or
        ($Description -and $_.GetAttribute('content-desc') -eq $Description)
      })
      if ($nodes.Count -le $Index) { throw "UI target not found: $Text $Description" }
      $bounds = $nodes[$Index].GetAttribute('bounds')
      if ($bounds -notmatch '^\[(\d+),(\d+)\]\[(\d+),(\d+)\]$') { throw "Invalid bounds: $bounds" }
      $X = [int](([int]$Matches[1] + [int]$Matches[3]) / 2)
      $Y = [int](([int]$Matches[2] + [int]$Matches[4]) / 2)
    }
    Invoke-Adb @('shell', 'input', 'tap', "$X", "$Y") | Out-Null
  }
  'input' {
    Invoke-Adb @('shell', 'input', 'keycombination', '113', '29') | Out-Null
    Invoke-Adb @('shell', 'input', 'text', $Text) | Out-Null
  }
  'back' { Invoke-Adb @('shell', 'input', 'keyevent', '4') | Out-Null }
  'swipe' { Invoke-Adb @('shell', 'input', 'swipe', '550', '1700', '550', '650', '350') | Out-Null }
}

Start-Sleep -Milliseconds 700
Invoke-Adb @('shell', 'screencap', '-p', '/sdcard/qfli-content-import.png') | Out-Null
Invoke-Adb @('pull', '/sdcard/qfli-content-import.png', (Join-Path $output "$Label.png")) | Out-Null
$ui = Read-Ui
$ui.Save((Join-Path $output "$Label.xml"))
foreach ($node in $ui.SelectNodes('//node')) {
  $textValue = $node.GetAttribute('text')
  $descriptionValue = $node.GetAttribute('content-desc')
  if ($textValue -or $descriptionValue) {
    [pscustomobject]@{
      Text = $textValue
      Description = $descriptionValue
      Class = $node.GetAttribute('class')
      Bounds = $node.GetAttribute('bounds')
    } | ConvertTo-Json -Compress
  }
}
