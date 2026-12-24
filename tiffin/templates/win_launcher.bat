@echo off
rem Tiffin Windows launcher for @@APPNAME@@ — assumes Python 3 is installed and on PATH.
rem Creates a per-user venv once, installs the app's requirements, then runs the server.
setlocal enableextensions
title @@APPNAME@@

set "ROOT=%~dp0"
set "APPDIR=%ROOT%app"
set "BASEDIR=%LOCALAPPDATA%\@@APPNAME@@"
set "TIFFIN_DATA=%BASEDIR%\data"
set "VENV=%BASEDIR%\venv"
set "PY=%VENV%\Scripts\python.exe"

if not exist "%TIFFIN_DATA%" mkdir "%TIFFIN_DATA%"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo @@APPNAME@@ needs Python 3, but it was not found on your PATH.
  echo Install it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^) and run this again.
  echo.
  pause
  exit /b 1
)

if not exist "%PY%" (
  echo Setting up @@APPNAME@@ for first use. This runs once and may take a minute...
  python -m venv "%VENV%" || (echo Could not create the environment.& pause & exit /b 1)
  "%PY%" -m pip install --upgrade pip
  if exist "%APPDIR%\requirements.txt" "%PY%" -m pip install -r "%APPDIR%\requirements.txt"
)

set "TIFFIN_HOST=127.0.0.1"
set "TIFFIN_PORT=@@PORT@@"

echo.
echo @@APPNAME@@ is starting at http://127.0.0.1:@@PORT@@/
echo Keep this window open while you use @@APPNAME@@. Close it to quit.
echo.
rem Open the browser a moment after the server starts (detached, so it doesn't block).
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:@@PORT@@/'"
"%PY%" "%APPDIR%\@@ENTRY@@"
