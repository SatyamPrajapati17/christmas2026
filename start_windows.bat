@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt || goto end
start "" http://localhost:3005
python app.py
:end
pause
