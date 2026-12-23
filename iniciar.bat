@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0backend"
set "PYTHON=%~dp0runtime\python.exe"
if exist "%PYTHON%" goto pronto
set "PYTHON=%~dp0backend\.venv\Scripts\python.exe"
if exist "%PYTHON%" goto executar
echo Execute instalar.bat primeiro.
pause
exit /b 1

:pronto
rem Versao com o Python dentro: os dados ficam fora da pasta do programa, para sobreviver a
rem atualizacoes. Uma pasta "data" ao lado deste arquivo ou um .env tem preferencia.
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
if defined DND_DATA_DIR goto executar
if exist "%~dp0data\" goto executar
if exist "%~dp0.env" goto executar
set "DND_DATA_DIR=%LOCALAPPDATA%\DnD Master Assistant"

:executar
title D^&D Master Assistant
"%PYTHON%" -m app %*
if errorlevel 1 pause
