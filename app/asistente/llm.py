"""Proveedores del modelo de lenguaje: una llamada por HTTP, sin bibliotecas nuevas (usa `requests`).

    gemini   Gemini Flash, por la API de Google (predeterminado)
    gemma    Gemma, el modelo abierto de Google, por la misma API y con la misma clave
    groq     modelos abiertos servidos por Groq (API con el formato de OpenAI)

Las claves se leen de variables de entorno (`GEMINI_API_KEY`, `GROQ_API_KEY`) o, si no están, del archivo local
`config/asistente.env` (líneas `NOMBRE=valor`; no se versiona). Nunca van en el repositorio ni se devuelven a la pantalla.
El modelo de cada proveedor se puede cambiar con `ASISTENTE_MODELO_GEMINI`, `ASISTENTE_MODELO_GEMMA` y
`ASISTENTE_MODELO_GROQ`; el proveedor predeterminado, con `ASISTENTE_PROVEEDOR`.

Nombres de modelos revisados en la documentación de cada proveedor el 2026-12-09.
"""
from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ARCHIVO_CLAVES = REPO / "config" / "asistente.env"
ESPERA_S = 90.0
URL_GOOGLE = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
URL_GROQ = "https://api.groq.com/openai/v1/chat/completions"

PROVEEDORES = {
    "gemini": {"nombre": "Gemini Flash (Google)", "clave": "GEMINI_API_KEY", "modelo": "gemini-flash-latest",
               "variable_modelo": "ASISTENTE_MODELO_GEMINI"},
    "gemma": {"nombre": "Gemma (Google, modelo abierto)", "clave": "GEMINI_API_KEY", "modelo": "gemma-4-31b-it",
              "variable_modelo": "ASISTENTE_MODELO_GEMMA"},
    "groq": {"nombre": "Groq (GPT-OSS 120B)", "clave": "GROQ_API_KEY", "modelo": "openai/gpt-oss-120b",
             "variable_modelo": "ASISTENTE_MODELO_GROQ"},
}
PREDETERMINADO = "gemini"


class ErrorLLM(Exception):
    """La llamada no dio un texto utilizable. El mensaje es para mostrar en pantalla: no lleva la clave."""


def _del_archivo() -> dict[str, str]:
    out = {}
    try:
        for linea in ARCHIVO_CLAVES.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def _valor(nombre: str) -> str | None:
    return (os.environ.get(nombre) or _del_archivo().get(nombre) or "").strip() or None


def modelo(proveedor: str) -> str:
    p = PROVEEDORES[proveedor]
    return _valor(p["variable_modelo"]) or p["modelo"]


def predeterminado() -> str:
    elegido = (_valor("ASISTENTE_PROVEEDOR") or "").lower()
    return elegido if elegido in PROVEEDORES else PREDETERMINADO


def disponibles() -> list[dict]:
    """Lo que la pantalla necesita para ofrecer los proveedores: sin claves, solo si cada uno tiene la suya."""
    return [{"id": k, "nombre": p["nombre"], "modelo": modelo(k), "con_clave": _valor(p["clave"]) is not None,
             "variable_clave": p["clave"]} for k, p in PROVEEDORES.items()]


def _motivo_http(r) -> str:
    try:
        cuerpo = r.json()
        err = cuerpo.get("error") if isinstance(cuerpo, dict) else None
        detalle = (err.get("message") if isinstance(err, dict) else err) or ""
    except ValueError:
        detalle = ""
    comunes = {400: "pedido rechazado", 401: "clave inválida", 403: "clave sin permiso", 404: "modelo no encontrado",
               429: "se agotó la cuota o hay demasiados pedidos"}
    return f"{comunes.get(r.status_code, 'error del servicio')} (HTTP {r.status_code})" + (f": {str(detalle)[:200]}" if detalle else "")


def _google(modelo_: str, clave: str, sistema: str, usuario: str, espera_s: float) -> str:
    import requests
    r = requests.post(URL_GOOGLE.format(modelo=modelo_), timeout=espera_s,
                      headers={"x-goog-api-key": clave, "Content-Type": "application/json"},
                      json={"systemInstruction": {"parts": [{"text": sistema}]},
                            "contents": [{"role": "user", "parts": [{"text": usuario}]}],
                            "generationConfig": {"temperature": 0.2}})
    if r.status_code != 200:
        raise ErrorLLM(_motivo_http(r))
    try:
        partes = r.json()["candidates"][0]["content"]["parts"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise ErrorLLM("el servicio contestó sin texto (respuesta vacía o bloqueada)")
    return "".join(p.get("text", "") for p in partes if isinstance(p, dict) and not p.get("thought"))


def _groq(modelo_: str, clave: str, sistema: str, usuario: str, espera_s: float) -> str:
    import requests
    r = requests.post(URL_GROQ, timeout=espera_s,
                      headers={"Authorization": f"Bearer {clave}", "Content-Type": "application/json"},
                      json={"model": modelo_, "temperature": 0.2, "response_format": {"type": "json_object"},
                            "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}]})
    if r.status_code != 200:
        raise ErrorLLM(_motivo_http(r))
    try:
        return r.json()["choices"][0]["message"]["content"] or ""
    except (ValueError, KeyError, IndexError, TypeError):
        raise ErrorLLM("el servicio contestó sin texto")


def pedir(proveedor: str, sistema: str, usuario: str, espera_s: float = ESPERA_S) -> str:
    """Una llamada al modelo del proveedor. Devuelve el texto de la respuesta o levanta `ErrorLLM` con el motivo."""
    if proveedor not in PROVEEDORES:
        raise ErrorLLM(f"proveedor desconocido: {proveedor}")
    p = PROVEEDORES[proveedor]
    clave = _valor(p["clave"])
    if not clave:
        raise ErrorLLM(f"falta la clave {p['clave']} (variable de entorno o config/asistente.env)")
    try:
        import requests
    except ImportError:
        raise ErrorLLM("falta la biblioteca requests")
    try:
        texto = (_groq if proveedor == "groq" else _google)(modelo(proveedor), clave, sistema, usuario, espera_s)
    except requests.Timeout:
        raise ErrorLLM(f"el servicio no contestó en {espera_s:.0f} s")
    except requests.RequestException as e:
        raise ErrorLLM(f"no se pudo conectar con el servicio ({type(e).__name__}); ¿hay internet?")
    if not texto.strip():
        raise ErrorLLM("el servicio contestó sin texto")
    return texto
