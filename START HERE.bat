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
echo  Root folder: %CD%
echo.

:: ── Check Python ─────────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  [ERROR] Python not found!
    echo.
    echo  1. Download from: https://python.org/downloads
    echo  2. Run the installer
    echo  3. TICK the box: "Add Python to PATH"
    echo  4. Close and re-open this window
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
    echo  1. Download LTS from: https://nodejs.org/en/download
    echo  2. Run installer (keep all defaults)
    echo  3. Close and re-open this window
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%V in ('node --version 2^>^&1') do echo  [OK] Node.js %%V

echo.

:: ── Check for project ────────────────────────────────────────────
if exist "input-project\package.json" (
    echo  [OK] Project found in input-project\
    goto :run_build
)

:: No project found — show instructions
color 0E
echo  ============================================================
echo   NO PROJECT FOUND IN input-project\
echo  ============================================================
echo.
echo  TO CONVERT YOUR OWN PROJECT:
echo    1. Open the input-project\ folder (it's inside this folder)
echo    2. Copy ALL files from your NPM project into it
echo       (package.json must be directly inside input-project\)
echo    3. Run this script again
echo.
echo  ============================================================
echo.

if not exist "demo-app\package.json" goto :no_demo

echo  OR: Run the built-in DEMO app to test the converter now.
echo.
choice /C YN /M "  Copy demo app and run a test build now? (Y=Yes, N=Exit)"
if errorlevel 2 (
    echo.
    echo  OK. Add your project to input-project\ and run again.
    echo.
    pause
    exit /b 0
)

:: Copy demo to input-project
color 0A
echo.
echo  Copying demo app to input-project\...
if not exist "input-project" mkdir "input-project"
xcopy /E /I /Y "demo-app\*" "input-project\" >nul
echo  [OK] Demo app ready.
echo.
goto :run_build

:no_demo
echo  Add your NPM project to input-project\ then run this script again.
echo.
pause
exit /b 1

:run_build
color 0A
echo  ============================================================
echo   STARTING BUILD PIPELINE...
echo  ============================================================
echo.

python python-automation\build.py %*

set BUILD_RESULT=%errorlevel%
echo.

if %BUILD_RESULT% NEQ 0 (
    color 0C
    echo  ============================================================
    echo   BUILD FAILED
    echo  ============================================================
    echo.
    echo  Check the logs\ folder for details.
    echo  Run:  python python-automation\validate.py  for a diagnosis.
    echo.
) else (
    color 0A
    echo  ============================================================
    echo   BUILD COMPLETE!  Your EXE is in the output\ folder.
    echo  ============================================================
    echo.
    if exist "output" start "" explorer.exe "%CD%\output"
)

pause
