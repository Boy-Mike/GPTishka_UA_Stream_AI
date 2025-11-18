@echo off
cd /d "%~dp0"
call .venv\Scripts\activate
set "PYTHONUNBUFFERED=1"
set "LOGS=logs"
if not exist "%LOGS%" mkdir "%LOGS%"

for /f "tokens=1-4 delims=/:. " %%a in ("%date% %time%") do set STAMP=%%d-%%b-%%a_%%c-%%d
set "OUT=%LOGS%\youtube_%STAMP%.log"

start "YouTubeBot" powershell -NoExit -Command ^
  "$Host.UI.RawUI.WindowTitle='YouTube Bot (debug)';" ^
  "$env:PYTHONUNBUFFERED='1';" ^
  "$log='%OUT%';" ^
  "Write-Host ('Лог -> ' + $log);" ^
  "python -u quick_twitch_tts_test.py *>&1 | Tee-Object -FilePath $log"
