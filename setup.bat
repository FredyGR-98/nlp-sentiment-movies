@echo off
REM Configuracion rapida para Windows

echo.
echo ============================================================
echo  SETUP: OCR + Excel + NLP Opcional
echo ============================================================
echo.

echo [1/4] Verificando Python...
py --version
if errorlevel 1 (
    echo ERROR: Python no encontrado
    pause
    exit /b 1
)

echo.
echo [2/4] Creando entorno virtual...
if not exist venv (
    py -m venv venv
    echo Entorno creado.
) else (
    echo Entorno ya existe.
)

echo.
echo [3/4] Instalando dependencias...
call venv\Scripts\activate.bat
py -m pip install --upgrade pip > nul 2>&1
pip install -r requirements.txt

echo.
echo ============================================================
echo  SETUP COMPLETADO
echo ============================================================
echo.
echo Para usar el proyecto:
echo    venv\Scripts\python src/main.py
echo.
echo O simplemente ejecuta:
echo    run.bat
echo.
pause
