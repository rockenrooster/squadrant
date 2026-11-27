# A screenshot of the panel (adb screencap), only while SQUADRANT is in front (PLAN 3.3).
#   scripts\capture-android.ps1 -Serial <name|serial> [-Out captures\device\x.png] [-Small]
param(
    [Parameter(Mandatory)][string]$Serial,
    [string]$Out = '',
    [switch]$Small
)
. "$PSScriptRoot\env.ps1"
$Serial = Resolve-SqSerial $Serial
Assert-SqDevice $Serial
$fg = Get-SqForegroundPackage $Serial
if ($fg -ne $SQ_APP_ID) { throw "SQUADRANT is not in front on $Serial ($fg): no capture" }
if (-not $Out) { $Out = Join-Path $SQ_ROOT "captures\device\$(Get-SqDeviceId $Serial)_$(Get-Date -Format 'yyyyMMdd_HHmmss').png" }
New-Item -ItemType Directory -Force (Split-Path -Parent $Out) | Out-Null
cmd /c "`"$SQ_ADB`" -s $Serial exec-out screencap -p > `"$Out`""
Write-Host "[capture] $Out"
if ($Small) { python -I -B (Join-Path $SQ_ROOT 'tools\shrink_png.py') $Out }
