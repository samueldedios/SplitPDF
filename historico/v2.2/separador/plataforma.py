"""Diferencias entre sistemas operativos: límites de nombre y abrir carpetas."""
import os
import subprocess
import sys
from pathlib import Path


def limites_nombre(carpeta, sufijo=".pdf"):
    """(máximo de caracteres, máximo de bytes) para el nombre de cada PDF.

    Windows: límite clásico de ruta (260 caracteres, salvo rutas largas).
    macOS/Linux: 255 bytes por componente del nombre (UTF-8), no caracteres.
    """
    if ES_WINDOWS:
        try:
            largo_carpeta = len(str(Path(carpeta).resolve()))
        except Exception:
            largo_carpeta = 100
        disponible = 250 - largo_carpeta - len(sufijo) - 5
        return max(30, min(110, disponible)), None
    limite = 255 - len(sufijo.encode("utf-8")) - 5
    return limite, limite


def abrir_carpeta(ruta):
    """Abre la carpeta en el explorador de archivos del sistema."""
    try:
        if ES_WINDOWS:
            os.startfile(str(ruta))                      # noqa: S606 (solo Windows)
        elif ES_MACOS:
            subprocess.Popen(["open", str(ruta)])
        elif ES_LINUX:
            subprocess.Popen(["xdg-open", str(ruta)])
    except Exception:
        pass


ES_WINDOWS = os.name == "nt"
ES_MACOS = sys.platform == "darwin"
ES_LINUX = sys.platform.startswith("linux")
if ES_WINDOWS:
    NOMBRE_SO = "Windows"
elif ES_MACOS:
    NOMBRE_SO = "macOS"
elif ES_LINUX:
    NOMBRE_SO = "Linux"
else:
    NOMBRE_SO = sys.platform

