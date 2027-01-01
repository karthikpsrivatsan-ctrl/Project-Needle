@echo off
cd /d "%~dp0"
if not exist ".venv313\Scripts\python.exe" goto need
".venv313\Scripts\python.exe" explore.py
if errorlevel 1 pause
exit /b
:need
echo Start Needle first. Leave the server window open.
pause
