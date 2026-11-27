# Save survives a force-stop in the middle of a level (P3 exit check). Seeds a save through run-as (debuggable
# builds), launches, starts the level with a touch, force-stops it mid-level, launches again and compares what the game
# logs it loaded. The device's own save is put back afterwards.
#   scripts\save-android.ps1 -Serial moto|tablet|op12r|<serial>
param([Parameter(Mandatory)][string]$Serial)
. "$PSScriptRoot\env.ps1"

$Serial = Resolve-SqSerial $Serial
Assert-SqDevice $Serial
$lock = Enter-SqDeviceLock $Serial "squadrant-save"
$remote = 'files/save.txt'
$tmp = Join-Path ([IO.Path]::GetTempPath()) "squadrant_save_$PID"
New-Item -ItemType Directory -Force $tmp | Out-Null
$seed = Join-Path $tmp 'seed.txt'
$backup = Join-Path $tmp 'backup.txt'
$want = 'level 7, 16 stars, sound 1 music 0 haptics 1 auto-fire 1'
$fail = 0
# exec-in / exec-out move the bytes unchanged (no shell quoting in between).
function Push-Save([string]$local) {
    cmd /c "`"$SQ_ADB`" -s $Serial exec-in run-as $SQ_APP_ID sh -c `"mkdir -p files; cat > $remote`" < `"$local`""
}
function Get-SaveLine([string]$appPid) {
    return "$(& $SQ_ADB -s $Serial logcat -d --pid=$appPid -s SQUADRANT:I | Select-String 'save: ' | Select-Object -Last 1)"
}
$hadSave = $false
try {
    if (-not (Wait-SqDeviceIdle $Serial -QuietSeconds 2 -TimeoutSeconds 120)) { throw "$Serial stayed busy" }
    Stop-SqApp $Serial
    cmd /c "`"$SQ_ADB`" -s $Serial exec-out run-as $SQ_APP_ID cat $remote > `"$backup`" 2>nul"
    $hadSave = (Test-Path $backup) -and (Get-Item $backup).Length -gt 0 -and -not (Select-String -Path $backup -Pattern 'No such file' -Quiet)
    [IO.File]::WriteAllText($seed, "version=1`nlevel=7`nstars=3332221`nsound=1`nmusic=0`nhaptics=1`nautofire=1`nreduce_effects=0`nrefresh60=0`nhints=3`n")
    Push-Save $seed
    $appPid = Start-SqApp $Serial ''
    Start-Sleep -Seconds 3
    $first = Get-SaveLine $appPid
    Write-Host "[save] first launch: $($first -replace '^.*save: ', '')"
    if ($first -notmatch [regex]::Escape($want)) { ++$fail }
    # Start the level (a touch on HOME), hold for two seconds, force-stop in the middle of it.
    if ((Get-SqForegroundPackage $Serial) -ne $SQ_APP_ID) { throw "SQUADRANT is not in front" }
    $size = ((& $SQ_ADB -s $Serial shell wm size) | Select-Object -Last 1) -replace '.*:\s*', ''
    $w, $h = $size.Trim() -split 'x'
    $x = [int]([int]$w / 2); $y = [int]([int]$h * 3 / 4)
    & $SQ_ADB -s $Serial shell input swipe $x $y ($x + 60) $y 2000 | Out-Null
    Stop-SqApp $Serial
    Start-Sleep -Seconds 1
    $appPid = Start-SqApp $Serial ''
    Start-Sleep -Seconds 3
    $second = Get-SaveLine $appPid
    Write-Host "[save] after force-stop: $($second -replace '^.*save: ', '')"
    if ($second -notmatch [regex]::Escape($want)) { ++$fail }
    Stop-SqApp $Serial
} finally {
    if ($hadSave) { Push-Save $backup } else { & $SQ_ADB -s $Serial shell "run-as $SQ_APP_ID rm -f $remote" | Out-Null }
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    Exit-SqDeviceLock $lock
}
if ($fail) { Write-Host "[save] FAIL"; exit 1 }
Write-Host "[save] PASS on $Serial"
exit 0
