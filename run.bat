@echo off
REM Ejecuta el pipeline principal usando el entorno virtual local

echo Activando entorno virtual...
call venv\Scripts\activate.bat

echo.
echo Ejecutando pipeline...
venv\Scripts\python src/main.py

pause
