# The flash audit (GAME_DESIGN 14; P9): pictures of the busiest fights, with and without REDUCE FLASHING, through
# tools\flash_audit.py (at most three brightness swings of 10% in any second). Silent and off screen; about 5 minutes.
#   scripts\flash-audit.ps1 [-NoBuild]
# The moments: four bots on 1.1 (a Sweep every few seconds, seat rings), the scripted bench_horde (an explosion a second).
param([switch]$NoBuild)
. "$PSScriptRoot\env.ps1"
if (-not $NoBuild) { & "$PSScriptRoot\build-desktop.ps1" -Config dev }
$exe = Join-Path $SQ_ROOT 'build\desktop-dev\squadrant.exe'
$out = Join-Path $SQ_ROOT 'captures\flash'
$runs = @(
    @{ name = 'play'; args = @('--scenario', 'bench_play', '--seed', '5', '--frames', '4800') },
    @{ name = 'horde'; args = @('--scenario', 'bench_horde', '--frames', '2400') }
)
$failed = 0
foreach ($r in $runs) {
    $procs = foreach ($reduce in $false, $true) {
        $dir = Join-Path $out ($r.name + $(if ($reduce) { '_reduced' } else { '' }))
        New-Item -ItemType Directory -Force $dir | Out-Null
        Remove-Item (Join-Path $dir '*.png') -ErrorAction SilentlyContinue
        $a = @('--silent', '--offscreen', '--res', '640x288', '--fixed-step', '--warmup', '0', '--seconds', '600', '--strip', '600',
               '--strip-step', '3', '--screenshot', (Join-Path $dir "$($r.name).png")) + $r.args
        if ($reduce) { $a += '--reduce-flashing' }
        Start-Process $exe -ArgumentList $a -PassThru -WindowStyle Hidden
    }
    $procs | ForEach-Object { $_.WaitForExit(600000) | Out-Null }
    foreach ($suffix in '', '_reduced') {
        python -I -B (Join-Path $SQ_ROOT 'tools\flash_audit.py') $r.name (Join-Path $out ($r.name + $suffix)) --fps 20
        if ($LASTEXITCODE -ne 0) { $failed++ }
    }
}
if ($failed) { Write-Host "[flash] $failed failed"; exit 1 }
Write-Host '[flash] all passed'
