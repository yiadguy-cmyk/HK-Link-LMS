@echo off
rem Run the test suite with the project virtualenv when it exists.
setlocal
set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
"%PYTHON%" -m pytest %*
endlocal
