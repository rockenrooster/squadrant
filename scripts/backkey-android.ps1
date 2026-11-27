# The system back key (GAME_DESIGN 4): play -> pause -> play, and on HOME it leaves the app. Sends BACK only while
# SQUADRANT is in front (PLAN 3.3) and reads the screen changes the game logs (SQLIFE).
#   scripts\backkey-android.ps1 -Serial moto|tablet|op12r|<serial>
param([Parameter(Mandatory)][string]$Serial)
. "$PSScriptRoot\env.ps1"

$Serial = Resolve-SqSerial $Serial
Assert-SqDevice $Serial
$lock = Enter-SqDeviceLock $Serial "squadrant-backkey"
$fail = 0
function Send-Back {
    if ((Get-SqForegroundPackage $Serial) -ne $SQ_APP_ID) { throw "SQUADRANT is not in front: not sending BACK" }
    & $SQ_ADB -s $Serial shell input keyevent KEYCODE_BACK | Out-Null
    Start-Sleep -Milliseconds 900
}
try {
    if (-not (Wait-SqDeviceIdle $Serial -QuietSeconds 2 -TimeoutSeconds 120)) { throw "$Serial stayed busy" }
    # During a level: BACK pauses, BACK again resumes.
    $appPid = Start-SqApp $Serial '--level 8 --bot greedy'
    Start-Sleep -Seconds 3
    Send-Back
    Send-Back
    $log = @(& $SQ_ADB -s $Serial logcat -d --pid=$appPid -s SQLIFE:I)
    foreach ($want in 'screen PLAY -> PAUSE', 'screen PAUSE -> PLAY') {
        if ($log | Select-String ([regex]::Escape($want)) -Quiet) { Write-Host "[back] ok $want" } else { Write-Host "[back] MISSING $want"; ++$fail }
    }
    Stop-SqApp $Serial
    Start-Sleep -Seconds 1
    # On HOME: BACK leaves the app (the process ends).
    $appPid = Start-SqApp $Serial '--fresh'
    Start-Sleep -Seconds 3
    Send-Back
    Start-Sleep -Seconds 2
    if (Get-SqPid $Serial) { Write-Host "[back] MISSING HOME -> leaves the app"; ++$fail; Stop-SqApp $Serial } else { Write-Host "[back] ok HOME -> leaves the app" }
} finally {
    Exit-SqDeviceLock $lock
}
if ($fail) { Write-Host "[back] FAIL ($fail)"; exit 1 }
Write-Host "[back] PASS on $Serial"
exit 0
