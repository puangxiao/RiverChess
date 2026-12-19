@echo off
setlocal
cd /d "%~dp0"

rem Prefer a windowless Python launcher; fall back to python/py with a console.
where pyw >nul 2>nul
if not errorlevel 1 (
  start "" pyw -3 "%~dp0main.py"
  exit /b 0
)
where pythonw >nul 2>nul
if not errorlevel 1 (
  start "" pythonw "%~dp0main.py"
  exit /b 0
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0main.py"
  if errorlevel 1 pause
  exit /b %errorlevel%
)
where python >nul 2>nul
if not errorlevel 1 (
  python "%~dp0main.py"
  if errorlevel 1 pause
  exit /b %errorlevel%
)
echo Python 3 was not found. Please install Python 3.10+ and run: pip install -r requirements.txt
pause
exit /b 1