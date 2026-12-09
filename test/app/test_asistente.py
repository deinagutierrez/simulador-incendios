"""Pruebas del informe con IA (app/asistente).

No usan internet ni claves: el modelo de lenguaje se reemplaza por una función de mentira. Cubren el resumen de la corrida,
la lectura y la validación de la respuesta, la plantilla sin IA y los pedidos del servidor (con el motor simulado).
"""
from __future__ import annotations

import io
import json
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "app"))

from asistente import informe, llm, resumen          # noqa: E402
from servidor.app import crear_app                    # noqa: E402

BUENA = {"resumen": "La simulación muestra un fuego que llega a 120 ha en la hora 3.",
         "evolucion": "Creció 70 ha en la hora 3, con viento de 35 km/h.",
         "momentos_criticos": ["hora 3: mayor crecimiento"], "factores": ["humedad relativa de 18 %"],
         "nivel_riesgo": "alto", "recomendaciones": ["Se sugiere vigilar el flanco norte."], "dudas": []}


def eventos_de_ejemplo() -> list[dict]:
    meteo = lambda v, hr: {"temp_c": 31.0, "hr_pct": hr, "viento_kmh": v, "viento_dir_deg": 135, "viento_dir_texto": "SE"}
    expo = lambda af, am: {"viviendas_afectadas": af, "viviendas_amenazadas": am, "tendido_km_quemado": 0.4, "caminos_km_afectados": 1.2}
    return [{"aviso": "listo"},
            {"aviso": "hora", "h": 0, "ha": 0.0, "activas": 1, "meteo": meteo(20.0, 30), "exposicion": expo(0, 0)},
            {"aviso": "hora", "h": 1, "ha": 12.5, "activas": 40, "meteo": meteo(25.0, 25), "exposicion": expo(0, 0)},
            {"aviso": "hora", "h": 2, "ha": 50.0, "activas": 90, "meteo": meteo(30.0, 20), "exposicion": expo(0, 2)},
            {"aviso": "hora", "h": 3, "ha": 120.0, "activas": 150, "meteo": meteo(35.0, 18), "exposicion": expo(1, 3)},
            {"aviso": "combate", "h": 3, "linea_m_hora": 200.0, "bomberos": 10, "escapes_hora": 1},
            {"aviso": "final", "ha": 120.0, "texto": "Se alcanzó el fin del horizonte."}]


def resumen_de_ejemplo() -> dict:
    corrida = {"configuracion": {"ignicion": [{"lon": -65.5, "lat": -32.6}], "horas": 3, "t_inicio_utc": "2026-01-15T15:00:00Z"},
               "resultados": {"ha_final": 120.0, "motivo_fin_texto": "Se alcanzó el fin del horizonte.",
                              "combate": {"linea_m": 200.0, "escapes": 1, "dotaciones": [{}]}},
               "bitacora": [{"n": 1, "tipo": "dotacion", "t_sim_min": 120.0}], "advertencias": ["EJEMPLO"]}
    return resumen.armar("v4.0", "terminada", eventos_de_ejemplo(), corrida)


# ---------------------------------------------------------------------- resumen
def test_resumen_calcula_las_cifras():
    r = resumen_de_ejemplo()
    assert [f["h"] for f in r["horas"]] == [0, 1, 2, 3]
    assert [f["crecimiento_ha"] for f in r["horas"]] == [0.0, 12.5, 37.5, 70.0]
    assert r["superficie_final_ha"] == 120.0 and r["horas_simuladas"] == 3 and r["focos_de_ignicion"] == 1
    assert r["destacados"]["mayor_crecimiento"] == {"h": 3, "crecimiento_ha": 70.0}
    assert r["destacados"]["viento_maximo"]["viento_kmh"] == 35.0 and r["destacados"]["humedad_minima"]["hr_pct"] == 18
    assert r["destacados"]["primera_hora_con_viviendas_amenazadas"] == 2
    assert r["combate"]["linea_m"] == 200.0 and r["combate"]["dotaciones_despachadas"] == 1
    assert r["intervenciones"] == [{"tipo": "dotacion", "h": 2.0}]
    assert "EJEMPLO" in r["advertencias"]
    assert "viento_dir_deg" not in r["horas"][0]


def test_resumen_sin_exposicion_ni_corrida_json():
    """v3.1 sin exposición y sin corrida.json: el resumen igual sale, con la advertencia."""
    ev = [{"aviso": "hora", "h": 0, "ha": 0.0, "activas": 1}, {"aviso": "hora", "h": 1, "ha": 5.0, "activas": 9}]
    r = resumen.armar("v3.1-librev2", "detenida", ev, None)
    assert r["superficie_final_ha"] == 5.0
    assert any("no informa viviendas" in a for a in r["advertencias"])
    assert any("no terminó de forma normal" in a for a in r["advertencias"])


# ---------------------------------------------------------------------- lectura y validación
def test_leer_acepta_bloque_de_codigo_y_limpia():
    texto = "Acá va:\n```json\n" + json.dumps(BUENA | {"nivel_riesgo": "ALTO", "otra": 1, "factores": "uno solo"}) + "\n```"
    i = informe.leer(texto)
    assert i["nivel_riesgo"] == "alto" and i["factores"] == ["uno solo"] and "otra" not in i


@pytest.mark.parametrize("texto", ["no hay json", "{rota", "[1, 2]", json.dumps({"resumen": "x"})])
def test_leer_rechaza_lo_que_no_sirve(texto):
    with pytest.raises(ValueError):
        informe.leer(texto)


def test_cifras_inventadas_se_avisan():
    r = resumen_de_ejemplo()
    assert informe.cifras_no_verificadas(BUENA, r) == []
    malo = BUENA | {"resumen": "Llegó a 999 ha y amenazó 47 viviendas; 1,2 km de caminos.", "evolucion": "A las 15 del 2026."}
    assert informe.cifras_no_verificadas(malo, r) == ["999", "47"]


def test_cifras_con_formato_argentino():
    r = resumen.armar("v4.0", "terminada", [{"aviso": "hora", "h": 0, "ha": 0.0}, {"aviso": "hora", "h": 1, "ha": 1247.63}], None)
    ok = BUENA | {"resumen": "Unas 1.250 ha (1.247,6 ha; 12,48 km²).", "evolucion": "", "momentos_criticos": [], "factores": []}
    assert informe.cifras_no_verificadas(ok, r) == []


# ---------------------------------------------------------------------- generar
def test_generar_con_modelo():
    visto = {}

    def pedir(proveedor, sistema, usuario):
        visto.update(proveedor=proveedor, sistema=sistema, usuario=usuario)
        return json.dumps(BUENA)

    i = informe.generar(resumen_de_ejemplo(), "groq", pedir)
    assert i["con_ia"] and i["proveedor"] == "groq" and i["modelo"] and i["informe"]["nivel_riesgo"] == "alto"
    assert i["cifras_no_verificadas"] == [] and i["leyenda"] and i["advertencias"] == ["EJEMPLO"]
    assert visto["proveedor"] == "groq" and "JSON" in visto["sistema"] and '"ha":120.0' in visto["usuario"]


@pytest.mark.parametrize("falla", [llm.ErrorLLM("no se pudo conectar"), "texto que no es JSON"])
def test_generar_cae_a_la_plantilla(falla):
    def pedir(*_):
        if isinstance(falla, Exception):
            raise falla
        return falla

    i = informe.generar(resumen_de_ejemplo(), "gemini", pedir)
    assert not i["con_ia"] and i["motivo_sin_ia"] and i["proveedor"] is None
    t = i["informe"]
    assert "120 ha" in t["resumen"] and t["nivel_riesgo"] is None and "EJEMPLO" in t["dudas"]
    assert any("hora 3" in m for m in t["momentos_criticos"])
    assert informe.cifras_no_verificadas(t, resumen_de_ejemplo()) == []      # la plantilla no inventa


def test_gemini_saturado_pasa_a_gemma():
    pedidos = []

    def pedir(proveedor, *_):
        pedidos.append(proveedor)
        if proveedor == "gemini":
            raise llm.ErrorLLM("el servicio está saturado", saturado=True)
        return json.dumps(BUENA)

    i = informe.generar(resumen_de_ejemplo(), "gemini", pedir)
    assert pedidos == ["gemini", "gemma"] and i["con_ia"] and i["proveedor"] == "gemma" and i["proveedor_pedido"] == "gemini"
    assert i["modelo"] == llm.modelo("gemma") and "Gemini Flash" in i["nota_proveedor"] and "Gemma" in i["nota_proveedor"]
    from asistente import pdf
    assert pdf.construir(i)[:5] == b"%PDF-"


def test_fallan_gemini_y_gemma_y_escribe_groq():
    pedidos = []

    def pedir(proveedor, *_):
        pedidos.append(proveedor)
        if proveedor == "gemini":
            raise llm.ErrorLLM("clave inválida (HTTP 401)")
        if proveedor == "gemma":
            return "esto no es JSON"                          # una respuesta inservible también pasa al siguiente
        return json.dumps(BUENA)

    i = informe.generar(resumen_de_ejemplo(), "gemini", pedir)
    assert pedidos == ["gemini", "gemma", "groq"] and i["con_ia"] and i["proveedor"] == "groq" and i["proveedor_pedido"] == "gemini"
    assert "Gemini Flash" in i["nota_proveedor"] and "Gemma" in i["nota_proveedor"] and "Groq" in i["nota_proveedor"]


@pytest.mark.parametrize("elegido, orden", [("gemini", ["gemini", "gemma", "groq"]), ("gemma", ["gemma", "groq", "gemini"]),
                                            ("groq", ["groq", "gemini", "gemma"])])
def test_si_fallan_los_tres_sale_la_plantilla(elegido, orden):
    pedidos = []

    def todo_caido(proveedor, *_):
        pedidos.append(proveedor)
        raise llm.ErrorLLM(f"{proveedor} caído", saturado=True)

    i = informe.generar(resumen_de_ejemplo(), elegido, todo_caido)
    assert pedidos == orden and not i["con_ia"] and i["proveedor_pedido"] == elegido
    assert i["motivo_sin_ia"].startswith("No respondió ningún modelo.") and all(f"{p} caído" in i["motivo_sin_ia"] for p in orden)


def test_sin_clave_no_hay_llamada(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "ARCHIVO_CLAVES", tmp_path / "no_existe.env")
    with pytest.raises(llm.ErrorLLM, match="GEMINI_API_KEY"):
        llm.pedir("gemini", "s", "u")
    assert all(not p["con_clave"] for p in llm.disponibles() if p["id"] in ("gemini", "gemma"))


def test_claves_del_archivo_local_y_nunca_a_la_pantalla(monkeypatch, tmp_path):
    for v in ("GEMINI_API_KEY", "GROQ_API_KEY", "ASISTENTE_PROVEEDOR", "ASISTENTE_MODELO_GROQ"):
        monkeypatch.delenv(v, raising=False)
    archivo = tmp_path / "asistente.env"
    archivo.write_text("# claves\nGROQ_API_KEY = 'clave-de-prueba'\nASISTENTE_PROVEEDOR=groq\nASISTENTE_MODELO_GROQ=otro-modelo\n", encoding="utf-8")
    monkeypatch.setattr(llm, "ARCHIVO_CLAVES", archivo)
    d = {p["id"]: p for p in llm.disponibles()}
    assert d["groq"]["con_clave"] and not d["gemini"]["con_clave"] and d["groq"]["modelo"] == "otro-modelo"
    assert llm.predeterminado() == "groq"
    assert "clave-de-prueba" not in json.dumps(llm.disponibles())


class _Respuesta:
    def __init__(self, codigo, cuerpo):
        self.status_code, self._cuerpo = codigo, cuerpo

    def json(self):
        return self._cuerpo


def _con_respuestas(monkeypatch, respuestas):
    """Reemplaza `requests.post` por una lista de respuestas y saca las esperas entre intentos."""
    import requests
    hechos = []
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(llm, "PAUSAS_S", (0.0, 0.0))
    monkeypatch.setattr(requests, "post", lambda url, **k: (hechos.append(url), respuestas.pop(0))[1])
    return hechos


def test_reintenta_si_el_servicio_esta_saturado(monkeypatch):
    buena = _Respuesta(200, {"candidates": [{"content": {"parts": [{"text": "pensando", "thought": True}, {"text": "{}"}]}}]})
    hechos = _con_respuestas(monkeypatch, [_Respuesta(503, {"error": {"message": "high demand"}}), buena])
    assert llm.pedir("gemini", "s", "u") == "{}" and len(hechos) == 2
    assert "gemini-flash-latest:generateContent" in hechos[0] and "clave-de-prueba" not in hechos[0]


def test_saturado_tres_veces_da_un_motivo_claro(monkeypatch):
    hechos = _con_respuestas(monkeypatch, [_Respuesta(503, {})] * 3)
    with pytest.raises(llm.ErrorLLM, match="saturado.*No es un problema de la clave"):
        llm.pedir("gemini", "s", "u")
    assert len(hechos) == 3


def test_una_demora_cuenta_como_saturacion(monkeypatch):
    import requests

    def demorado(url, **k):
        raise requests.Timeout()

    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(requests, "post", demorado)
    with pytest.raises(llm.ErrorLLM, match="Gemini Flash.*no contestó") as e:
        llm.pedir("gemini", "s", "u", espera_s=1)
    assert e.value.saturado                                   # así el informe prueba con Gemma antes de la plantilla


def test_clave_invalida_no_se_reintenta(monkeypatch):
    hechos = _con_respuestas(monkeypatch, [_Respuesta(401, {"error": {"message": "API key not valid"}})])
    with pytest.raises(llm.ErrorLLM, match="clave inválida"):
        llm.pedir("gemini", "s", "u")
    assert len(hechos) == 1


# ---------------------------------------------------------------------- PDF
def test_pdf_con_ia_y_plantilla():
    from asistente import pdf
    largo = BUENA | {"evolucion": "El viento rotó al N y el fuego creció de forma sostenida. " * 60,
                     "recomendaciones": ["Se sugiere $ revisar _los_ accesos {y} los caminos."] * 30}
    con_ia = informe.generar(resumen_de_ejemplo(), "gemini", lambda *_: json.dumps(largo)) | {"corrida": "prueba"}
    assert con_ia["datos"]["serie"] == [[0, 0.0], [1, 12.5], [2, 50.0], [3, 120.0]] and con_ia["datos"]["motor"] == "v4.0"
    crudo = pdf.construir(con_ia)
    assert crudo[:5] == b"%PDF-" and len(re.findall(rb"/Type\s*/Page\b", crudo)) >= 2          # varias hojas
    sin_ia = informe.generar(resumen_de_ejemplo(), "gemini", lambda *_: "nada")
    assert pdf.construir(sin_ia)[:5] == b"%PDF-"
    assert pdf.construir({"informe": {"resumen": "viejo, sin datos"}})[:5] == b"%PDF-"      # un informe.json anterior


# ---------------------------------------------------------------------- servidor
class Servidor:
    def __init__(self, carpeta: Path, pedir_llm):
        import uvicorn
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.base = f"http://127.0.0.1:{s.getsockname()[1]}"
        puerto = int(self.base.rsplit(":", 1)[1])
        self.uvicorn = uvicorn.Server(uvicorn.Config(crear_app(carpeta, permitir_simulado=True, pedir_llm=pedir_llm),
                                                     host="127.0.0.1", port=puerto, log_level="warning"))
        self.hilo = threading.Thread(target=self.uvicorn.run, daemon=True)
        self.hilo.start()
        limite = time.monotonic() + 30
        while not self.uvicorn.started:
            assert time.monotonic() < limite, "el servidor no arrancó"
            time.sleep(0.05)

    def pedir(self, ruta: str, cuerpo: dict | None = None):
        datos = None if cuerpo is None else json.dumps(cuerpo).encode("utf-8")
        pedido = urllib.request.Request(self.base + ruta, data=datos, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(pedido, timeout=60) as r:
                codigo, crudo, tipo = r.status, r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            codigo, crudo, tipo = e.code, e.read(), e.headers.get("Content-Type", "")
        return codigo, (json.loads(crudo) if "json" in tipo else crudo)

    def simulada(self, horas: int, s_por_hora: float) -> str:
        codigo, r = self.pedir("/api/corridas", {"motor": "simulado", "horas": horas, "iniciar": True, "simulado": {"s_por_hora": s_por_hora}})
        assert codigo == 201, r
        return r["corridas"][0]["id"]

    def esperar_fin(self, id_: str) -> None:
        limite = time.monotonic() + 30
        while self.pedir(f"/api/corridas/{id_}")[1]["estado"] != "terminada":
            assert time.monotonic() < limite, "la corrida simulada no terminó"
            time.sleep(0.05)


RESPUESTAS: list = []


@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    def pedir_llm(proveedor, sistema, usuario):
        if not RESPUESTAS:                                   # los proveedores de respaldo, sin respuesta preparada
            raise llm.ErrorLLM("sin servicio")
        r = RESPUESTAS.pop(0)
        if isinstance(r, Exception):
            raise r
        return r(usuario) if callable(r) else r

    s = Servidor(tmp_path_factory.mktemp("corridas"), pedir_llm)
    yield s
    s.uvicorn.should_exit = True
    s.hilo.join(60)


def test_servidor_proveedores(servidor):
    codigo, a = servidor.pedir("/api/asistente")
    assert codigo == 200 and [p["id"] for p in a["proveedores"]] == ["gemini", "gemma", "groq"]
    assert a["predeterminado"] in ("gemini", "gemma", "groq") and "servicio externo" in a["aviso"]
    assert all(set(p) == {"id", "nombre", "modelo", "con_clave", "variable_clave"} for p in a["proveedores"])


def test_servidor_informe_de_punta_a_punta(servidor):
    id_ = servidor.simulada(horas=4, s_por_hora=0.02)
    servidor.esperar_fin(id_)
    assert servidor.pedir(f"/api/corridas/{id_}/informe")[0] == 404
    assert servidor.pedir(f"/api/corridas/{id_}/informe.pdf")[0] == 404
    assert servidor.pedir(f"/api/corridas/{id_}")[1]["tiene_informe"] is False
    assert servidor.pedir(f"/api/corridas/{id_}/informe", {"proveedor": "inventado"})[0] == 422

    def responder(usuario):                              # cita la superficie final que recibió en el resumen
        r = json.loads(usuario.split("\n", 1)[1])
        assert r["motor"] == "simulado" and len(r["horas"]) == 5
        return json.dumps(BUENA | {"resumen": f"La simulación estima {r['superficie_final_ha']} ha.", "evolucion": "", "momentos_criticos": [], "factores": []})

    RESPUESTAS[:] = [responder]
    codigo, i = servidor.pedir(f"/api/corridas/{id_}/informe", {"proveedor": "gemma"})
    assert codigo == 200 and i["con_ia"] and i["proveedor"] == "gemma" and i["corrida"] == id_ and i["cifras_no_verificadas"] == []
    codigo, guardado = servidor.pedir(f"/api/corridas/{id_}/informe")
    assert codigo == 200 and guardado == i
    assert servidor.pedir(f"/api/corridas/{id_}")[1]["tiene_informe"] is True

    codigo, crudo = servidor.pedir(f"/api/corridas/{id_}/exportar")
    nombres = zipfile.ZipFile(io.BytesIO(crudo)).namelist()
    assert codigo == 200 and f"{id_}/informe.json" in nombres and f"{id_}/informe.pdf" in nombres

    codigo, crudo = servidor.pedir(f"/api/corridas/{id_}/informe.pdf")
    assert codigo == 200 and crudo[:5] == b"%PDF-" and len(crudo) > 5000

    RESPUESTAS[:] = [llm.ErrorLLM("se agotó la cuota")]   # generar de nuevo sin servicio: se conserva el informe con IA
    codigo, i = servidor.pedir(f"/api/corridas/{id_}/informe", {})
    assert codigo == 200 and i["con_ia"] and i["conservado"] and "se agotó la cuota" in i["motivo_sin_ia"]
    assert servidor.pedir(f"/api/corridas/{id_}/informe")[1] == guardado


def test_servidor_sin_servicio_sale_la_plantilla(servidor):
    id_ = servidor.simulada(horas=3, s_por_hora=0.02)
    servidor.esperar_fin(id_)
    RESPUESTAS[:] = [llm.ErrorLLM("no se pudo conectar")]
    codigo, i = servidor.pedir(f"/api/corridas/{id_}/informe", {})
    assert codigo == 200 and not i["con_ia"] and "no se pudo conectar" in i["motivo_sin_ia"] and "conservado" not in i
    RESPUESTAS[:] = [llm.ErrorLLM("sigue sin conexión")]
    codigo, i = servidor.pedir(f"/api/corridas/{id_}/informe", {})          # una plantilla sí se reemplaza por otra
    assert codigo == 200 and "sigue sin conexión" in i["motivo_sin_ia"]
    assert servidor.pedir(f"/api/corridas/{id_}/informe.pdf")[1][:5] == b"%PDF-"


def test_servidor_no_informa_una_corrida_en_marcha(servidor):
    id_ = servidor.simulada(horas=40, s_por_hora=0.2)
    codigo, r = servidor.pedir(f"/api/corridas/{id_}/informe", {})
    assert codigo == 409 and "en marcha" in r["detail"]
    assert servidor.pedir(f"/api/corridas/{id_}/detener", {})[0] == 200
    assert servidor.pedir("/api/corridas/no-existe/informe", {})[0] == 404
