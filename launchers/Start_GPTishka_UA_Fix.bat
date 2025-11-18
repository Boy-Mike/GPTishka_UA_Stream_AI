@echo off
title GPTishka_UA — Stream AI Launcher (UTF-8 Fix)
chcp 65001 >nul
color 0a

cd /d "%~dp0"

echo Перевіряємо venv...
if exist ".venv\Scripts\activate" (
  call .venv\Scripts\activate
) else (
  echo ❌ Віртуальне середовище не знайдено!
  echo ▶ Створи:  py -3 -m venv .venv
  pause
  exit /b
)

echo 🚀 Запускаємо бота...
".\.venv\Scripts\python.exe" "main.py"

echo ✅ Завершено.
pause
