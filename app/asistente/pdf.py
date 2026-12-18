"""El informe de la corrida como PDF (A4), armado con matplotlib, que ya es parte del entorno: sin bibliotecas nuevas.

`construir(informe)` recibe el contenido de `informe.json` y devuelve los bytes del PDF: encabezado con los datos de la
corrida, quién lo escribió (el modelo o la plantilla sin IA), el texto por secciones, el gráfico de superficie contra tiempo
y los avisos (cifras sin verificar, advertencias de la corrida, leyenda de apoyo a la decisión).
"""
from __future__ import annotations

import datetime as dt
import io
import textwrap

ANCHO, ALTO = 595.0, 842.0                # A4 en puntos
MARGEN, PIE = 62.0, 64.0
UTIL = ANCHO - 2 * MARGEN
HUSO_H = -3                               # hora argentina, como la pantalla
TINTA, SUAVE, ACENTO, ALERTA = "#1c1b19", "#5f5d57", "#b5431f", "#8a5a00"
RIESGOS = {"bajo": "#2e7d32", "moderado": "#b26a00", "alto": "#c62828", "extremo": "#4a148c"}


def _n(v, d: int = 1) -> str:
    if v is None:
        return "—"
    s = f"{float(v):,.{d}f}"
    return s.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _local(utc: str | None) -> str:
    try:
        t = dt.datetime.strptime(str(utc).replace("+00:00", "Z"), "%Y-%m-%dT%H:%M:%SZ") + dt.timedelta(hours=HUSO_H)
        return t.strftime("%d/%m/%Y %H:%M")
    except (ValueError, TypeError):
        return "—"


class _Documento:
    def __init__(self, pie: str):
        from matplotlib.backends.backend_pdf import PdfPages
        self.memoria = io.BytesIO()
        self.pdf = PdfPages(self.memoria)
        self.pie, self.pagina, self.fig, self.y = pie, 0, None, 0.0
        self.nueva()

    def nueva(self) -> None:
        from matplotlib.figure import Figure
        self.cerrar_hoja()
        self.fig = Figure(figsize=(ANCHO / 72, ALTO / 72))
        self.pagina += 1
        self.y = ALTO - MARGEN
        for i, linea in enumerate(textwrap.wrap(self.pie, 118)):
            self._poner(MARGEN, PIE - 14 - i * 9.5, linea, 7, SUAVE)
        self._poner(ANCHO - MARGEN, PIE - 14, f"página {self.pagina}", 7, SUAVE, ha="right")
        self.fig.add_artist(_linea(self.fig, PIE - 6))

    def cerrar_hoja(self) -> None:
        if self.fig is not None:
            self.pdf.savefig(self.fig)
            self.fig = None

    def _poner(self, x, y, texto, tam, color=TINTA, negrita=False, ha="left") -> None:
        self.fig.text(x / ANCHO, y / ALTO, texto, fontsize=tam, color=color, va="top", ha=ha,
                      fontweight="bold" if negrita else "normal", parse_math=False)

    def lugar(self, alto: float) -> None:
        if self.y - alto < PIE + 8:
            self.nueva()

    def espacio(self, pt: float) -> None:
        self.y -= pt

    def texto(self, texto: str, tam: float = 10, color: str = TINTA, negrita: bool = False, sangria: float = 0,
              vineta: str | None = None) -> None:
        """Un párrafo con corte de línea. Con `vineta`, la primera línea lleva la marca y el resto queda alineado."""
        por_linea = max(20, int((UTIL - sangria) / (tam * (0.60 if negrita else 0.545))))
        interlinea = tam * 1.42
        for i, linea in enumerate(textwrap.wrap(str(texto), por_linea) or [""]):
            self.lugar(interlinea)
            if vineta and i == 0:
                self._poner(MARGEN + sangria - 10, self.y, vineta, tam, color)
            self._poner(MARGEN + sangria, self.y, linea, tam, color, negrita)
            self.y -= interlinea

    def titulo(self, texto: str) -> None:
        self.lugar(60)                              # que no quede un título solo al pie de la hoja
        self.espacio(8)
        self.texto(texto, 11.5, ACENTO, negrita=True)
        self.espacio(2)

    def lista(self, titulo: str, items: list, color: str = TINTA) -> None:
        items = [str(x) for x in items or [] if str(x).strip()]
        if items:
            self.titulo(titulo)
            for x in items:
                self.texto(x, 10, color, sangria=14, vineta="•")
                self.espacio(2)

    def grafico(self, serie: list, alto: float = 150) -> None:
        puntos = [(p[0], p[1]) for p in serie or [] if len(p) >= 2 and p[1] is not None]
        if len(puntos) < 2:
            return
        self.lugar(alto + 30)
        self.espacio(6)
        ax = self.fig.add_axes([(MARGEN + 34) / ANCHO, (self.y - alto) / ALTO, (UTIL - 44) / ANCHO, (alto - 22) / ALTO])
        hs, has = [p[0] for p in puntos], [p[1] for p in puntos]
        ax.plot(hs, has, color=ACENTO, linewidth=1.6)
        ax.fill_between(hs, has, color=ACENTO, alpha=0.12)
        ax.set_xlim(hs[0], hs[-1])
        ax.set_ylim(0, max(has) * 1.08 or 1)
        ax.set_xlabel("hora simulada", fontsize=8, color=SUAVE)
        ax.set_ylabel("ha quemadas", fontsize=8, color=SUAVE)
        ax.tick_params(labelsize=7.5, colors=SUAVE, length=3)
        ax.grid(True, color="#dcd8cf", linewidth=0.5)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        for lado in ("left", "bottom"):
            ax.spines[lado].set_color("#bdb9b0")
        self.y -= alto + 12

    def bytes(self) -> bytes:
        self.cerrar_hoja()
        self.pdf.close()
        return self.memoria.getvalue()


def _linea(fig, y: float):
    from matplotlib.lines import Line2D
    return Line2D([MARGEN / ANCHO, 1 - MARGEN / ANCHO], [y / ALTO, y / ALTO], color="#dcd8cf", linewidth=0.6,
                  transform=fig.transFigure)


def construir(informe: dict) -> bytes:
    """Los bytes del PDF del informe guardado (`informe.json`)."""
    t, datos = informe.get("informe") or {}, informe.get("datos") or {}
    con_ia = bool(informe.get("con_ia"))
    d = _Documento(str(informe.get("leyenda") or ""))

    d.texto("Informe de la simulación de incendio", 17, TINTA, negrita=True)
    d.espacio(2)
    d.texto("Simulador de incendios — San Luis", 9.5, SUAVE)
    d.espacio(8)
    fichas = [("Corrida", informe.get("corrida")), ("Motor", datos.get("motor")), ("Datos", datos.get("evento")),
              ("Inicio (hora argentina)", _local(datos.get("t_inicio_utc")) if datos.get("t_inicio_utc") else None),
              ("Horas simuladas", _n(datos["horas_simuladas"], 0) if datos.get("horas_simuladas") is not None else None),
              ("Superficie final", f"{_n(datos['superficie_final_ha'], 2)} ha" if datos.get("superficie_final_ha") is not None else None),
              ("Informe generado", _local(informe.get("generado_utc"))),
              ("Escrito por", f"{informe.get('proveedor_nombre') or informe.get('proveedor')} ({informe.get('modelo')})"
               if con_ia else "el programa, sin IA (informe plantilla)")]
    for nombre, valor in fichas:
        if valor not in (None, ""):
            d.texto(f"{nombre}: {valor}", 9.5, TINTA)
    if informe.get("nota_proveedor"):
        d.texto(str(informe["nota_proveedor"]), 9, SUAVE)
    d.espacio(4)
    d.fig.add_artist(_linea(d.fig, d.y))
    d.espacio(8)

    if not con_ia:
        d.texto("Informe plantilla, sin IA. " + str(informe.get("motivo_sin_ia") or "No se pudo usar el modelo de lenguaje."),
                9.5, ALERTA, negrita=True)
        d.espacio(4)
    if t.get("nivel_riesgo"):
        d.texto(f"Nivel de riesgo estimado: {str(t['nivel_riesgo']).upper()}", 11, RIESGOS.get(t["nivel_riesgo"], TINTA), negrita=True)
        d.espacio(2)

    d.titulo("Resumen")
    d.texto(t.get("resumen") or "—")
    if t.get("evolucion"):
        d.titulo("Evolución")
        d.texto(t["evolucion"])
    if datos.get("serie"):
        d.titulo("Superficie quemada acumulada")
        d.grafico(datos["serie"])
    d.lista("Momentos críticos", t.get("momentos_criticos"))
    d.lista("Factores", t.get("factores"))
    d.lista("Recomendaciones (sugerencias de apoyo, no órdenes)" if con_ia else "Nota", t.get("recomendaciones"))
    d.lista("Dudas y datos faltantes", t.get("dudas"))
    if informe.get("cifras_no_verificadas"):
        d.titulo("Cifras sin verificar")
        d.texto("El informe cita números que no están en los datos de la simulación: "
                + "; ".join(map(str, informe["cifras_no_verificadas"])) + ". Contrastarlos con los resultados de la corrida.",
                10, ALERTA)
    d.lista("Advertencias de la corrida", informe.get("advertencias"), SUAVE)
    return d.bytes()
