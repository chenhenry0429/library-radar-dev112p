@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
python -X utf8 -B short_test.py
pause
