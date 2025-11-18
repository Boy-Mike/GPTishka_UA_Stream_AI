@echo off
cd /d "%~dp0"
@echo off
set BASE=%~dp0
set PY=%BASE%.venv\Scripts\python.exe
if exist "%PY%" (
  "%PY%" "%BASE%launcher_v2.py"
) else (
  echo [WARN] .venv python not found, using system python
  python "%BASE%launcher_v2.py"
)

