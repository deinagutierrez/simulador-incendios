# Decisiones de la Etapa 3

Registro de decisiones del simulador interactivo. Cada entrada: qué se decidió, quién y cuándo, y qué se descartó.
El detalle y la justificación están en `00_plan.md` §8. Una decisión se cambia con una entrada nueva, nunca editando la vieja.

## 2026-11-10 — Aprobación del plan

El usuario aprobó las doce decisiones del plan, con dos correcciones (D-E3-06 y D-E3-09) y dos confirmaciones (repositorio y
datos).

| Código | Decisión | Estado |
|---|---|---|
| D-E3-01 | Motores y configuraciones congeladas: v4.0 `modelo_v3` variante `barreras` (línea principal); v3.1 `modelo_v2` librev2 y `modelo_v1` libre (control). Congelados con `congelado.json`: 244 archivos, sha256 del conjunto `2b32757194d2510bcbc680056f803694be064fc968e35de9c1ab579c10621106` | aprobada |
| D-E3-02 | Programa Python local con interfaz en el navegador; un proceso por motor; servidor solo en `127.0.0.1`. Descartado: HTML único con los motores traducidos a JavaScript | aprobada |
| D-E3-03 | v3.1 con la biblioteca WindNinja completa y velocidad escalar; v4.0 con serie y factor topográfico. No hace falta WindNinja instalado | aprobada |
| D-E3-04 | Pausa en hora en punto; intervenciones solo en pausa; cortafuegos recortados a celdas no afectadas | aprobada |
| D-E3-05 | Sin promedio entre motores; envolvente y aviso de discrepancia (IoU entre huellas menor que 0,5 a las 24 h) | aprobada |
| D-E3-06 | Solo computadoras y navegador de escritorio, **con Windows o con Linux** | aprobada, **corregida por el usuario**: se agrega Linux |
| D-E3-07 | Pronóstico Open-Meteo `ecmwf_ifs025` con `best_match` de respaldo, 16 puntos, 5 días hacia atrás | aprobada |
| D-E3-08 | Índices por Sentinel-2 L2A en AWS sin token como vía principal; compuesto de ventana de 45 días y mensuales de verano; GEE opcional | aprobada |
| D-E3-09 | **No hay v5.0.** La última versión del modelo es la v4.0. Lo nuevo vive en GitHub como `app/`, sin número de versión del modelo. En esta etapa no se abren los eventos no vistos X-49 | aprobada, **corregida por el usuario**: se elimina el nombre "v5.0" |
| D-E3-10 | Repositorio nuevo `deinagutierrez/simulador-incendios`, público, como único lugar de trabajo y distribución, en lugar de Drive y del repositorio viejo `gvcosta/Gemelos_Digitales_Incendios_UNSL`. Datos mínimos dentro, viento partido en cuatro, sin Git LFS | aprobada |
| D-E3-11 | Todos los datos se pueden publicar (confirmado por el usuario): red MT de EDESAL, cuarteles, registros del SNMF, viviendas y caminos. Fuentes y atribuciones en `DATOS.md` | aprobada. **Pendiente: licencia del código** |
| D-E3-12 | Trabajo de dos personas en dos frentes (motores y datos; servidor e interfaz), `main` protegida, revisión cruzada, prerregistros etiquetados en git | aprobada. **Pendiente: usuario de GitHub de la segunda persona y protección de `main`** |

También aprobado: los umbrales propuestos para el prerregistro E-E3-2 (índices por AWS contra GEE).

## Pendientes que solo pueden resolver las personas del proyecto

1. Licencia del código (el repositorio no tiene archivo `LICENSE`).
2. Nombre y correo de git para registrar los cambios, y permiso de escritura en el repositorio.
3. Protección de la rama `main` y revisión obligatoria (ajustes del repositorio, los hace la dueña).
4. Quién toma cada frente y quién escribe y quién evalúa cada prerregistro.
5. Si se traen a este repositorio `reporte_avance.md` y `decisiones.md` de las etapas anteriores.

## 2026-11-11 — Quién evalúa el prerregistro E-E3-1

| Código | Decisión | Estado |
|---|---|---|
| D-E3-13 | La evaluación formal de E-E3-1 la hace el mismo frente que escribió `app/motores/` (el usuario, con Claude), porque la otra persona no puede hacerla. Es una **desviación declarada** de la regla "escribe una persona, evalúa la otra" de D-E3-12, y vale solo para E-E3-1. Lo que la compensa: el criterio es binario y estaba fijado y etiquetado antes de escribir el código (0 celdas distintas); la evaluación es un guion sin pasos manuales (`herramientas/e_e3_1.py`) que cualquiera puede repetir; el resultado se guarda con el cambio de git, el sha256 del congelado y los sha256 de los datos usados. La otra persona puede repetirla cuando pueda, y ese resultado reemplaza a este | decidida por el usuario |
| D-E3-14 | Los tres pares de Las Chacras octubre 2023 se corren con los datos del evento tomados de la copia de trabajo anterior (Drive), copiados a `datos/inputSimulacion/` del clon sin registrarlos en git, porque el paquete de datos históricos todavía no existe. Los archivos se listan con su sha256 en el resultado. Descartado: esperar al paquete, que dejaba la evaluación incompleta | decidida por Claude, **a confirmar por el usuario** |

## 2026-11-11 — Los datos de Las Chacras entran al repositorio

| Código | Decisión | Estado |
|---|---|---|
| D-E3-15 | Los datos del evento Las Chacras octubre 2023 (15 archivos, 21 MB) se registran en el repositorio, en `datos/inputSimulacion/`. **Reemplaza a D-E3-14.** Son los mismos archivos de la evaluación formal de E-E3-1 (mismo sha256 del conjunto, `52d145b3c3df…`), así que cualquiera que clone puede repetir los siete pares. El repositorio pasa de 476 a 497 MB. Es uno de los cinco eventos no vistos (X-49); tenerlo en el repositorio no lo abre de nuevo: E-E3-1 compara el programa contra el motor, sin mirar la cicatriz. El resto de los eventos históricos sigue yendo en el paquete aparte | decidida por el usuario |

## 2026-11-11 — Aprobaciones para empezar la F2

La otra persona del proyecto leyó `F2_pedido_de_aprobacion.md` y lo aprobó completo; lo informó el usuario en la sesión de
trabajo. También aprobó el contrato servidor–motor 1.1.

| Código | Decisión | Estado |
|---|---|---|
| D-E3-16 | Contrato servidor–motor **1.1 aprobado** por las dos personas | aprobada |
| D-E3-17 | **La F2 (servidor) la hace el frente que hizo la F1** (el usuario, con Claude), y también el motor simulado. Cambia el reparto de D-E3-12, que se la daba al frente B. La F2 se revisa al final, con la rama completa | aprobada |
| D-E3-18 | **La rama `f1-procesos-motor` se une a `main` sin revisión previa**, autorizado por la otra persona. La F2 se trabaja en la rama `f2-servidor` | aprobada |
| D-E3-19 | **Alcance y decisiones técnicas de la F2**: los puntos 6 a 23 de `F2_pedido_de_aprobacion.md` (solo servidor y página mínima; datos de un evento con ficha; modo "ambos"; código en `app/servidor/`; avance por canal de una sola vía; `corrida.json` según el contrato 1.1; dos corridas a la vez como máximo; corridas interrumpidas no se retoman; el servidor rechaza pedidos que no vengan de su página; sin bibliotecas nuevas; pruebas con motor simulado y pocas con motores reales; repetición de los siete pares de E-E3-1 por el servidor al cerrar) | aprobada |
| D-E3-20 | **El programa corre el punto de ignición a la celda combustible más cercana al clic antes de pasárselo al motor** (punto 24 del pedido). El contrato pasa a 1.2 | aprobada |
| D-E3-21 | **La F1 se cerró sin "evento generado"** (datos bajados en el momento). Esa parte pasa a la F4, porque depende de la descarga de pronóstico e índices | informada en el pedido de la F2, sin objeción |

Siguen pendientes: protección de `main`, licencia del código, y quién evalúa los prerregistros E-E3-2, E-E3-3 y E-E3-4.

## 2026-11-11 — La F3 (pantalla)

| Código | Decisión | Estado |
|---|---|---|
| D-E3-22 | **La F3 (pantalla) la hace el mismo frente que la F1 y la F2**, por pedido del usuario. Cambia otra vez el reparto de D-E3-12. A diferencia de la F2, no tuvo pedido de aprobación previo: las decisiones de diseño están en `F3_informe.md` §5 y el contrato 1.3 queda **pendiente de aprobación de la otra persona** | decidida por el usuario; diseño a revisar |
| D-E3-23 | **Leaflet 1.9.4 se copia dentro del repositorio** (`app/web/vendor/leaflet/`, licencia BSD de 2 cláusulas) para que la pantalla funcione sin internet. Es la biblioteca que nombra el plan (§2.1) | decidida por Claude, a revisar |

## 2026-11-13 — Aprobaciones para empezar la F4

El usuario aprobó `F4_pedido_de_aprobacion.md` completo, con los cambios del 12/11 (puntos 10b, 11 y 12 dentro de la fase).

| Código | Decisión | Estado |
|---|---|---|
| D-E3-24 | **Alcance y decisiones técnicas de la F4**: puntos 1 a 26 de `F4_pedido_de_aprobacion.md`. Entre ellos: los insumos de una corrida en tiempo real viven en `escenarios/<versión>/eventos/RT-….yaml` y `datos/inputSimulacion/…/RT-…` (punto 13, la decisión que el plan dejó abierta en §2.2); la preparación con código de v3.1 corre en un proceso aparte (14); la vía AWS queda rotulada "en prueba" hasta que E-E3-2 se cumpla (21); verano 2026 al repositorio (17) | aprobada |
| D-E3-25 | **E-E3-2: escribe el usuario (deinagutierrez) y evalúa la otra persona (LisandroV2002)**. Vuelve a la regla de D-E3-12. El prerregistro ya estaba etiquetado desde la F0 (`prerregistro-E-E3-2`, `2e4a4fd`) y su texto no cambió; la etiqueta no se mueve | aprobada |
| D-E3-26 | **Entran en la F4 la carga manual de índices en TIF, Google Earth Engine como alternativa y el modo escenario con valores fijos** (puntos 10b, 11 y 12), porque son necesarios para la implementación final. Suman unos 3 días a los 8 del plan | decidida por el usuario el 2026-11-12 |

## 2026-11-13 — E-E3-2, parte (c): verano de AWS para v4.0

| Código | Decisión | Estado |
|---|---|---|
| D-E3-27 | **Opción A de `F4_informe.md` §5.1.** En la parte (c) de E-E3-2, el lado AWS de v4.0 usa también compuestos de verano hechos por AWS (enero a marzo de 2024, método de SIM), porque el SB40 de la regla 3.3b y el NDVI de verano salen de ellos y no del compuesto de ventana. Sin esto, el cambio de clase SB40 daba 0 % por construcción. Se los da a v4.0 `herramientas/e_e3_2_motor.py`, que ejecuta `app/motores/proceso.py` tal cual con la carpeta de verano adelante en la búsqueda (`eventos.dirs_compuestos`), sin tocar los compuestos del repositorio ni ningún archivo congelado; el guion comprueba en la procedencia del SB40 que cada lado usó los suyos. La comparación de esos compuestos con los de GEE se informa sin entrar en el criterio. Decidida antes de correr la evaluación; detalle en `prerregistros/E-E3-2_aclaracion_c.md` | decidida por el usuario |

## 2026-11-13 — Aprobaciones para empezar la F5

El usuario aprobó `F5_pedido_de_aprobacion.md` completo.

| Código | Decisión | Estado |
|---|---|---|
| D-E3-28 | **Alcance y diseño de la F5**: puntos 1 a 30 del pedido. Entre ellos: la F5 completa (también la pantalla) la hace el frente A (1); el archivo de trazos y horas de E-E3-4 se etiqueta antes del código (3); las corridas empiezan en hora en punto (6); en v3.1 los trazos se codifican con la función real `preparar_barreras_enlaces`, envuelta (7), y las dos variantes arrancan con una matriz de barreras vacía (8); el recorte en v4.0 quita también las intermedias de enlaces diagonales entre celdas afectadas (13); se informa la longitud dibujada y la recortada, y el criterio B de E-E3-4 usa la recortada (14); "más horas" en caliente no se ofrece (15); bitácora encadenada con hash (17) y reproducción hecha por el proceso motor (19); contrato 1.5 (22) | aprobada |
| D-E3-29 | **Corrección del plan §2.3** (punto 9): la variante librev2 de v3.1 es `modelo_v2` con las barreras de caminos **apagadas** (`evaluar_v2.py`), como se validó y como la corre el simulador desde la F1. El plan decía "barreras de caminos activas". No cambia ningún resultado | aprobada |

## 2026-11-14 — Aprobaciones para empezar la F6

El usuario aprobó `F6_pedido_de_aprobacion.md` completo, incluidas las tres decisiones pendientes de la F5.

| Código | Decisión | Estado |
|---|---|---|
| D-E3-30 | **Alcance de la F6**: puntos 1 a 19 del pedido. Entre ellos: E-E3-3 lo escribe deinagutierrez y lo evalúa LisandroV2002 (2); la integración continua corre en todas las ramas (4); arreglos de Windows (5); sha256 de los rásteres de E-E3-1 y comparación entre computadoras sin tolerancia (6); la meta de v4.0 con 30.000 ha de E-E3-3 se informa como no evaluable con su diseño y se agrega aparte, rotulada "fuera del prerregistro", la corrida de Las Chacras v4.0 libre de 141 h (8); modo histórico con las métricas de v3.1 en un proceso aparte (10), ignición recomendada de la ficha de v3.1 (11), solo los 2 eventos con datos en el clon (12) y cifras de referencia versionadas con prueba lenta para las filas de v3.1 (14); correcciones del plan §6.1 y §6.4 (15, 18); informe `01_verificacion.md` (19) | aprobada |
| D-E3-31 | **Decisiones pendientes de la F5**: un cortafuego dibujado antes de iniciar que resulta rechazado corta la corrida con error antes de simular (20); el viento manual de v4.0 con la biblioteca WindNinja se sigue aceptando, solo se rechaza con un campo de viento externo (21); el zip de exportación incluye los archivos para la corrida offline (22) | aprobada |

## 2026-11-16 — E-E3-2 no se cumple: revisión única de la máscara de nubes

| Código | Decisión | Estado |
|---|---|---|
| D-E3-32 | **E-E3-2 no se cumplió en la primera evaluación** (v4.0: 11,9 % de celdas cambian de clase; IoU a 48 h 0,895). Se usa la revisión única que prevé el prerregistro ("Si no se cumple"): se revisa la **máscara de nubes** y se repite la evaluación una sola vez; la escala no se toca. La revisión está en `prerregistros/E-E3-2_revision_mascara.md`, registrada antes de cambiar el código: no se descartan teselas por porcentaje de nubes, se descartan además las clases SCL 2 y 7, y se agrega un margen de 100 m alrededor de nubes y sombras. **Desvío**: la revisión la escribe y la vuelve a evaluar la misma persona (LisandroV2002), sin la otra persona; se compensa como en D-E3-13 (criterio binario etiquetado antes, revisión escrita antes de medir, guion sin pasos manuales). Si la segunda evaluación no se cumple, GEE pasa a ser obligatorio para los índices | decidida por LisandroV2002 el 2026-11-16; **falta que la otra persona la conozca** |
| D-E3-33 | **Segunda evaluación de E-E3-2 (máscara 1.1, commit `6acb38f`): no se cumple** (v4.0: 12,1 % de celdas cambian de clase; IoU a 48 h 0,910; v3.1 librev2 cumple). No es una decisión nueva sino la consecuencia que fija el prerregistro: **GEE pasa a ser obligatorio para los índices** y se declara en la guía de uso. La vía AWS sigue "en prueba" | consecuencia del prerregistro, anotada por LisandroV2002 el 2026-11-16; **pendiente**: compuestos mensuales de verano por Earth Engine, rehacer el verano 2026, y decidir entre las dos personas si AWS se habilita solo para v3.1 |
| D-E3-34 | **El verano 2026 de v4.0 se rehace por Google Earth Engine** y reemplaza en el repositorio al hecho por AWS (`NDVI_NDMI_2026_01` a `_03`), con `herramientas/verano_gee.py`, que ejecuta sin modificar el programa congelado `indices_mensuales_banco.py` de v4.0. Comprobación previa: regenerados enero, febrero y marzo de 2024 con la cuenta de quien lo corre, salen idénticos celda a celda a los del repositorio. **Un verano posterior puede llegar a hacerse solo con AWS** (si no hay cuenta de GEE): se permite, y el simulador lo detecta por la procedencia de cada compuesto y lo avisa como "en prueba" al armar el evento. Es un matiz respecto de "GEE obligatorio" del prerregistro: AWS queda como respaldo rotulado, no como vía verificada | decidida por LisandroV2002 el 2026-11-16; **falta que la otra persona la conozca** |

## 2026-11-17 — v3.1: los cortafuegos dibujados usan el cruce por umbral

| Código | Decisión | Estado |
|---|---|---|
| D-E3-35 | **En las dos variantes de v3.1 que corre el simulador (`libre` y `libre_v2`), el cruce de barreras pasa al modo `umbral` del propio modelo: el fuego cruza un cortafuego solo si la llama es más larga que el ancho de la línea (L/W > 1).** Motivo (dato, corridas del usuario del 2026-11-17 sobre Las Lagunas 2024): con la regla por defecto (logística con β = 4 y λ = 1) cada enlace deja pasar el fuego 1,8 % de las veces por hora aunque no haya llama, y se vuelve a sortear cada hora; una línea de 10 m × 991 m se cruzó a la media hora de llegar el fuego (13 cruces en 684 intentos, 1,9 %) y una de 25 m × 919 m a la hora (16 en 997, 1,6 %): el ancho no cambiaba nada. Es el piso que v4.0 nombra y corrige con `normalizar`; v3.1 no tiene esa opción. **Cómo**: `app/motores/motor_v31.py` agrega `parche: {barreras: {cruce: {modo: umbral}}}` a la definición, por el camino que `correr_escenario.py` ya ofrece; ningún archivo de `src/v3.1` cambia y `congelado.json` sigue intacto. No se aplica si la definición trae otra variante, fuerza `barreras`, cambia de `modelo` o ya elige un modo de cruce. **Lo que no cambia**: sin cortafuegos el resultado es idéntico (las dos variantes no tienen barreras de caminos, D-E3-29); la identidad con la corrida offline (E-E3-1) sigue dando 0 celdas distintas en las pruebas. **Lo que cambia**: con cortafuegos, v3.1 da otra huella que antes; la evaluación formal de E-E3-4 (2026-11-16, commit `d4118d8`) vale para la regla anterior. Se repitió el mismo guion sobre el commit `54a0bdd`: se cumple (15 pares, A con 0 celdas distintas y la misma cadena, B con IoU 1,0); queda en `prerregistros/E-E3-4_repeticion_cruce_umbral.md`. **Desvío declarado**: la repetición la corrió quien hizo el cambio. **Límite que hay que decir en la guía y en la pantalla**: con esta regla, en v3.1 un cortafuego pasa a ser casi una pared. En las corridas del usuario frenó todo también con 6 m y con 3 m, y en las cinco corridas de E-E3-4 (un incendio de más de 30.000 ha) no hubo ningún cruce en decenas de miles de intentos, con líneas de 6, 10 y 25 m: las llamas de v3.1 no llegan a esos largos, y v3.1 no simula pavesas. En v3.1 el fuego solo pasa rodeando la línea. Para evaluar si una línea aguanta sirve v4.0, que tiene pavesas y cruzó la línea de 10 m del usuario a la hora 8. **Descartado**: subir β (sigue habiendo fuga, porque el sorteo se repite por enlace y por hora: con β = 8 se esperan todavía varios cruces en 48 h) y bajar λ (sería calibrar sin datos de cortafuegos reales) | decidida por el usuario (LisandroV2002) el 2026-11-17, que pidió que v3.1 respete más los cortafuegos; el modo `umbral` lo propuso Claude; **falta que la otra persona la conozca** |

## 2026-11-24 — Combate del fuego (F8)

| Código | Decisión | Estado |
|---|---|---|
| D-E3-36 | **El simulador suma el combate del fuego como dos mitigaciones nuevas: bomberos en tierra y medios aéreos, con un método común a los dos motores.** Cambia la decisión D42 del plan (§1.2: "sin combate"). **Qué**: (1) dotaciones de bomberos que construyen línea (20 m/h por persona, ataque directo hasta 1.700 kW/m, táctica de ancla y flancos, escapes por encima de 3.500 kW/m con probabilidad 0,5 por hora), despachadas antes de iniciar o en pausa, con la llegada estimada desde los cuarteles por la red vial; (2) descargas aéreas de avión hidrante o helicóptero marcadas en el mapa en pausa: una franja que frena el fuego que toca (hasta 3.500 kW/m) y no deja entrar al que llega, con agua (dura una hora y vence) o retardante (no vence), solo de día y con tope por hora. **Cómo**: el pedido fue que el combate sea igual en los dos motores, "el mismo método y todo". Por eso no se usa la contención propia de ninguno (v3.1 trabaja por hora, v4.0 por paso, y en las dos lo aéreo solo sube un umbral que no cambia nada, docs/v4.0/13 §7): el método está en `app/motores/combate.py`, que no importa ningún motor, y cada motor aporta por un adaptador solo su fuego (qué arde, con qué intensidad, cómo se frena y cómo se reaviva una celda). Ningún archivo de `src/` cambia y `congelado.json` sigue intacto. **Lo que no cambia**: sin intervenciones de combate el resultado es idéntico (el adaptador prepara el motor recién con la primera) y la identidad con la corrida offline (E-E3-1) sigue dando 0 celdas distintas en las pruebas. **Lo que se resigna**: el combate no tiene corrida offline equivalente (comparación B de E-E3-4), porque el motor offline no conoce el método; su garantía es la reproducción desde la bitácora (comparación A: misma cadena y 0 celdas distintas en la huella y en la línea, probado con los dos motores). Una sola cadencia, una vez por hora simulada, que es la única que los dos motores permiten por igual sin tocarlos: por eso el agua dura una hora entera y la línea de cada hora se coloca al cumplirse. **Límite que hay que decir en la guía y en la pantalla**: todos los parámetros son supuestos de docs/v4.0/10 y 13, sin calibrar para esta herramienta; sirve para comparar alternativas, no para planificar un operativo. Es normal que los dos motores no combatan en el mismo lugar: el fuego de cada uno es distinto. Diseño, parámetros y límites en `F8_combate.md`; contrato 1.6. **Etapas**: 1 (dotaciones) y 2 (descargas) hechas. La 3 (táctica dibujada: línea de ataque de cada dotación y línea de descargas) **no se hace**: el usuario probó las dos primeras el 2026-11-24, las dio por buenas y decidió dejar la fase ahí. **Desvíos declarados**: no hubo pedido de aprobación previo ni prerregistro de una evaluación; no se etiquetó nada | decidida por el usuario (LisandroV2002) el 2026-11-24 (opción B de las tres propuestas, para los dos motores y con el mismo método); el módulo común lo propuso Claude; **falta que la otra persona la conozca y apruebe el contrato 1.6** |

## 2026-12-09 — Informe de la corrida con un modelo de lenguaje (F9)

| Código | Decisión | Estado |
|---|---|---|
| D-E3-37 | **El simulador suma un informe de la corrida escrito por un modelo de lenguaje, opcional y a pedido.** **Qué**: al terminar una corrida, el botón «Generar informe» hace **una sola llamada** a un servicio externo (no una por hora) con un resumen calculado por código (`app/asistente/resumen.py`: superficie y crecimiento por hora, meteorología, exposición, combate, intervenciones y advertencias); el modelo solo interpreta. Proveedores intercambiables: **Gemini Flash por defecto**, Gemma y Groq, todos con plan gratuito; el modelo de cada uno se cambia por variable de entorno. Si el elegido falla (saturado, demorado, sin cuota o sin clave) se prueban solos los otros dos (Gemini Flash → Gemma → Groq) y el informe aclara cuál lo escribió. **Resguardos**: las cifras que cita el informe se comparan con las del resumen y las que no están se avisan en pantalla; sin clave, sin internet o con una respuesta inservible sale un **informe plantilla sin IA**, armado por código; cada informe lleva la leyenda de apoyo a la decisión; las claves van por variable de entorno o `config/asistente.env` (no se versiona) y el servidor nunca las devuelve. **Qué sale de la máquina**: el resumen de la corrida, que incluye cantidades de viviendas y kilómetros de red eléctrica y caminos alcanzados, sin datos personales ni coordenadas; en los planes gratuitos el proveedor puede usar lo enviado para mejorar su servicio. **Sin cambio de contrato con el motor**: el informe se pide por `POST /api/corridas/<id>/informe` (servidor), queda en `informe.json`, se entrega al usuario como PDF (`GET /api/corridas/<id>/informe.pdf`, armado con matplotlib, sin bibliotecas nuevas; no se muestra dentro de la pantalla) y entra en el zip de exportación; `src/` no se toca. **Pendiente**: probar con claves reales, revisión del catálogo de recomendaciones por bomberos y decidir si el uso operativo admite un plan gratuito. Guía: `docs/asistente.md` | propuesta por LisandroV2002 el 2026-12-09 (rama `asistente`); **pendiente de aprobación de la otra persona** |
