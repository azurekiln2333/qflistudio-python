param([string]$Label)

$ErrorActionPreference = 'Stop'
$output = Join-Path $PSScriptRoot 'startup-verification'
$frames = Join-Path $output "$Label-frames"
New-Item -ItemType Directory -Path $frames -Force | Out-Null
$video = Join-Path $output "$Label.mp4"
& 'D:\ProgramFiles\ffmpeg\bin\ffmpeg.exe' -hide_banner -loglevel error -y -i $video -map '0:v:0' -vf 'scale=360:-1,setpts=N/60/TB' -enc_time_base '1:60' -fps_mode passthrough (Join-Path $frames 'frame-%04d.png')
if ($LASTEXITCODE -ne 0) { throw 'Frame extraction failed' }
Add-Type -AssemblyName System.Drawing
$results = foreach ($file in Get-ChildItem -LiteralPath $frames -Filter 'frame-*.png') {
  $bitmap = [System.Drawing.Bitmap]::new($file.FullName)
  try {
    $background = $bitmap.GetPixel(10, [int]($bitmap.Height * 0.35))
    $visible = 0
    for ($y = 40; $y -lt ($bitmap.Height - 60); $y += 8) {
      for ($x = 8; $x -lt ($bitmap.Width - 8); $x += 8) {
        $pixel = $bitmap.GetPixel($x, $y)
        $difference = [Math]::Abs([int]$pixel.R - $background.R) + [Math]::Abs([int]$pixel.G - $background.G) + [Math]::Abs([int]$pixel.B - $background.B)
        if ($difference -gt 90) { $visible++ }
      }
    }
    [pscustomobject]@{
      Frame = $file.Name
      Background = "$($background.R),$($background.G),$($background.B)"
      VisibleSamples = $visible
      Blank = ($visible -lt 10)
    }
  } finally { $bitmap.Dispose() }
}
$results | Export-Csv -LiteralPath (Join-Path $output "$Label-pixels.csv") -NoTypeInformation
$blank = @($results | Where-Object Blank)
[pscustomobject]@{
  Label = $Label
  Frames = @($results).Count
  BlankFrames = $blank.Count
  MinimumVisibleSamples = ($results | Measure-Object VisibleSamples -Minimum).Minimum
} | ConvertTo-Json -Compress
if ($blank.Count -gt 0) { throw "Blank frame candidates: $($blank.Frame -join ', ')" }
