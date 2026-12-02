"""Preferencias persistentes del programa (por usuario, no por puerto).

El navegador guarda `localStorage` por origen, y el servidor usa un puerto
aleatorio en cada arranque: la marca de «bienvenida vista» se perdía y la
ventana reaparecía siempre. Estas preferencias viven en disco y son válidas
para cualquier puerto.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict


def carpeta() -> Path:
    """Carpeta de datos del usuario."""
    base = os.environ.get("SPLITPDF_ESTADO")
    if base:
        return Path(base)
    if os.name == "nt":
        raiz = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if raiz:
            return Path(raiz) / "PDFSplitCertificates"
    elif os.sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "PDFSplitCertificates"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return Path(xdg) / "pdf-split-certificates" if xdg else Path.home() / ".config" / "pdf-split-certificates"


def archivo() -> Path:
    return carpeta() / "preferencias.json"


def leer() -> Dict[str, str]:
    """Devuelve las preferencias guardadas (vacío si no hay o están rotas)."""
    try:
        # utf-8-sig tolera el BOM de los archivos editados a mano en Windows.
        with open(archivo(), encoding="utf-8-sig") as f:
            datos = json.load(f)
        if isinstance(datos, dict):
            return {str(k): str(v) for k, v in datos.items()}
    except (OSError, ValueError):
        pass
    return {}


def guardar(datos: Dict[str, str]) -> bool:
    """Escribe las preferencias; devuelve False si no se pudo."""
    try:
        carpeta().mkdir(parents=True, exist_ok=True)
        temporal = archivo().with_suffix(".tmp")
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(temporal, archivo())
        return True
    except OSError:
        return False


def actualizar(**cambios: str) -> Dict[str, str]:
    """Actualiza una o varias claves y devuelve el estado final."""
    datos = leer()
    datos.update({k: str(v) for k, v in cambios.items()})
    guardar(datos)
    return datos
