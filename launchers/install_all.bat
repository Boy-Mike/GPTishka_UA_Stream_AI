@echo off
setlocal ENABLEEXTENSIONS
cd /d "%~dp0"
chcp 65001 >nul

title GPTishka_UA Installer
echo =========================================
echo =     GPTishka_UA Stream AI Installer   =
echo =========================================
echo.

REM 0) Pick python to use
set "VENV_PY=%CD%\.venv\Scripts\python.exe"
if exist "%VENV_PY%" goto :venv_ready

REM try create venv with py first, then python
echo [*] Creating virtual environment .venv ...
where py >nul 2>nul
if %ERRORLEVEL%==0 (
  REM prefer latest installed (3.x)
  py -3 -m venv .venv || py -m venv .venv
) else (
  where python >nul 2>nul || (
    echo [X] Python is not installed. Get it from https://www.python.org/downloads/
    pause
    exit /b 1
  )
  python -m venv .venv
)

if not exist ".venv\Scripts\python.exe" (
  echo [X] Failed to create venv.
  pause
  exit /b 1
)

:venv_ready
set "VENV_DIR=%CD%\.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_PIP=%VENV_DIR%\Scripts\pip.exe"

echo [*] Upgrading pip...
"%VENV_PY%" -m pip install --upgrade pip

echo [*] Installing requirements (if any)...
if exist "requirements.txt" (
  "%VENV_PIP%" install -r requirements.txt
) else (
  echo [i] requirements.txt not found — skipping.
)

REM Extra deps often missing from reqs:
"%VENV_PIP%" install elevenlabs pytchat >nul 2>nul

REM 1) Ensure .env exists
if not exist ".env" (
  if exist ".env.example" (
    copy /y ".env.example" ".env" >nul
    echo [*] Created .env from .env.example. Open and fill your keys.
  ) else (
    echo OPENAI_API_KEY= >> ".env"
    echo ELEVENLABS_API_KEY= >> ".env"
    echo [*] Created blank .env. Fill your keys.
  )
)

echo.
echo ============== QUICK MENU ==============
echo [1] Run Twitch bot (main.py)
echo [2] Run YouTube bot (youtube_main.py)
echo [3] Voice test (voice_test.py)
echo [4] Open .env in Notepad
echo [5] Open config.yaml in Notepad
echo [0] Exit
echo ========================================
choice /c 123450 /n /m "Choose: "
set "opt=%errorlevel%"
echo.

if "%opt%"=="6" goto :eof
if "%opt%"=="5" ( if exist "config.yaml" ( start notepad.exe "config.yaml" ) else ( echo [i] config.yaml not found. ) & goto :done )
if "%opt%"=="4" ( start notepad.exe ".env" & goto :done )
if "%opt%"=="3" ( if exist "voice_test.py" ( "%VENV_PY%" "voice_test.py" ) else ( echo [i] voice_test.py not found. ) & goto :done )
if "%opt%"=="2" ( if exist "youtube_main.py" ( "%VENV_PY%" "youtube_main.py" ) else ( echo [i] youtube_main.py not found. ) & goto :done )
if "%opt%"=="1" ( if exist "main.py" ( "%VENV_PY%" "main.py" ) else ( echo [i] main.py not found. ) & goto :done )

goto :eof

:done
echo.
echo [*] Finished. Press any key to close...
pause >nul
endlocal
exit /b
