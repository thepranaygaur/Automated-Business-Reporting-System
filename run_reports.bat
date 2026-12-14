@echo off
cd /d "%~dp0"
"%~dp0venv\Scripts\python.exe" "%~dp0run_reports.py" %*
exit /b %errorlevel%
