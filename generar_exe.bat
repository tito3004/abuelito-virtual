@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ======================================================
echo   Generando ejecutable AbuelitoVirtual.exe (Windows)
echo ======================================================
python -m pip install --upgrade pyinstaller
python -m PyInstaller --clean --noconfirm AbuelitoVirtual.spec
if exist "dist\AbuelitoVirtual.exe" (
    if exist ".env" copy /Y ".env" "dist\.env" >nul
    echo.
    echo [LISTO] Ejecutable creado en: dist\AbuelitoVirtual.exe
    echo Recuerda tener tu archivo .env junto a AbuelitoVirtual.exe.
) else (
    echo.
    echo [ERROR] No se pudo generar el ejecutable. Revisa los mensajes anteriores.
)
pause
