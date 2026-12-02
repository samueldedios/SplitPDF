# -*- coding: utf-8 -*-
"""Ventanas nativas de aviso, sin dependencias.

Se usan cuando no hay interfaz web: al terminar un proceso por consola y para
los errores que impiden abrir la ventana. En Windows se usa `MessageBoxW`, en
macOS `osascript` y en Linux `zenity`/`kdialog`; si no hay nada, se escribe en
la consola.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from typing import Iterable, Optional

ES_WINDOWS = os.name == "nt"
ES_MACOS = sys.platform == "darwin"

_ICONOS = {
    "info": 0x00000040,
    "aviso": 0x00000030,
    "error": 0x00000010,
}
_SIEMPRE_ENCIMA = 0x00010000 | 0x00040000


def disponible() -> bool:
    """Indica si hay alguna forma de mostrar una ventana nativa."""
    if ES_WINDOWS:
        return True
    if ES_MACOS:
        return bool(shutil.which("osascript"))
    return bool(shutil.which("zenity") or shutil.which("kdialog"))


def _windows(titulo: str, texto: str, tipo: str) -> None:
    import ctypes

    ctypes.windll.user32.MessageBoxW(0, texto, titulo,
                                     _ICONOS.get(tipo, _ICONOS["info"]) | _SIEMPRE_ENCIMA)


def _macos(titulo: str, texto: str, tipo: str) -> None:
    estilo = {"error": "critical", "aviso": "warning"}.get(tipo, "informational")
    # `display alert` no admite saltos de línea: se usa display dialog.
    guion = (
        'display dialog %s with title %s buttons {"OK"} default button 1 '
        'with icon %s'
    ) % (_cita(texto), _cita(titulo), estilo)
    subprocess.run(["osascript", "-e", guion], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _cita(texto: str) -> str:
    return '"%s"' % texto.replace("\\", "\\\\").replace('"', '\\"')


def _linux(titulo: str, texto: str, tipo: str) -> None:
    zenity = shutil.which("zenity")
    if zenity:
        bandera = {"error": "--error", "aviso": "--warning"}.get(tipo, "--info")
        subprocess.run([zenity, bandera, "--title", titulo, "--text", texto,
                        "--width", "460"], check=False)
        return
    kdialog = shutil.which("kdialog")
    if kdialog:
        bandera = {"error": "--error", "aviso": "--sorry"} if tipo != "info" else "--msgbox"
        if bandera == "--sorry":
            bandera = "--error"
        subprocess.run([kdialog, "--title", titulo, bandera, texto], check=False)


def mensaje(titulo: str, texto: str, tipo: str = "info") -> None:
    """Muestra una ventana modal con un título y un texto."""
    texto = texto.strip()
    if ES_WINDOWS:
        try:
            _windows(titulo, texto, tipo)
            return
        except Exception:
            pass
    elif ES_MACOS:
        try:
            _macos(titulo, texto, tipo)
            return
        except Exception:
            pass
    else:
        try:
            if disponible():
                _linux(titulo, texto, tipo)
                return
        except Exception:
            pass
    print("%s: %s" % (titulo, texto), file=sys.stderr, flush=True)


def error(titulo: str, texto: str) -> None:
    mensaje(titulo, texto, "error")


def aviso(titulo: str, texto: str) -> None:
    mensaje(titulo, texto, "aviso")


def resumen(titulo: str, lineas: Iterable[str], tipo: str = "info") -> None:
    mensaje(titulo, "\n".join(lineas), tipo)


def esconder_consola() -> None:
    """Oculta la ventana de consola del ejecutable (solo Windows)."""
    if not ES_WINDOWS:
        return
    try:
        import ctypes

        consola = ctypes.windll.kernel32.GetConsoleWindow()
        if consola:
            ctypes.windll.user32.ShowWindow(consola, 0)
    except Exception:
        pass


def mostrar_consola() -> None:
    """Vuelve a mostrar la consola (por si hay que enseñar un mensaje)."""
    if not ES_WINDOWS:
        return
    try:
        import ctypes

        consola = ctypes.windll.kernel32.GetConsoleWindow()
        if consola:
            ctypes.windll.user32.ShowWindow(consola, 5)
    except Exception:
        pass


def explicar_y_mostrar(error_exc: BaseException, idioma: str = "es",
                       titulo_app: str = "PDF Split Certificates",
                       detalle: bool = True) -> None:
    """Muestra una ventana con la causa y la solución de un error."""
    from .errores import explicar

    explicacion = explicar(error_exc, idioma)
    texto = explicacion.texto() if detalle else explicacion.causa
    error("%s · %s" % (titulo_app, explicacion.titulo), texto)


def idioma_del_sistema() -> str:
    """Idioma preferido del sistema, limitado a los soportados."""
    candidatos: list[str] = []
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        valor = os.environ.get(variable)
        if valor:
            candidatos.append(valor)
    if ES_WINDOWS:
        try:
            import ctypes

            identificador = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            # 0x0C0A = español (España), 0x280A = español (Perú)...
            if (identificador & 0x3FF) == 0x0A:
                return "es"
            return "en"
        except Exception:
            pass
    for valor in candidatos:
        base = valor.lower().split(".")[0].split("_")[0].split("-")[0]
        if base in ("es", "en"):
            return base
    return "es"


def idioma_valido(idioma: Optional[str]) -> str:
    return idioma if idioma in ("es", "en") else "es"
