@echo off
:: ─────────────────────────────────────────────────────────────────
::  START HERE.bat
::  The simplest possible launcher — always stays open.
::  Double-click THIS file if build.bat closes too fast.
::  Developed By Santhosh A
:: ─────────────────────────────────────────────────────────────────
cmd /k "cd /d "%~dp0" && build.bat --keep-open"
