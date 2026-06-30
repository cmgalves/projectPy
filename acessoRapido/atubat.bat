@echo off
setlocal

cd /d E:\majic\python\acessoRapido

set "APP_NAME=FacilitadorAcesso"
set "ENTRY=app.py"
set "ICON_FILE=E:\majic\python\acessoRapido\FacilitadorAcesso.ico"
set "FINAL_EXE=E:\majic\python\acessoRapido\FacilitadorAcesso.exe"

echo ==========================================
echo   Build %APP_NAME% (com icone)
echo ==========================================

if not exist "%ENTRY%" (
  echo ERRO: arquivo %ENTRY% nao encontrado.
  pause
  exit /b 1
)

echo [1/8] Fechando exe antigo (se aberto)...
taskkill /IM %APP_NAME%.exe /F >nul 2>nul

echo [2/8] Atualizando pip...
python -m pip install --upgrade pip || goto :err

echo [3/8] Instalando dependencias do projeto...
python -m pip install -r requirements.txt || goto :err

echo [4/8] Garantindo pyinstaller + pillow...
python -m pip install --upgrade pyinstaller pillow || goto :err

echo [5/8] Limpando build anterior...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q %APP_NAME%.spec 2>nul

echo [6/8] Gerando executavel com icone...
if exist "%ICON_FILE%" (
  pyinstaller --noconfirm --onefile --windowed --name %APP_NAME% --icon "%ICON_FILE%" "%ENTRY%"
  if errorlevel 1 (
    echo AVISO: falha ao aplicar icone. Tentando build sem icone...
    pyinstaller --noconfirm --onefile --windowed --name %APP_NAME% "%ENTRY%" || goto :err
  )
) else (
  echo AVISO: icone nao encontrado. Build sem icone.
  pyinstaller --noconfirm --onefile --windowed --name %APP_NAME% "%ENTRY%" || goto :err
)

echo [7/8] Sobrescrevendo executavel final...
copy /Y "dist\%APP_NAME%.exe" "%FINAL_EXE%" >nul || goto :err

echo [8/8] Pronto.
echo EXE atualizado: %FINAL_EXE%
pause
exit /b 0

:err
echo ERRO: falha no build.
pause
exit /b 1