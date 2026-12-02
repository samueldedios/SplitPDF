"""Abre la interfaz en una ventana de aplicación independiente.

No usa pestañas ni la sesión del navegador: lanza el motor web del sistema
(Edge, Chrome, Chromium o Brave) en modo ``--app`` con un perfil propio, así
que la ventana tiene su propio icono, tamaño y no comparte historial ni
extensiones con el navegador habitual.

Si no hay ningún motor compatible se devuelve ``False`` y se abre en el
navegador normal (la aplicación funciona igual).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

ES_WINDOWS = os.name == "nt"
ES_MACOS = sys.platform == "darwin"

TITULO = "Separar certificados"


def _candidatos() -> List[str]:
    """Rutas/órdenes de navegadores con soporte de modo aplicación."""
    candidatos: List[str] = []
    if ES_WINDOWS:
        programas = [os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                     os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("LOCALAPPDATA", "")]
        for base in programas:
            if not base:
                continue
            candidatos += [
                os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"),
                os.path.join(base, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
            ]
        for orden in ("msedge", "chrome", "brave"):
            ruta = shutil.which(orden)
            if ruta:
                candidatos.append(ruta)
    elif ES_MACOS:
        candidatos += [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    else:
        for orden in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable",
                      "microsoft-edge", "brave-browser"):
            ruta = shutil.which(orden)
            if ruta:
                candidatos.append(ruta)
    vistos, unicos = set(), []
    for c in candidatos:
        if os.path.isfile(c) or shutil.which(c):
            clave = os.path.realpath(c)
            if clave not in vistos:
                vistos.add(clave)
                unicos.append(c if os.path.isfile(c) else shutil.which(c) or c)
    return unicos


def _perfil() -> Path:
    """Perfil propio y escribible (recuerda tamaño y posición de la ventana)."""
    candidatos = []
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME")
    if base:
        candidatos.append(Path(base) / "SepararCertificados" / "ventana")
    candidatos.append(Path(tempfile.gettempdir()) / "separar-certificados-ventana")
    for ruta in candidatos:
        try:
            ruta.mkdir(parents=True, exist_ok=True)
            prueba = ruta / ".prueba-escritura"
            prueba.write_text("ok", encoding="utf-8")
            prueba.unlink()
            return ruta
        except OSError:
            continue
    return Path(tempfile.gettempdir()) / "separar-certificados-ventana"


def _argumentos(navegador: str, url: str, tamano: Sequence[int]) -> List[str]:
    ancho, alto = tamano
    return [
        navegador,
        "--app=%s" % url,
        "--user-data-dir=%s" % _perfil(),
        "--window-size=%d,%d" % (ancho, alto),
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-session-crashed-bubble",
        "--disable-restore-session-state",
        "--noerrdialogs",
        "--disable-features=Translate,MediaRouter",
        "--disable-background-networking",
        "--disable-sync",
    ]


def _entorno_limpio() -> dict:
    """Entorno para el navegador sin variables del empaquetado ni temporales
    heredadas (un TMP inválido hace que el motor web no pinte la página)."""
    prohibidas = {"TMP", "TEMP", "TMPDIR", "PYTHONHOME", "PYTHONPATH", "_MEIPASS",
                  "PYTHONUTF8", "PYTHONIOENCODING", "PYTHONSTARTUP"}
    return {k: v for k, v in os.environ.items() if k.upper() not in prohibidas}


def abrir_ventana(url: str, tamano: Sequence[int] = (1160, 800),
                  espera: float = 0.0) -> Tuple[bool, Optional[subprocess.Popen]]:
    """Intenta abrir `url` en una ventana de aplicación.

    Devuelve (True, proceso) si se lanzó, (False, None) si no hay motor
    compatible. `espera` permite comprobar que la ventana no murió al instante
    (Chromium puede delegar en una instancia ya abierta).
    """
    for navegador in _candidatos():
        argumentos = _argumentos(navegador, url, tamano)
        try:
            if ES_WINDOWS:
                proceso = subprocess.Popen(
                    argumentos, close_fds=True, env=_entorno_limpio(),
                    creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
            else:
                proceso = subprocess.Popen(argumentos, close_fds=True,
                                           start_new_session=True,
                                           env=_entorno_limpio(),
                                           stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL)
        except OSError:
            continue
        if espera:
            import time
            time.sleep(espera)
            codigo = proceso.poll()
            if codigo is None:
                return True, proceso
            if codigo == 0:
                # Chromium delegó la ventana en una instancia ya abierta.
                return True, None
            continue
        return True, proceso
    return False, None


def nombre_motor() -> str:
    """Nombre legible del motor que se usaría (para mensajes)."""
    for navegador in _candidatos():
        return Path(navegador).stem
    return ""
