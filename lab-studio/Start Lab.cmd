@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 tools\serve_lab.py
goto done
:usepython
python tools\serve_lab.py
:done
if errorlevel 1 pause
