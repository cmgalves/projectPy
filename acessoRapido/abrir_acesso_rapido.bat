@echo off
setlocal

cd /d "%~dp0"
set "ENTRY=app.py"

if not exist "%ENTRY%" (
  echo ERRO: nao encontrei "%ENTRY%" em "%~dp0".
  pause
  exit /b 1
)

rem 1) Tenta usar pythonw do sistema (sem janela de terminal)
for /f "delims=" %%I in ('where pythonw 2^>nul') do (
  start "" "%%I" "%ENTRY%"
  exit /b 0
)

rem 2) Fallback para pyw launcher
for /f "delims=" %%I in ('where pyw 2^>nul') do (
  start "" "%%I" -3 "%ENTRY%"
  exit /b 0
)

rem 3) Ultimo fallback: py -3 (pode abrir terminal)
for /f "delims=" %%I in ('where py 2^>nul') do (
  start "" "%%I" -3 "%ENTRY%"
  exit /b 0
)

echo ERRO: Python nao encontrado (pythonw/pyw/py).
echo Instale o Python no Windows e habilite "Add Python to PATH".
pause
exit /b 1
