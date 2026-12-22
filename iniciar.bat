@echo off
chcp 65001 >nul
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo Execute instalar.bat primeiro.
  pause
  exit /b 1
)
title D^&D Master Assistant
".venv\Scripts\python.exe" -m app %*
if errorlevel 1 pause
