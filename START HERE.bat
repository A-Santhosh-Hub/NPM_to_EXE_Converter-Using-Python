@echo off
title NPM to EXE Converter
color 0A
cd /d "%~dp0"

echo.
echo  ============================================================
echo   NPM PROJECT to WINDOWS .EXE CONVERTER
echo   Developed By Santhosh A
echo  ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  [ERROR] Python not found.
    echo  Install from: https://python.org/downloads
    echo  Tick "Add Python to PATH" when installing!
    echo.
    pause
    exit /b 1
)

node --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  [ERROR] Node.js not found.
    echo  Install from: https://nodejs.org/en/download
    echo.
    pause
    exit /b 1
)

echo  [OK] Python and Node.js found. Starting build...
echo.

python python-automation\build.py

if errorlevel 1 (
    color 0C
    echo.
    echo  BUILD FAILED. Check the logs\ folder for details.
) else (
    color 0A
    echo.
    echo  BUILD COMPLETE. Check the output\ folder for your EXE.
    if exist "output" start "" explorer.exe "%CD%\output"
)

echo.
pause
