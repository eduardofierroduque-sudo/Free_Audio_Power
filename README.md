# Free Audio Power v0.1

Respaldo del prototipo de escritorio para Windows creado por **Eduardo Fierro Duque**. La aplicación convierte documentos PDF con texto seleccionable en audio MP3 o WAV mediante Python.

## Contenido del respaldo

- `FreeAudioPower_v0_1/`: código fuente, scripts de instalación y apertura, pruebas automatizadas y manual de uso.
- `Free_Audio_Power_v0.1_Documentacion_Tecnica_y_Manual.pdf`: documentación técnica y manual en formato PDF.

## Inicio rápido

1. Abre la carpeta `FreeAudioPower_v0_1` en Windows 10 u 11.
2. Instala Python 3.11 o 3.12 de 64 bits y habilita **Add Python to PATH**.
3. Ejecuta `INSTALAR.bat` para crear el entorno virtual e instalar las dependencias.
4. Ejecuta `ABRIR.bat` para iniciar la aplicación.

Consulta el [manual completo de la aplicación](FreeAudioPower_v0_1/README.md) para conocer los motores de voz, las opciones de conversión, las limitaciones y el procedimiento de pruebas.

## Notas sobre el respaldo

- El entorno virtual `.venv`, las cachés y los audios generados no se incluyen porque son archivos locales o regenerables.
- Este proyecto es un prototipo en Python; no incluye un instalador EXE.
- Edge TTS requiere conexión a Internet y envía el texto seleccionado al servicio de síntesis. No uses documentos privados o confidenciales con ese motor.
- La documentación correspondiente a esta versión se conserva en el PDF incluido en la raíz del repositorio.
