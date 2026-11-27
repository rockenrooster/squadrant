# Two desktop peers on this PC over real UDP (P3): a host that starts once both are seated and a joiner, the bots playing
# every seat, a picture from each after -Frames frames. Silent and off screen (the owner's rules); captures\p3\.
#   scripts\coop-pc.ps1 [-Frames 1500] [-Out captures\p3] [-TimeoutSec 240]
param([int]$Frames = 1500, [string]$Out = 'captures\p3', [int]$TimeoutSec = 240)
. "$PSScriptRoot\env.ps1"
$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root 'build\desktop-dev\squadrant.exe'
New-Item -ItemType Directory -Force (Join-Path $root $Out) | Out-Null
# the client pictures and leaves first (at 70% of the frames), so the host's picture shows its hero down where it stood
$common = @('--silent', '--offscreen', '--res', '1600x720', '--bot', 'careful')
$hostArgs = @('--coop', 'host', '--coop-start', '2', '--frames', "$Frames", '--screenshot', (Join-Path $root "$Out\host.png")) + $common
$joinArgs = @('--coop', 'join:127.0.0.1', '--frames', "$([int]($Frames * 0.7))", '--screenshot', (Join-Path $root "$Out\client.png")) + $common
$h = Start-Process $exe -ArgumentList $hostArgs -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $root "$Out\host.log")
Start-Sleep -Milliseconds 1500
$c = Start-Process $exe -ArgumentList $joinArgs -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $root "$Out\client.log")
# a hung peer is stopped after -TimeoutSec (only the two processes this script started)
foreach ($p in @($h, $c)) { if (-not $p.WaitForExit($TimeoutSec * 1000)) { "pid $($p.Id) timed out"; Stop-Process -Id $p.Id -Force } }
"host exit $($h.ExitCode), client exit $($c.ExitCode)"
Select-String -Path (Join-Path $root "$Out\host.log"), (Join-Path $root "$Out\client.log") -Pattern 'SQNET|coop|error|exit ' | ForEach-Object { $_.Line }
