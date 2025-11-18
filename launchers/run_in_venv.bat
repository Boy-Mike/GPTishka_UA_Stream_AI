@echo off
cd /d "%~dp0"
python -m venv .venv
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install elevenlabs pytchat sounddevice==0.4.7 numpy
echo VENV ready. Type: python voice_test.py
cmd /k
