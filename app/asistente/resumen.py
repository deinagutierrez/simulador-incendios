"""Resumen de una corrida terminada: los hechos y las cifras que va a interpretar el modelo de lenguaje.

Todo sale de lo que el servidor ya tiene (los avisos `hora` y `combate`, `corrida.json` y la bitácora). Los números los
calcula este código; el modelo solo los lee. El mismo resumen sirve para validar las cifras del informe y para la plantilla.
"""
from __future__ import annotations

METEO = ("temp_c", "hr_pct", "viento_kmh", "viento_dir_texto", "precip_mm_h")
EXPOSICION = ("viviendas_afectadas", "viviendas_amenazadas", "tendido_km_quemado", "caminos_km_afectados")
COMBATE_HORA = ("linea_m_hora", "bomberos", "escapes_hora", "brechas_hora", "vencidas_hora", "linea_en_pie_m", "descargas")
COMBATE_TOTAL = ("linea_m", "escapes", "brechas", "vencidas", "consolidadas")
FORMATO = "incendios_sl.resumen_corrida/1.0"


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _redondo(v, d: int = 2):
    return round(float(v), d) if _num(v) is not None else None


def _horas(eventos: list[dict]) -> list[dict]:
    """Una fila por hora simulada, con el crecimiento contra la hora anterior. Si una hora se avisó dos veces, vale la última."""
    por_h: dict[int, dict] = {}
    for e in eventos:
        if e.get("aviso") == "hora" and _num(e.get("h")) is not None:
            por_h[int(e["h"])] = e
    filas, anterior = [], None
    for h in sorted(por_h):
        e = por_h[h]
        fila = {"h": h, "ha": _redondo(e.get("ha")), "activas": e.get("activas")}
        if fila["ha"] is not None:
            fila["crecimiento_ha"] = _redondo(fila["ha"] - anterior) if anterior is not None else 0.0
            anterior = fila["ha"]
        meteo, expo = e.get("meteo") or {}, e.get("exposicion") or {}
        fila |= {k: meteo[k] for k in METEO if meteo.get(k) is not None}
        # humedad del combustible muerto u otros datos de la hora que informe el motor
        fila |= {k: v for k, v in meteo.items() if k not in fila and k not in ("viento_dir_deg",) and _num(v) is not None}
        fila |= {k: expo[k] for k in EXPOSICION if expo.get(k) is not None}
        filas.append(fila)
    return filas


def _destacados(filas: list[dict]) -> dict:
    """Los momentos que conviene mirar, ya calculados: mayor crecimiento, viento más fuerte, humedad más baja."""
    d = {}

    def tope(campo: str, mayor: bool = True):
        con = [f for f in filas if _num(f.get(campo)) is not None]
        return (max if mayor else min)(con, key=lambda f: f[campo]) if con else None

    if (f := tope("crecimiento_ha")) and f["crecimiento_ha"] > 0:
        d["mayor_crecimiento"] = {"h": f["h"], "crecimiento_ha": f["crecimiento_ha"]}
    if f := tope("viento_kmh"):
        d["viento_maximo"] = {"h": f["h"], "viento_kmh": f["viento_kmh"], "viento_dir_texto": f.get("viento_dir_texto")}
    if f := tope("hr_pct", mayor=False):
        d["humedad_minima"] = {"h": f["h"], "hr_pct": f["hr_pct"]}
    if f := tope("temp_c"):
        d["temperatura_maxima"] = {"h": f["h"], "temp_c": f["temp_c"]}
    for campo in ("viviendas_afectadas", "viviendas_amenazadas"):
        primera = next((f for f in filas if (_num(f.get(campo)) or 0) > 0), None)
        if primera:
            d[f"primera_hora_con_{campo}"] = primera["h"]
    return d


def _combate(eventos: list[dict], resultados: dict) -> dict | None:
    pasos = [e for e in eventos if e.get("aviso") == "combate"]
    total = (resultados or {}).get("combate") or {}
    if not pasos and not total:
        return None
    c = {"advertencia": "El combate usa un método sin calibrar: sus cifras son orientativas.",
         "horas": [{"h": e.get("h")} | {k: e[k] for k in COMBATE_HORA if e.get(k) is not None} for e in pasos]}
    c |= {k: total[k] for k in COMBATE_TOTAL if _num(total.get(k)) is not None}
    if isinstance(total.get("dotaciones"), list):
        c["dotaciones_despachadas"] = len(total["dotaciones"])
    if isinstance(total.get("descargas"), list):
        c["descargas_aereas"] = len(total["descargas"])
    return c


def _intervenciones(bitacora: list[dict]) -> list[dict]:
    out = []
    for e in bitacora or []:
        tipo = e.get("tipo")
        if tipo in ("cortafuego", "viento_manual", "dotacion", "descarga"):
            fila = {"tipo": tipo}
            if _num(e.get("t_sim_min")) is not None:
                fila["h"] = _redondo(e["t_sim_min"] / 60.0, 1)
            out.append(fila)
    return out


def armar(motor: str, estado: str, eventos: list[dict], corrida: dict | None, bitacora: list[dict] | None = None,
          pedido: dict | None = None) -> dict:
    """El resumen de la corrida. `corrida` es `corrida.json` (puede faltar); `eventos`, los avisos que guardó el servidor."""
    corrida, pedido = corrida or {}, pedido or {}
    resultados = corrida.get("resultados") or {}
    configuracion = corrida.get("configuracion") or {}
    definicion = (corrida.get("base") or {}).get("definicion") or {}
    filas = _horas(eventos)
    final = next((e for e in reversed(eventos) if e.get("aviso") == "final"), {})
    ultima = filas[-1] if filas else {}
    r = {"formato": FORMATO, "motor": motor, "estado": estado,
         "evento": pedido.get("evento") or definicion.get("evento"),
         "t_inicio_utc": configuracion.get("t_inicio_utc") or pedido.get("t_inicio_utc"),
         "horas_pedidas": pedido.get("horas") or configuracion.get("horas") or definicion.get("horas"),
         "horas_simuladas": ultima.get("h"),
         "superficie_final_ha": _redondo(resultados.get("ha_final", final.get("ha", ultima.get("ha")))),
         "motivo_fin": resultados.get("motivo_fin_texto") or final.get("texto"),
         "focos_de_ignicion": len(configuracion.get("ignicion") or pedido.get("ignicion") or []) or None,
         "cortafuegos_iniciales": len(configuracion.get("cortafuegos") or []) or None,
         "horas": filas, "destacados": _destacados(filas),
         "combate": _combate(eventos, resultados),
         "intervenciones": _intervenciones(bitacora if bitacora is not None else corrida.get("bitacora")),
         "advertencias": list(corrida.get("advertencias") or [])}
    if estado != "terminada":
        r["advertencias"].append(f"La corrida no terminó de forma normal (estado: {estado}); el informe cubre lo simulado.")
    if motor.startswith("v3.1") and not any("viviendas_afectadas" in f for f in filas):
        r["advertencias"].append("Esta corrida no informa viviendas, red eléctrica ni caminos alcanzados.")
    return {k: v for k, v in r.items() if v not in (None, [], {})}


def numeros(resumen) -> list[float]:
    """Todas las cifras del resumen, para comprobar que las que cita el informe existan."""
    out: list[float] = []

    def andar(x):
        if isinstance(x, dict):
            for v in x.values():
                andar(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                andar(v)
        elif _num(x) is not None:
            out.append(float(x))

    andar(resumen)
    for f in resumen.get("horas") or []:          # la superficie también se suele decir en km²
        if _num(f.get("ha")) is not None:
            out.append(f["ha"] / 100.0)
    return out
