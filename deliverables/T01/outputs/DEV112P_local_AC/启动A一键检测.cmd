@echo off
setlocal
chcp 65001 >nul
"%~dp0venv\Scripts\python.exe" -X utf8 -B "%~dp0run_local_ac.py" a050 %*
set "RADAR_EXIT=%ERRORLEVEL%"
pause
exit /b %RADAR_EXIT%
