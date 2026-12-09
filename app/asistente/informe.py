"""Informe de una corrida terminada: una sola llamada al modelo de lenguaje, validada, o la plantilla sin IA.

`generar(resumen, proveedor)` devuelve siempre un informe: si el modelo no está disponible o contesta algo que no se puede
usar, sale el de la plantilla (armado por código con el mismo resumen) y se anota el motivo. Las cifras que cita el modelo se
comparan con las del resumen; las que no aparecen ahí se listan en `cifras_no_verificadas` para que la pantalla las avise.
Si el proveedor elegido falla (saturado, sin clave, sin cuota o con una respuesta inservible), se prueban los otros dos en el
orden de `llm.RESPALDO` (Gemini Flash → Gemma → Groq) antes de caer a la plantilla, y el informe lo dice en `nota_proveedor`.
"""
from __future__ import annotations

import datetime as dt
import json
import re

from . import llm
from . import resumen as mod_resumen

FORMATO = "incendios_sl.informe/1.0"
ARCHIVO = "informe.json"
ARCHIVO_PDF = "informe.pdf"
NIVELES = ("bajo", "moderado", "alto", "extremo")
LEYENDA = ("Apoyo a la decisión sobre una simulación con error conocido (coincidencia con incendios reales de 0,36 a 0,48 "
           "de IoU). No reemplaza el criterio del jefe de operaciones ni la observación en el terreno.")
TEXTOS = ("resumen", "evolucion")
LISTAS = ("momentos_criticos", "factores", "recomendaciones", "dudas")

SISTEMA = """Sos un asistente técnico que redacta el informe final de una simulación de incendio forestal en la provincia \
de San Luis, Argentina, para personal de bomberos y de Defensa Civil. Escribís en español rioplatense, claro y sobrio.

Recibís un resumen en JSON con cifras calculadas por el simulador. Reglas:
- Usá solo las cifras del resumen. No inventes números, lugares, nombres ni horarios. Si un dato falta, decilo en "dudas".
- Citá las cifras tal como están (podés redondear) y decí a qué hora simulada corresponden ("hora 5").
- Es una simulación, no un incendio observado: hablá de lo que "la simulación muestra" o "estima".
- Las recomendaciones son sugerencias de apoyo, nunca órdenes ("se sugiere", "convendría"). La seguridad del personal va primero.
- Tené en cuenta las "advertencias" del resumen (por ejemplo "EJEMPLO" o combate sin calibrar) y mencioná las que afecten la lectura.
- Si hubo combate o intervenciones, comentá su efecto solo en lo que muestran las cifras.

Glosario del resumen: "ha" superficie quemada acumulada en hectáreas; "crecimiento_ha" lo que creció en esa hora; "activas" \
celdas con fuego activo; "hr_pct" humedad relativa; "viento_dir_texto" de dónde viene el viento; "viviendas_amenazadas" a \
menos de 100 m del fuego activo; "tendido_km_quemado" kilómetros de red eléctrica dentro del área quemada; "linea_m" metros de \
línea de combate construida; "escapes" veces que el fuego superó la línea.

Respondé únicamente con un objeto JSON, sin texto antes ni después, con estas claves:
{"resumen": "2 a 4 oraciones: qué pasó en la simulación y por qué",
 "evolucion": "un párrafo con la evolución en el tiempo, con horas y cifras",
 "momentos_criticos": ["hora N: qué pasó", "..."],
 "factores": ["factor que explica el comportamiento, con su cifra", "..."],
 "nivel_riesgo": "bajo" | "moderado" | "alto" | "extremo",
 "recomendaciones": ["medida concreta y breve", "..."],
 "dudas": ["dato faltante o limitación que conviene tener presente", "..."]}"""


def _ahora() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def mensaje(resumen: dict) -> str:
    return "Resumen de la corrida (JSON):\n" + json.dumps(resumen, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------------- lectura de la respuesta
def leer(texto: str) -> dict:
    """El objeto JSON de la respuesta, aunque venga envuelto en un bloque de código o con texto alrededor. Deja solo las
    claves conocidas, con su tipo. Levanta ValueError si no hay un informe utilizable."""
    i, j = texto.find("{"), texto.rfind("}")
    if i < 0 or j <= i:
        raise ValueError("la respuesta no trae un objeto JSON")
    try:
        crudo = json.loads(texto[i:j + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"la respuesta no es JSON válido ({e.msg})")
    if not isinstance(crudo, dict):
        raise ValueError("la respuesta no es un objeto JSON")
    out: dict = {}
    for k in TEXTOS:
        out[k] = crudo[k].strip() if isinstance(crudo.get(k), str) else ""
    for k in LISTAS:
        v = crudo.get(k)
        v = [v] if isinstance(v, str) else v if isinstance(v, list) else []
        out[k] = [str(x).strip() for x in v if isinstance(x, (str, int, float)) and str(x).strip()][:12]
    nivel = str(crudo.get("nivel_riesgo") or "").strip().lower()
    out["nivel_riesgo"] = nivel if nivel in NIVELES else None
    if not out["resumen"] or not out["recomendaciones"]:
        raise ValueError("la respuesta no trae el resumen o las recomendaciones")
    return out


# ---------------------------------------------------------------------- validación de cifras
_CIFRA = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*(?![\w])")


def _valores(cifra: str) -> list[float]:
    """Los valores que puede querer decir una cifra escrita ("1.234,5", "12,5", "12.5", "1.234")."""
    puntos, comas = cifra.count("."), cifra.count(",")
    candidatos = set()
    if puntos and comas:
        decimal = "," if cifra.rfind(",") > cifra.rfind(".") else "."
        miles = "." if decimal == "," else ","
        candidatos.add(cifra.replace(miles, "").replace(decimal, "."))
    elif puntos + comas == 1:
        sep = "." if puntos else ","
        candidatos.add(cifra.replace(sep, "."))
        if len(cifra.split(sep)[1]) == 3:
            candidatos.add(cifra.replace(sep, ""))        # separador de miles
    elif puntos + comas > 1:
        candidatos.add(cifra.replace(".", "").replace(",", ""))
    else:
        candidatos.add(cifra)
    out = []
    for c in candidatos:
        try:
            out.append(float(c))
        except ValueError:
            pass
    return out


def _coincide(valor: float, conocidos: list[float]) -> bool:
    for c in conocidos:
        if any(abs(round(c, d) - valor) < 1e-9 for d in (0, 1, 2)) or abs(c - valor) <= 0.05:
            return True
        if abs(c) >= 100 and abs(c - valor) <= 0.01 * abs(c):          # "unas 1.250 ha" por 1.247,6
            return True
    return False


def cifras_no_verificadas(informe: dict, resumen: dict) -> list[str]:
    """Las cifras que el informe cita y no están en el resumen (ni redondeadas). Se avisan; no se borran."""
    conocidos = mod_resumen.numeros(resumen)
    conocidos += [float(n) for n in re.findall(r"\d+", str(resumen.get("t_inicio_utc") or ""))]   # fecha y hora de inicio
    conocidos += [100.0, 0.0]                                 # el margen de 100 m del glosario
    for a, b in zip(resumen.get("horas") or [], (resumen.get("horas") or [])[1:]):
        conocidos.append(float(b["h"] - a["h"]))
    hs = [f["h"] for f in resumen.get("horas") or []]
    conocidos += [float(b - a) for a in hs for b in hs if b > a][:5000]     # duraciones ("durante 6 horas")
    textos = [informe.get(k) or "" for k in TEXTOS] + [x for k in LISTAS for x in informe.get(k) or []]
    faltan: list[str] = []
    for t in textos:
        for cifra in _CIFRA.findall(t):
            if not any(_coincide(v, conocidos) for v in _valores(cifra)) and cifra not in faltan:
                faltan.append(cifra)
    return faltan


# ---------------------------------------------------------------------- plantilla sin IA
def _n(v, d: int = 1) -> str:
    if v is None:
        return "—"
    s = f"{float(v):,.{d}f}" if float(v) != int(float(v)) else f"{int(float(v)):,}"
    return s.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def plantilla(resumen: dict) -> dict:
    """El informe armado por código, sin modelo de lenguaje: las mismas secciones, solo con los hechos del resumen."""
    filas, d = resumen.get("horas") or [], resumen.get("destacados") or {}
    ha, horas = resumen.get("superficie_final_ha"), resumen.get("horas_simuladas")
    base = f"La simulación con el motor {resumen.get('motor')} cubrió {_n(horas, 0)} horas"
    base += f" y estima {_n(ha)} ha quemadas al final." if ha is not None else "."
    if resumen.get("motivo_fin"):
        base += f" Motivo de fin: {str(resumen['motivo_fin']).rstrip('. ')}."
    cada = max(1, len(filas) // 8)
    hitos = [f for i, f in enumerate(filas) if i % cada == 0 or i == len(filas) - 1]
    evolucion = "; ".join(f"hora {f['h']}: {_n(f.get('ha'))} ha" for f in hitos if f.get("ha") is not None)
    momentos, factores = [], []
    if m := d.get("mayor_crecimiento"):
        momentos.append(f"hora {m['h']}: mayor crecimiento, {_n(m['crecimiento_ha'])} ha en una hora")
    for campo, texto in (("viviendas_amenazadas", "primeras viviendas amenazadas"), ("viviendas_afectadas", "primeras viviendas afectadas")):
        if (h := d.get(f"primera_hora_con_{campo}")) is not None:
            momentos.append(f"hora {h}: {texto}")
    if m := d.get("viento_maximo"):
        factores.append(f"viento máximo de {_n(m['viento_kmh'], 0)} km/h del {m.get('viento_dir_texto') or '—'} en la hora {m['h']}")
    if m := d.get("humedad_minima"):
        factores.append(f"humedad relativa mínima de {_n(m['hr_pct'], 0)} % en la hora {m['h']}")
    if m := d.get("temperatura_maxima"):
        factores.append(f"temperatura máxima de {_n(m['temp_c'], 0)} °C en la hora {m['h']}")
    ultima = filas[-1] if filas else {}
    if ultima.get("viviendas_afectadas") is not None:
        factores.append(f"al final: {_n(ultima['viviendas_afectadas'], 0)} viviendas afectadas y "
                        f"{_n(ultima.get('viviendas_amenazadas'), 0)} amenazadas; {_n(ultima.get('tendido_km_quemado'))} km de red "
                        f"eléctrica y {_n(ultima.get('caminos_km_afectados'))} km de caminos alcanzados")
    if c := resumen.get("combate"):
        if c.get("linea_m") is not None:
            factores.append(f"combate: {_n(c['linea_m'], 0)} m de línea construida y {_n(c.get('escapes', 0), 0)} escapes")
    return {"resumen": base, "evolucion": evolucion and f"Superficie acumulada: {evolucion}.",
            "momentos_criticos": momentos, "factores": factores, "nivel_riesgo": None,
            "recomendaciones": ["Este informe se armó sin modelo de lenguaje: muestra las cifras de la simulación, sin "
                                "interpretación ni recomendaciones. Revisá el mapa y la evolución hora por hora."],
            "dudas": list(resumen.get("advertencias") or [])}


# ---------------------------------------------------------------------- informe
def generar(resumen: dict, proveedor: str | None = None, pedir=None) -> dict:
    """El informe de la corrida. `pedir(proveedor, sistema, usuario) -> texto` se cambia en las pruebas."""
    proveedor = proveedor or llm.predeterminado()
    pedir = pedir or llm.pedir
    salida = {"formato": FORMATO, "generado_utc": _ahora(), "leyenda": LEYENDA,
              "advertencias": list(resumen.get("advertencias") or []),
              # lo que el PDF muestra de la corrida: la ficha y la serie de superficie del gráfico
              "datos": {k: resumen.get(k) for k in ("motor", "evento", "t_inicio_utc", "horas_simuladas", "superficie_final_ha")}
                       | {"serie": [[f["h"], f.get("ha")] for f in resumen.get("horas") or []]}}
    pedido, cuerpo, fallas = proveedor, None, []
    nombre_de = lambda p: llm.PROVEEDORES.get(p, {}).get("nombre", p)
    # el elegido y, si falla, los otros dos: la plantilla sin IA queda para cuando no responde ninguno
    for proveedor in (pedido, *llm.RESPALDO.get(pedido, ())):
        try:
            cuerpo = leer(pedir(proveedor, SISTEMA, mensaje(resumen)))
            break
        except (llm.ErrorLLM, ValueError) as e:
            fallas.append((proveedor, str(e)))
    if cuerpo is None:
        motivo = fallas[0][1] if len(fallas) == 1 else "No respondió ningún modelo. " + " · ".join(f"{nombre_de(p)}: {m}" for p, m in fallas)
        return salida | {"generado_utc": _ahora(), "con_ia": False, "proveedor": None, "proveedor_pedido": pedido,
                         "modelo": None, "motivo_sin_ia": motivo, "informe": plantilla(resumen), "cifras_no_verificadas": []}
    nota = None
    if fallas:
        nota = (f"No se pudo usar {' ni '.join(nombre_de(p) for p, _ in fallas)}; lo escribió el modelo de respaldo, "
                f"{nombre_de(proveedor)}.")
    nombre = nombre_de(proveedor)
    return salida | {"generado_utc": _ahora(), "con_ia": True, "proveedor_pedido": pedido, "nota_proveedor": nota, "proveedor": proveedor, "proveedor_nombre": nombre,
                     "modelo": llm.modelo(proveedor) if proveedor in llm.PROVEEDORES else None, "motivo_sin_ia": None,
                     "informe": cuerpo, "cifras_no_verificadas": cifras_no_verificadas(cuerpo, resumen)}
