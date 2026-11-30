@echo off
chcp 65001 >nul
title Gestao de Inteligencia Comercial - Servidor Local Pendrive
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0servidor_pendrive.ps1" -RootDir "%~dp0."
if errorlevel 1 (
  echo.
  echo Ocorreu um erro ao iniciar o servidor local.
  pause
)
