@echo off
REM Ejecuta el smoke test del proyecto

echo Activando entorno virtual...
call venv\Scripts\activate.bat

echo.
echo Ejecutando validacion...
venv\Scripts\python test_pipeline.py

pause
