@echo off
rem Finds a real Python (not the Microsoft Store stub), prepares .venv and starts the program
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install

set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1 && set "PY=py -3"
if not defined PY for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set PY="%%D\python.exe"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1 && set "PY=python"
if not defined PY (
    echo [ERROR] Python 3.9 or newer was not found. Install it from https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [INFO] Creating .venv with %PY% ...
%PY% -m venv .venv || goto failed

:install
".venv\Scripts\python.exe" -c "import pandas, openpyxl, matplotlib, PIL" >nul 2>&1 && goto start
echo [INFO] Installing libraries, please wait...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt || goto failed

:start
if not exist "data\input.xlsx" ".venv\Scripts\python.exe" generate_sample_data.py
".venv\Scripts\python.exe" main.py
pause
exit /b 0

:failed
echo [ERROR] Setup failed. Check the messages above and the internet connection.
pause
exit /b 1
