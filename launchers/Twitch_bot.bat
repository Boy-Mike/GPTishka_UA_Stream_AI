@echo off
cd /d "%~dp0"
call .venv\Scripts\activate
set "PYTHONUNBUFFERED=1"
set "LOGS=logs"
if not exist "%LOGS%" mkdir "%LOGS%"

for /f "tokens=1-4 delims=/:. " %%a in ("%date% %time%") do set STAMP=%%d-%%b-%%a_%%c-%%d
set "OUT=%LOGS%\twitch_%STAMP%.log"

REM --- Відкрити PowerShell і НЕ закривати після завершення ---
start "TwitchBot" powershell -NoExit -Command ^
  "$Host.UI.RawUI.WindowTitle='Twitch Bot (debug)';" ^
  "$env:PYTHONUNBUFFERED='1';" ^
  "$log='%OUT%';" ^
  "Write-Host ('Лог -> ' + $log);" ^
  "python -u quick_twitch_test.py *>&1 | Tee-Object -FilePath $log"
