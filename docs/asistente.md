# Informe de la corrida con IA

Al terminar una simulación, cada tarjeta muestra el botón **«Generar informe»**. El programa arma un resumen de la corrida
con cifras calculadas por código y hace **una sola llamada** a un modelo de lenguaje, que lo interpreta: resumen, evolución,
momentos críticos, factores, nivel de riesgo y recomendaciones. El informe queda en `informe.json`, dentro de la carpeta de la
corrida, y se incluye en el zip de resultados.

Es **opcional**. Sin clave, sin internet o si el servicio falla, sale un informe plantilla armado por el programa, marcado
«sin IA». Es apoyo a la decisión sobre una simulación con error conocido: no reemplaza el criterio del jefe de operaciones.

## Proveedores

| Opción | Modelo por defecto | Clave | Para cambiar el modelo |
|---|---|---|---|
| Gemini Flash (predeterminado) | `gemini-flash-latest` | `GEMINI_API_KEY` | `ASISTENTE_MODELO_GEMINI` |
| Gemma | `gemma-4-31b-it` | `GEMINI_API_KEY` (la misma) | `ASISTENTE_MODELO_GEMMA` |
| Groq | `openai/gpt-oss-120b` | `GROQ_API_KEY` | `ASISTENTE_MODELO_GROQ` |

El proveedor se elige en la lista que está junto al botón. El predeterminado se cambia con `ASISTENTE_PROVEEDOR`
(`gemini`, `gemma` o `groq`). Los nombres de los modelos se revisaron el 2026-12-09; los proveedores los retiran cada tanto,
y por eso se pueden cambiar sin tocar el código.

## Cómo cargar la clave

Cada persona crea la suya (es gratis): la de Google en Google AI Studio, la de Groq en la consola de Groq. Para una
instalación compartida conviene una cuenta institucional. **No se comparten ni se suben al repositorio.**

Hay dos formas de cargarla; la variable de entorno tiene prioridad:

1. Variable de entorno, antes de arrancar el simulador. En PowerShell: `$env:GEMINI_API_KEY = "..."`.
2. Archivo local `config/asistente.env` (no se versiona), con una línea por valor:

   ```
   GEMINI_API_KEY=...
   GROQ_API_KEY=...
   ```

Si una clave se filtra, se revoca en la consola del proveedor y se crea otra.

## Qué se envía

El resumen de la corrida: motor, evento, hora de inicio, superficie y crecimiento por hora, meteorología, cantidad de
viviendas afectadas y amenazadas, kilómetros de red eléctrica y de caminos alcanzados, cifras del combate y advertencias. No
se envían datos personales, coordenadas ni mapas. En los planes gratuitos el proveedor puede usar lo enviado para mejorar su
servicio: si eso no es aceptable, no cargar la clave (queda la plantilla sin IA) o usar un plan pago.

## Validación

Las cifras que cita el informe se comparan con las del resumen. Las que no aparecen ahí (ni redondeadas) se listan en la
tarjeta como «cifras sin verificar». Es un aviso, no una garantía: conviene contrastar el informe con la tabla y el mapa.
