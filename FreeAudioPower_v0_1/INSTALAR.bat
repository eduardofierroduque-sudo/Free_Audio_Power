@echo off
setlocal
cd /d "%~dp0"
echo Free Audio Power - Instalacion inicial
echo Se recomienda Python 3.11 o 3.12 de 64 bits.
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3.11 -m venv .venv
if not errorlevel 1 goto install
py -3.12 -m venv .venv
if not errorlevel 1 goto install
:fallback
python -m venv .venv
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo.
echo Listo. Abre ABRIR.bat para iniciar.
pause
exit /b 0
:fail
echo.
echo Fallo la instalacion. Revisa Internet y tu instalacion de Python.
pause
exit /b 1
