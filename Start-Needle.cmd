@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto packages
py -3.12 -m venv .venv
if not errorlevel 1 goto packages
python -c "import sys,struct;sys.exit(0 if sys.version_info[:2] in [(3,11),(3,12)] and struct.calcsize('P')==8 else 1)"
if errorlevel 1 goto needpython
python -m venv .venv
if errorlevel 1 goto fail
:packages
if exist ".venv\needle-ready" goto run
echo Installing Needle dependencies. This step needs internet on first use.
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
echo installed>.venv\needle-ready
:run
".venv\Scripts\python.exe" run.py
if errorlevel 1 goto fail
exit /b 0
:needpython
echo Install Python 3.12 x64 from python.org, including the Python launcher, then run this file again.
:fail
echo Needle stopped. Check the messages above and README.md.
pause
exit /b 1
