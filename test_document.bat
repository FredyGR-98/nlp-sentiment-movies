@echo off
REM Prueba manual para un PDF o imagen

echo.
echo ============================================================
echo  PRUEBA DE DOCUMENTO
echo ============================================================
echo.

set /p DOC_PATH=Ruta del PDF o imagen: 
if "%DOC_PATH%"=="" (
    echo Debes indicar una ruta.
    pause
    exit /b 1
)

set /p OCR_LANG=Idioma OCR [spa/eng] (Enter = spa): 
if "%OCR_LANG%"=="" set OCR_LANG=spa

echo.
call venv\Scripts\activate.bat
venv\Scripts\python test_document.py "%DOC_PATH%" --lang %OCR_LANG%

pause
