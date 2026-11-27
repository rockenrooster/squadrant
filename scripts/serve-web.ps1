# Serves the browser build, with the co-op room server (POST /api/coop), to this PC and to phones on its private networks: a
# phone on the same Wi-Fi opens one of the printed addresses. Listens on each private network's address and on this PC itself,
# never on a public one. The server is scripts\serve_web.mjs on Node, which this PC's firewall already lets accept connections
# (nothing in the firewall changes). Ctrl+C stops it.
#   scripts\serve-web.ps1 [-Port 8095] [-Build] [-ThisPcOnly] [-MoveTo https://squadrant.netlify.app/]
# -Build runs scripts\build-web.ps1 first. -ThisPcOnly: 127.0.0.1 only. -MoveTo: the game is hosted elsewhere now; every visit
# here is sent there with the save this address kept (tools\serve_web.py).
param(
    [int]$Port = 8095,
    [switch]$Build,
    [switch]$ThisPcOnly,
    [string]$MoveTo
)
. "$PSScriptRoot\env.ps1"
if ($Build) { & "$PSScriptRoot\build-web.ps1" }
if ($MoveTo) {
    & python -I -B (Join-Path $SQ_ROOT 'tools\serve_web.py') --port $Port --move-to $MoveTo
    exit $LASTEXITCODE
}
$dir = Join-Path $SQ_ROOT 'build\web\site'
if (-not (Test-Path (Join-Path $dir 'index.wasm'))) { throw "No browser build in $dir (run scripts\build-web.ps1 first)" }
$node = (Get-Command node -ErrorAction Stop).Source
$addresses = @('127.0.0.1')
if (-not $ThisPcOnly) {
    $private = Get-NetConnectionProfile -ErrorAction SilentlyContinue | Where-Object { $_.NetworkCategory -ne 'Public' } |
        Select-Object -ExpandProperty InterfaceAlias
    $lan = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.InterfaceAlias -in $private -and $_.IPAddress -notlike '169.254.*' } | Select-Object -ExpandProperty IPAddress
    if (-not $lan) { Write-Warning "No private network on this PC: only this PC can open the game" }
    $addresses += $lan
}
Write-Host "SQUADRANT in the browser:"
foreach ($a in $addresses) { Write-Host ("  http://{0}:{1}/{2}" -f $a, $Port, $(if ($a -eq '127.0.0.1') { '   (this PC)' } else { '' })) }
& $node (Join-Path $PSScriptRoot 'serve_web.mjs') $dir $Port @addresses
