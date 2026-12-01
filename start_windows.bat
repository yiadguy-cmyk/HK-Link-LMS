@echo off
echo ============================================================
echo   HK-Link Logistics Management System (v4.0 Full-Stack)
echo ============================================================

where py >nul 2>nul
if %errorlevel%==0 (
    set PY_CMD=py
) else (
    set PY_CMD=python
)

echo Installing Flask (if needed)...
%PY_CMD% -m pip install -r requirements.txt
echo.
echo Starting Flask Backend Server at http://127.0.0.1:5000 ...
echo Keep this black window open while using the website!
echo.
start http://127.0.0.1:5000
%PY_CMD% app.py
pause
