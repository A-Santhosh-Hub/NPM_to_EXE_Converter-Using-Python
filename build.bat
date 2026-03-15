@echo off
setlocal enabledelayedexpansion
title NPM to EXE Converter — Build Tool
color 0A

echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║      NPM PROJECT → WINDOWS .EXE CONVERTER           ║
echo  ║           Production Build Engine v1.0              ║
echo  ║              Developed By Santhosh A                ║
echo  ╚══════════════════════════════════════════════════════╝
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found. Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

:: Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Node.js not found. Please install Node.js from https://nodejs.org
    pause
    exit /b 1
)

:: Check NPM
npm --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] NPM not found. Please install Node.js (includes NPM) from https://nodejs.org
    pause
    exit /b 1
)

echo  [OK] Prerequisites verified
echo.

:: Run Python build automation
echo  [BUILD] Starting Python automation layer...
echo.
python python-automation\build.py %*

if errorlevel 1 (
    echo.
    echo  [ERROR] Build failed. Check logs\ directory for details.
    echo.
    pause
    exit /b 1
)

echo.
echo  [DONE] Build completed successfully!
echo  [DONE] Check the output\ folder for your .exe file.
echo.
pause
