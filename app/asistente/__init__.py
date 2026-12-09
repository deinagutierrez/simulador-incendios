"""Asistente: informe de una corrida terminada, escrito por un modelo de lenguaje a partir de cifras calculadas por código.

    resumen.py   arma el resumen de la corrida (los hechos y los números) con lo que el servidor ya guardó
    llm.py       proveedores intercambiables (Gemini Flash, Gemma, Groq); una sola llamada por informe
    informe.py   instrucciones, lectura y validación de la respuesta, informe plantilla sin IA
    pdf.py       el informe como PDF, que es lo que recibe el usuario

No carga ningún motor ni toca `src/`. Es opcional: sin clave o sin internet, el informe sale de la plantilla.
"""
