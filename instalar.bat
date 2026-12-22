@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 scripts\instalar.py %*
) else (
  python scripts\instalar.py %*
)
if errorlevel 1 (
  echo.
  echo A instalacao nao foi concluida. Veja a mensagem acima.
  echo Se o Python nao foi encontrado: https://www.python.org/downloads/
  if not defined CI pause
  exit /b 1
)
if not defined CI pause
