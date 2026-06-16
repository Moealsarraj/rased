@echo off
REM First run: python -m flask --app wsgi:app init-admin
REM Then start the server:
cd /d %~dp0
python wsgi.py
pause
