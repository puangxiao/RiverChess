@echo off
setlocal EnableExtensions
cd /d "%~dp0"

rem 1) Packaged build (preferred): exe next to this file, or in any subfolder's dist\RiverChess
if exist "%~dp0RiverChess\RiverChess.exe" (
  start "" "%~dp0RiverChess\RiverChess.exe"
  exit /b 0
)
if exist "%~dp0dist\RiverChess\RiverChess.exe" (
  start "" "%~dp0dist\RiverChess\RiverChess.exe"
  exit /b 0
)
for /d %%D in ("%~dp0*") do (
  if exist "%%~fD\dist\RiverChess\RiverChess.exe" (
    start "" "%%~fD\dist\RiverChess\RiverChess.exe"
    exit /b 0
  )
)

rem 2) Source launch: verify the Python interpreter really works (skip Windows Store stubs)
set "PYW="
if exist "%LocalAppData%\Python\bin\pythonw.exe" set "PYW=%LocalAppData%\Python\bin\pythonw.exe"
if not defined PYW for /f "delims=" %%P in ('where pythonw.exe 2^>nul') do (
  if not defined PYW set "PYW=%%P"
)
if defined PYW (
  "%PYW%" -c "import pygame" >nul 2>nul
  if not errorlevel 1 (
    start "" "%PYW%" "%~dp0main.py"
    exit /b 0
  )
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import pygame" >nul 2>nul
  if not errorlevel 1 (
    start "" pyw -3 "%~dp0main.py"
    exit /b 0
  )
)

rem 3) Nothing worked: show a clear message instead of silently closing
echo.
echo [RiverChess] Cannot start the game on this computer.
echo   1. Run the installer (RiverChess_Setup_v1.2.0.exe) and use the shortcut, or
echo   2. Run the packaged program:  publish folder \ dist \ RiverChess \ RiverChess.exe, or
echo   3. Install Python 3.10+ and run:  pip install -r requirements.txt
echo.
pause
exit /b 1