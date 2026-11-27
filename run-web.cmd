@echo off
rem Serves SQUADRANT's browser build on this PC, with the co-op room server. Open the http://192.168... address it prints
rem on a phone or another PC on the same network; this PC's own browser can use http://127.0.0.1:8095/. Close this window
rem to stop it. (Build it first, once after each change: scripts\build-web.ps1.)
cd /d "%~dp0"
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts\serve-web.ps1
pause
