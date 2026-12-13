@echo off
setlocal
chcp 65001 >nul
set "RADAR_REVIEW=%~dp0..\..\work\library-radar-v121-review"
set "RADAR_EXPECTED=ab409fdcdae21b8c93aef4794bb0daa92aa144c8"
set "RADAR_CURRENT="
for /f %%H in ('git -C "%RADAR_REVIEW%" rev-parse HEAD 2^>nul') do set "RADAR_CURRENT=%%H"
if /i not "%RADAR_CURRENT%"=="%RADAR_EXPECTED%" (
    echo Candidate ab409fd is unavailable. Verify the review checkout.
    pause
    exit /b 1
)
set "RADAR_C_ROOT="
for /d %%D in ("%RADAR_REVIEW%\C_cy071210_*") do set "RADAR_C_ROOT=%%~fD\seat-detection"
if not defined RADAR_C_ROOT (
    echo C algorithm folder is unavailable.
    pause
    exit /b 1
)
"%~dp0venv\Scripts\python.exe" -X utf8 -B "%~dp0live_field_test.py" --c-root "%RADAR_C_ROOT%" --config "%RADAR_C_ROOT%\config\M1_dev112p_v1.2.1.json" --port 8765 --open-onelab --open-browser %*
set "RADAR_EXIT=%ERRORLEVEL%"
pause
exit /b %RADAR_EXIT%
