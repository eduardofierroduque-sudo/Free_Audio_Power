"""Generador de PDF de carga; solo mantenimiento (requiere reportlab)."""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

OUT=Path(__file__).with_name("Prueba_100_paginas.pdf")
styles=getSampleStyleSheet()
items=[]
paragraphs=[
    "Este documento es un material sintético para comprobar la conversión de PDF a audio. No corresponde a un manual de certificación ni aplica como recomendación profesional. La prueba permite observar si cada hoja conserva su orden durante la extracción y la narración.",
    "En un flujo de estudio, una persona puede revisar una lectura, escuchar una explicación y volver a consultar el material escrito. Conviene distinguir las ideas principales de las definiciones y registrar las dudas antes de pasar a una sección nueva.",
    "Para comprobar el proceso, cada página contiene un título y un número identificable. La aplicación deberá mantener la secuencia, dividir los fragmentos en pistas y mostrar el progreso. Al detener y reanudar, no deberían repetirse los fragmentos ya confirmados.",
    "Esta página constituye una unidad de prueba. El archivo original permanece intacto. Las pistas de audio se guardan en una carpeta separada junto con información que permite recuperar una tarea iniciada. Fin de esta sección del documento de prueba.",
]
for i in range(1,101):
    items.append(Paragraph("Free Audio Power - prueba de carga",styles["Title"]))
    items.append(Paragraph(f"Página de prueba número {i} de 100",styles["Heading2"]))
    for t in paragraphs:
        items.extend([Paragraph(t,styles["BodyText"]),Spacer(1,12)])
    items.append(Paragraph(f"Marcador de cierre: página {i}.",styles["BodyText"]))
    if i!=100: items.append(PageBreak())
SimpleDocTemplate(str(OUT),pagesize=A4).build(items)
print(OUT)
