@echo off
setlocal

cd /d "%~dp0"

if not exist "logs" mkdir "logs"

for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set d=%%c-%%a-%%b
for /f "tokens=1-3 delims=:., " %%a in ('time /t') do set t=%%a-%%b
set LOG_FILE=logs\backup_%d%_%t%.log

echo Iniciando backup... > "%LOG_FILE%"

where python >nul 2>nul
if %errorlevel%==0 (
  python backup.py --config config.json >> "%LOG_FILE%" 2>&1
) else (
  py backup.py --config config.json >> "%LOG_FILE%" 2>&1
)

echo.
echo Backup concluido. Log: %LOG_FILE%
endlocal
