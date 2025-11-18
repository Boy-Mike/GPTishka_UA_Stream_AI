@echo off
title 🚀 GPTishka_UA Stream AI - Launcher
chcp 65001 >nul
color 0b

:: Працюємо з папки скрипта
cd /d "%~dp0"

:: Активуємо venv
call .\.venv\Scripts\activate

:: Перевіряємо, що є .env
if not exist ".env" (
  echo ❌ Файл .env не знайдено. Заповни ключі.
  pause
  exit /b
)

:: Перевіряємо, що є main.py
if not exist "main.py" (
  echo ❌ Файл main.py не знайдено.
  pause
  exit /b
)

echo 🚀 Запуск GPTishka_UA...
".\.venv\Scripts\python.exe" "main.py"

echo ✅ GPTishka_UA завершив роботу.
pause
