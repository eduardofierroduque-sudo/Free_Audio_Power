@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Ejecuta INSTALAR.bat primero.
 pause
 exit /b 1
)
echo Instalando motor local Kokoro, con PyTorch y dependencias.
echo Puede requerir una descarga considerable. El modelo se descarga en el primer uso.
".venv\Scripts\python.exe" -m pip install -r requirements-kokoro.txt
if errorlevel 1 (
 echo No se pudo instalar Kokoro. Usa Edge TTS o revisa README.md.
 pause
 exit /b 1
)
echo Listo. Puedes seleccionar Kokoro en ABRIR.bat.
pause
