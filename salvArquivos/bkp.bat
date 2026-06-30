@echo off
setlocal

cd /d "%~dp0"

if not exist "logs" mkdir "logs"

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set TS=%%i
set "LOG_FILE=logs\backup_%TS%.log"

echo Iniciando backup em %date% %time% > "%LOG_FILE%"

where python >nul 2>nul
if %errorlevel%==0 (
  python backup.py --config config.json >> "%LOG_FILE%" 2>&1
) else (
  py backup.py --config config.json >> "%LOG_FILE%" 2>&1
)

set "EXIT_CODE=%errorlevel%"
if %EXIT_CODE%==0 (
  echo Backup concluido com sucesso. >> "%LOG_FILE%"
  echo Backup concluido. Log: %LOG_FILE%
) else (
  echo Backup finalizado com erro (codigo %EXIT_CODE%). >> "%LOG_FILE%"
  echo Backup com erro (codigo %EXIT_CODE%). Log: %LOG_FILE%
)

endlocal & exit /b %EXIT_CODE%
