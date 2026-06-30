@echo off
setlocal

cd /d "%~dp0"

powershell -ExecutionPolicy Bypass -File "%~dp0build_exe.ps1"
if errorlevel 1 (
  echo.
  echo Falha ao gerar executavel.
  exit /b 1
)

echo.
echo Executavel criado em dist\ControleMonitores.exe
exit /b 0
