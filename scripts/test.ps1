# Builds and runs every check that needs no device (TECH_SPEC 10.2). Exit 0 = all passed.
#   scripts\test.ps1 [-Config debug|dev] [-NoBuild] [-Quick]
# -Quick skips the long runs (none yet: P2 adds the bots' soak).
param(
    [ValidateSet('debug', 'dev')][string]$Config = 'dev',
    [switch]$NoBuild,
    [switch]$Quick
)
. "$PSScriptRoot\env.ps1"
if (-not $NoBuild) { & "$PSScriptRoot\build-desktop.ps1" -Config $Config }
$bin = Join-Path $SQ_ROOT "build\desktop-$Config"
$out = Join-Path $SQ_ROOT 'captures\tests'
New-Item -ItemType Directory -Force $out | Out-Null
$failed = @()

function Step([string]$Name, [scriptblock]$Body) {
    Write-Host "[test] $Name"
    & $Body
    if ($LASTEXITCODE -ne 0) { $script:failed += $Name; Write-Host "[test] FAILED: $Name ($LASTEXITCODE)" }
}

Step 'content pack: design tables and assets check (tools/content.py)' { python -I -B (Join-Path $SQ_ROOT 'tools\content.py') --check }
Step 'audio wiring: every event posted, every sample used (tools/audio_wiring.py)' { python -I -B (Join-Path $SQ_ROOT 'tools\audio_wiring.py') }
Step 'the songs: src/audio/songs.inc current with design/songs.json (tools/audio/make_songs.py)' { python -I -B (Join-Path $SQ_ROOT 'tools\audio\make_songs.py') --check }
Step 'unit tests (core, content pack, net: wire, clock, beacon)' { & (Join-Path $bin 'squadrant_tests.exe') $out (Join-Path $bin 'squadrant.sqpack') }
Step 'png opens in PIL' { python -I -B -c "import sys; from PIL import Image; im = Image.open(sys.argv[1]); im.load(); assert im.size == (3, 2) and im.getpixel((2, 1))[0] == 200, im.getpixel((2, 1))" (Join-Path $out 'test_png.png') }
Step 'co-op soak: a host and three bot clients, 5% loss, 80 ms jitter (squadrant_headless --net soak)' { & (Join-Path $bin 'squadrant_headless.exe') --pack (Join-Path $bin 'squadrant.sqpack') --net soak --minutes 1 --netsim 'loss=0.05,jitter=80,delay=40' | Select-String '"mode"' }
Step 'the browser co-op room server (tests/coop_server_check.mjs)' { node (Join-Path $SQ_ROOT 'tests\coop_server_check.mjs') }
if ($failed.Count) { Write-Host "[test] $($failed.Count) failed: $($failed -join ', ')"; exit 1 }
Write-Host "[test] all passed"
exit 0
