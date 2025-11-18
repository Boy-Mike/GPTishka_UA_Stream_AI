@echo off
title ==== GPTishka_UA Stream AI — Launcher ====
chcp 65001 >nul
setlocal

REM Переходимо в теку батника
cd /d "%~dp0"

REM Активуємо/створюємо venv
if not exist ".venv\Scripts\activate" (
  echo 🔧 Створюю .venv ...
  py -3 -m venv .venv || (echo ❌ Не вийшло створити venv & pause & exit /b)
)
call .venv\Scripts\activate

REM Ставимо залежності в VENV
python -m pip install --upgrade pip wheel
pip install -r requirements.txt
REM опційно: playsound стабільна
pip install playsound==1.2.2

echo ✅ Бібліотеки готові.

REM Стартуємо Twitch/YouTube у окремих вікнах
start "Twitch bot GPTishka_UA" cmd /k ""%CD%\.venv\Scripts\python.exe" "%CD%\main.py""
start "YouTube bot GPTishka_UA" cmd /k ""%CD%\.venv\Scripts\python.exe" "%CD%\youtube_main.py""

echo ✅ Усі процеси запущені.
pause
