@echo off
echo Starting BMI Chat Backend...
cd /d "D:\ONEDRIVE\APPS\ChatBotsSaas"
call .venv\Scripts\activate.bat
python -m uvicorn app.main:app --host 0.0.0.0 --port 4000 --reload
pause
