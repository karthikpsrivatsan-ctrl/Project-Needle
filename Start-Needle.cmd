@echo off
setlocal
cd /d "%~dp0"
if exist ".venv313\Scripts\python.exe" goto packages
py -3.13 -c "import sys;assert sys.maxsize>2**32" >nul 2>&1
if errorlevel 1 goto fallback
py -3.13 -m venv .venv313
if errorlevel 1 goto fail
goto packages
:fallback
python -c "import sys;assert sys.version_info[:2]==(3,13) and sys.maxsize>2**32" >nul 2>&1
if errorlevel 1 goto needpython
python -m venv .venv313
if errorlevel 1 goto fail
:packages
if exist ".venv313\needle-ready" goto run
echo Installing Needle for Python 3.13. First start requires internet.
".venv313\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
echo installed>.venv313\needle-ready
:run
".venv313\Scripts\python.exe" run.py
if errorlevel 1 goto fail
exit /b 0
:needpython
echo Could not find 64-bit Python 3.13. Detected interpreters:
py -0p
where python
:fail
echo See messages above. You can also open this project in PyCharm using Python 3.13.
pause
exit /b 1
