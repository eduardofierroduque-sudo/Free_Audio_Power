# FREE AUDIO POWER v0.1
### Conversor de PDF a MP3 y WAV · Prototipo de escritorio

Proyecto experimental de Eduardo Fierro Duque. Primera compilación de código fuente Python para Windows. No es un instalador EXE.

## 1. Inicio rápido (Windows 10/11)

1. Extrae el ZIP completo en una carpeta normal, por ejemplo C:\\FreeAudioPower.
2. Comprueba que tienes Python de 64 bits instalado. Recomendamos Python 3.11 o 3.12 desde https://www.python.org/downloads/. En el instalador de Python, selecciona «Add Python to PATH».
3. Haz doble clic en **INSTALAR.bat**. Crea un entorno virtual .venv en la carpeta del programa y descarga pypdf, edge-tts y el ejecutable de FFmpeg mediante imageio-ffmpeg. Necesitas Internet. No necesitas abrir una cuenta ni introducir una API key para probar Edge TTS.
4. Una vez finalizada la instalación, haz doble clic en **ABRIR.bat**. Si Windows advierte sobre archivos descargados, inspecciona el contenido de los BAT y ejecútalos solo si confías en el código.
5. Selecciona un PDF. La app analiza el texto localmente y muestra una previsualización de la primera página del rango.
6. Elige Edge TTS, una voz y presiona «Escuchar muestra». La muestra será reproducida por el reproductor predeterminado de Windows. El servicio externo debe recibir el texto de la muestra para sintetizarlo.
7. Selecciona primero el rango 1 a 2, MP3 a 96 kbps, una pista cada 10 páginas y tu carpeta de salida. Presiona «GENERAR / REANUDAR AUDIO» y confirma el envío de texto a Edge.
8. Al terminar, utiliza «Abrir salida». Las pistas estarán en la subcarpeta Audio del proyecto.

## 2. Prueba del procesamiento largo

Se incluye **Prueba_100_paginas.pdf**, un PDF sintético de 100 hojas y 17.900 palabras extraíbles en esta prueba. No es un manual pedagógico ni de certificación. Cada página contiene un marcador numérico.

- Primero convierte 1–2 páginas con una voz real.
- Después cambia el rango a 1–100 y deja 10 páginas por pista.
- Tras algunos fragmentos, pulsa «Detener y guardar». La aplicación espera a que termine la operación actual y conserva los clips confirmados.
- Presiona «GENERAR / REANUDAR AUDIO» con la misma fuente, carpeta, voz, formato y demás opciones. No borres la carpeta _progreso.
- El resultado esperado es 10 pistas MP3 con rangos de páginas, siempre que el servicio de voz responda.
- Puedes cambiar «Páginas por pista» a 0 para obtener un único MP3. Cambiar una opción crea un proyecto nuevo: no reutiliza los clips de otra configuración.
- La cantidad de fragmentos depende de la extensión del texto y del motor. No existe un límite artificial de 100 páginas.

## 3. Elección del motor

### Edge TTS (predeterminado para la primera prueba)

- Voces en español, incluyendo opciones chilenas. El botón «Actualizar voces en línea» consulta el catálogo vigente.
- Implementación comunitaria del servicio de síntesis de Microsoft, no una API comercial oficial. Requiere Internet y no promete cuota ilimitada ni disponibilidad permanente.
- **Privacidad:** el texto del rango convertido se envía al servicio externo. No lo uses con documentos privados/confidenciales. El PDF original no se sube como archivo por esta aplicación.
- Si una voz deja de funcionar, actualiza el catálogo y elige otra. Si hay errores de conexión, espera y reanuda; hay hasta tres intentos de generación por fragmento.

Proyecto: https://github.com/rany2/edge-tts

### Kokoro (motor local experimental)

1. Después de INSTALAR.bat, ejecuta **INSTALAR_KOKORO.bat**.
2. Espera a que se descarguen las dependencias, entre ellas PyTorch. La instalación necesita Internet y espacio en disco.
3. Abre la aplicación, selecciona «Kokoro · Local (opcional)», elige Dora, Alex o Santa y genera una muestra. El primer uso descarga el modelo y los pesos de la voz seleccionada desde Hugging Face.
4. Una vez instalado y con cada voz descargada, la síntesis se ejecuta localmente. El modelo no necesita recibir el texto en un servidor. La versión usa CPU para simplificar la instalación y no requiere CUDA.
5. Si la fonetización falla por falta de eSpeak NG, instala la versión Windows de https://github.com/espeak-ng/espeak-ng/releases y prueba otra vez. Compatibilidad Windows y rendimiento neuronal aún requieren validación en tu equipo. Por ahora el motor local se ofrece como experimental, y Edge es la ruta de arranque.

Modelo original: https://huggingface.co/hexgrad/Kokoro-82M
Implementación: https://github.com/hexgrad/kokoro

## 4. Duración y espacio

Un documento de 100 páginas puede producir varias horas de audio. La duración estimada se calcula a 150 palabras/minuto, ajustada por la velocidad de narración; la duración real depende del motor. Ejemplo: 30.000 palabras a 150 palabras/minuto = 200 minutos = aproximadamente 144 MB de MP3 a 96 kbps, más los fragmentos temporales. Un WAV ocupa bastante más. El tiempo de conversión es una métrica distinta y debe medirse en el equipo real.

## 5. Archivos de salida y recuperación

Cada conversión crea una subcarpeta con el nombre del PDF y un hash del documento, configuración y fragmentos. El PDF no se modifica.

- Audio/: pistas terminadas.
- _progreso/: clips MP3 confirmados, para reanudar.
- proyecto.json: metadatos, páginas omitidas y huellas SHA-256 de los clips y pistas.

No borres _progreso hasta que ya no necesites reanudar o regenerar la salida. Cuando termines, puedes borrar la carpeta completa _progreso para liberar espacio, manteniendo Audio. Si vuelves a convertir después de borrarla, el proceso regenerará los clips. No ejecutes simultáneamente dos instancias en un mismo proyecto.

## 6. Limitaciones v0.1

- PDF digital con texto seleccionable. No OCR, interpretación visual de diagramas, generación de podcasts ni resumen automático.
- Las páginas sin texto se notifican y son omitidas solo con confirmación. Un PDF sin texto en el rango se rechaza.
- El orden de lectura de tablas y columnas puede variar según cómo se construyó el PDF; inspecciona la previsualización y prueba audio antes de procesar todo.
- La limpieza opcional elimina solamente líneas de encabezado/pie exactamente repetidas. Está desactivada por defecto para proteger el contenido.
- Se conserva el texto extraído, normalizando espacios y quitando guiones blandos; no se garantiza reproducción tipográfica o verbal exacta de fórmulas y símbolos.
- División por cantidad de páginas, no detección semántica de capítulos.
- La pausa es cooperativa entre fragmentos; no es instantánea. «Detener y guardar» es el control de pausa/cancelación y el reinicio con las mismas opciones reanuda.
- El WAV se genera desde clips MP3 intermedios, no es un audio sin pérdida desde el motor.
- No se distribuye un .exe ni un binario listo para usar.
- No hay modo comercial oficialmente validado. Antes de distribuir, revisar condiciones de los servicios y licencias de las dependencias (incluyendo FFmpeg y las voces).

## 7. Validación y pruebas

Se ejecutaron pruebas automáticas de extracción de 100 páginas, conservación del orden del texto normalizado, procesamiento de 100 fragmentos, pausa tras 3 fragmentos, reanudación de los 97 pendientes, exportación de 10 MP3 reproducibles/decodificables por FFmpeg, reutilización íntegra en una segunda ejecución y exportación de WAV. Las pruebas utilizan una señal de audio sintética (no voces reales). No comprueban la disponibilidad de los motores TTS, no implican una ejecución en Windows ni una revisión visual de la GUI. Consulta test_results.txt para el registro.

Para repetir las pruebas, ejecuta desde una PowerShell en la carpeta extraída:

    .\.venv\Scripts\python.exe -m unittest -v test_core

Para regenerar el PDF sintético opcionalmente instala reportlab en el entorno virtual y ejecuta GEN_PRUEBA.py.

## 8. Estructura del proyecto

- app.py: interfaz gráfica Tkinter/ttk y trabajadores en segundo plano.
- core.py: extracción, normalización, fragmentación, síntesis, recuperación y exportación.
- requirements.txt: dependencias del motor inicial.
- requirements-kokoro.txt: dependencias opcionales.
- INSTALAR.bat / INSTALAR_KOKORO.bat / ABRIR.bat: scripts de arranque.
- Prueba_100_paginas.pdf: documento sintético de carga.
- test_core.py / test_results.txt: pruebas automatizadas y registro.
- GEN_PRUEBA.py: generador del documento de prueba.

Si una prueba falla, captura el mensaje de error completo y el comando que ejecutaste. Evita enviar el contenido de un PDF confidencial.
