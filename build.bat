@echo off
setlocal enabledelayedexpansion
title NPM to EXE Converter
color 0A
cd /d "%~dp0"

echo.
echo  ============================================================
echo   NPM PROJECT to WINDOWS .EXE CONVERTER
echo   Production Build Engine v1.0
echo   Developed By Santhosh A
echo  ============================================================
echo.

:: ── Check Python ─────────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  [ERROR] Python not found!
    echo.
    echo  Install Python 3.8+ from: https://python.org/downloads
    echo  IMPORTANT: Tick "Add Python to PATH" when installing.
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%V in ('python --version 2^>^&1') do echo  [OK] %%V

:: ── Check Node.js ────────────────────────────────────────────────
node --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  [ERROR] Node.js not found!
    echo.
    echo  Install Node.js LTS from: https://nodejs.org/en/download
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%V in ('node --version 2^>^&1') do echo  [OK] Node.js %%V

:: ── Check NPM ────────────────────────────────────────────────────
npm --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  [ERROR] NPM not found. Reinstall Node.js from https://nodejs.org
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%V in ('npm --version 2^>^&1') do echo  [OK] NPM v%%V

echo.

:: ── Check input project ──────────────────────────────────────────
if not exist "input-project\package.json" (
    color 0E
    echo  [WARN] No package.json found in input-project\
    echo.
    echo  Please copy your NPM project into the input-project\ folder,
    echo  then run this script again.
    echo.
    echo  Or run:  python python-automation\build.py C:\path\to\project
    echo.
    pause
    exit /b 1
)

:: ── Run the build ────────────────────────────────────────────────
echo  [....] Starting build pipeline...
echo.
python python-automation\build.py

set BUILD_RESULT=%errorlevel%
echo.

if %BUILD_RESULT% NEQ 0 (
    color 0C
    echo  ============================================================
    echo   BUILD FAILED
    echo  ============================================================
    echo.
    echo  Check the logs\ folder for details.
    echo  Common fixes:
    echo    - Make sure your project has a "build" script in package.json
    echo    - Run:  python python-automation\validate.py
    echo.
) else (
    color 0A
    echo  ============================================================
    echo   BUILD COMPLETE - Your EXE is in the output\ folder!
    echo  ============================================================
    echo.
    if exist "output" start "" explorer.exe "%CD%\output"
)

pause
