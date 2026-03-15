@echo off
setlocal enabledelayedexpansion

:: ─────────────────────────────────────────────────────────────────
::  NPM PROJECT → WINDOWS .EXE CONVERTER
::  build.bat — Windows launcher
::  Developed By Santhosh A
::
::  FIX: When double-clicked, Windows closes the CMD window the
::  instant the script exits. This launcher detects that case and
::  re-launches itself inside a NEW persistent cmd window using
::  "cmd /k" so the window stays open after the build finishes.
:: ─────────────────────────────────────────────────────────────────

:: Detect if we were launched by double-click (parent is explorer.exe)
:: If so, relaunch inside a persistent "cmd /k" window and exit this one.
set "_launched_by_cmd=0"
for /f "tokens=2 delims= " %%A in ('wmic process where "ProcessId=%PPID%" get Name /value 2^>nul') do (
    if /i "%%A"=="cmd.exe"     set "_launched_by_cmd=1"
    if /i "%%A"=="powershell.exe" set "_launched_by_cmd=1"
    if /i "%%A"=="pwsh.exe"    set "_launched_by_cmd=1"
    if /i "%%A"=="ConEmu64.exe" set "_launched_by_cmd=1"
    if /i "%%A"=="WindowsTerminal.exe" set "_launched_by_cmd=1"
)

if "%_launched_by_cmd%"=="0" (
    :: Double-clicked from Explorer — open a new persistent window
    start "NPM to EXE Converter" cmd /k ""%~f0" --keep-open"
    exit /b 0
)

:: ─── From here we are running inside a real cmd window ────────────
title NPM to EXE Converter — Build Tool
color 0A
cd /d "%~dp0"

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║        NPM PROJECT → WINDOWS .EXE CONVERTER             ║
echo  ║             Production Build Engine v1.0                ║
echo  ║                                                          ║
echo  ║               Developed By Santhosh A                   ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  Working directory: %CD%
echo.

:: ─── Check Python ────────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  ┌─────────────────────────────────────────────────────┐
    echo  │  ERROR: Python not found                            │
    echo  │                                                     │
    echo  │  Install Python 3.8+ from:                         │
    echo  │  https://python.org/downloads                      │
    echo  │                                                     │
    echo  │  IMPORTANT: Check "Add Python to PATH" during      │
    echo  │  installation, then re-run this script.            │
    echo  └─────────────────────────────────────────────────────┘
    echo.
    goto :done_with_error
)
for /f "tokens=*" %%V in ('python --version 2^>^&1') do echo  [OK] %%V found

:: ─── Check Node.js ───────────────────────────────────────────────
node --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  ┌─────────────────────────────────────────────────────┐
    echo  │  ERROR: Node.js not found                           │
    echo  │                                                     │
    echo  │  Install Node.js LTS from:                         │
    echo  │  https://nodejs.org/en/download                    │
    echo  │                                                     │
    echo  │  Restart this script after installing.             │
    echo  └─────────────────────────────────────────────────────┘
    echo.
    goto :done_with_error
)
for /f "tokens=*" %%V in ('node --version 2^>^&1') do echo  [OK] Node.js %%V found

:: ─── Check NPM ───────────────────────────────────────────────────
npm --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  [ERROR] NPM not found. Reinstall Node.js from https://nodejs.org
    echo.
    goto :done_with_error
)
for /f "tokens=*" %%V in ('npm --version 2^>^&1') do echo  [OK] NPM v%%V found

:: ─── Check input project ─────────────────────────────────────────
if not exist "input-project\package.json" (
    if "%1"=="" (
        color 0E
        echo.
        echo  ┌─────────────────────────────────────────────────────┐
        echo  │  WARNING: No project found in input-project\        │
        echo  │                                                     │
        echo  │  To convert your project:                          │
        echo  │    1. Copy your NPM project into input-project\    │
        echo  │    2. Run this script again                        │
        echo  │                                                     │
        echo  │  Or drag-and-drop your project folder onto         │
        echo  │  this .bat file to specify a custom path.          │
        echo  └─────────────────────────────────────────────────────┘
        echo.
        echo  Would you like to use the built-in DEMO app instead?
        echo.
        choice /C YN /M "  Run demo build? (Y=Yes, N=Exit)"
        if errorlevel 2 goto :done_with_error
        :: Copy demo app to input-project
        if not exist "input-project" mkdir input-project
        xcopy /E /I /Y "demo-app\*" "input-project\" >nul
        echo  [OK] Demo app copied to input-project\
        echo.
    )
)

:: ─── Run build ───────────────────────────────────────────────────
echo.
echo  ════════════════════════════════════════════════════════════
echo   STARTING BUILD PIPELINE
echo  ════════════════════════════════════════════════════════════
echo.

if "%1"=="" (
    python python-automation\build.py
) else (
    python python-automation\build.py %1
)

set BUILD_EXIT=%errorlevel%

echo.
if %BUILD_EXIT% NEQ 0 (
    color 0C
    echo  ════════════════════════════════════════════════════════════
    echo   BUILD FAILED  (exit code: %BUILD_EXIT%)
    echo  ════════════════════════════════════════════════════════════
    echo.
    echo  Troubleshooting:
    echo    1. Check the logs\ folder for detailed error output
    echo    2. Make sure your project builds with: npm run build
    echo    3. Ensure package.json has a "build" script
    echo    4. Run: python python-automation\validate.py
    echo.
    goto :done_with_error
) else (
    color 0A
    echo  ════════════════════════════════════════════════════════════
    echo   BUILD SUCCESSFUL!
    echo  ════════════════════════════════════════════════════════════
    echo.
    echo  Your EXE is ready in the output\ folder.
    echo.
    :: Open output folder in Explorer automatically
    if exist "output" (
        echo  Opening output\ folder...
        start "" explorer.exe "%CD%\output"
    )
    goto :done_success
)

:done_with_error
echo  ────────────────────────────────────────────────────────────
echo  Press any key to close this window...
echo  ────────────────────────────────────────────────────────────
pause >nul
exit /b 1

:done_success
echo  ────────────────────────────────────────────────────────────
echo  Press any key to close this window...
echo  ────────────────────────────────────────────────────────────
pause >nul
exit /b 0
