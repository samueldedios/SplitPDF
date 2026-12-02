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


def abrir_carpeta(ruta) -> bool:
    """Abre la carpeta en el explorador de archivos. Devuelve si lo consiguió."""
    try:
        if ES_WINDOWS:
            os.startfile(str(ruta))                      # noqa: S606 (solo Windows)
            return True
        if ES_MACOS:
            subprocess.Popen(["open", str(ruta)])
            return True
        if ES_LINUX:
            subprocess.Popen(["xdg-open", str(ruta)])
            return True
    except Exception:
        return False
    return False


def carpeta_descargas() -> Path:
    """Carpeta de Descargas del usuario (o su carpeta personal si no hay)."""
    personalizada = os.environ.get("SPLITPDF_DESCARGAS")
    if personalizada:
        ruta = Path(personalizada)
        try:
            ruta.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        return ruta
    candidatos = [Path.home() / "Downloads"]
    xdg = os.environ.get("XDG_DOWNLOAD_DIR")
    if xdg:
        candidatos.insert(0, Path(xdg))
    for candidata in candidatos:
        try:
            candidata.mkdir(parents=True, exist_ok=True)
            if candidata.is_dir():
                return candidata
        except OSError:
            continue
    return Path.home()


def carpeta_documentos() -> Path:
    """Carpeta de Documentos del usuario (o la personal si no existe)."""
    xdg = os.environ.get("XDG_DOCUMENTS_DIR")
    if xdg:
        return Path(xdg)
    if ES_WINDOWS:
        perfil = os.environ.get("USERPROFILE")
        if perfil:
            return Path(perfil) / "Documents"
    return Path.home() / "Documents"


def carpeta_salida_por_defecto() -> Path:
    """Carpeta donde se guardan los PDF de archivos subidos o arrastrados.

    Por defecto `Documentos/PDF Split Certificates` (no Descargas: si el .exe
    está en Descargas, la carpeta aparecía a su lado). Se puede cambiar con la
    variable `SPLITPDF_SALIDA` o desde la interfaz.
    """
    personalizada = os.environ.get("SPLITPDF_SALIDA") or os.environ.get("SPLITPDF_DESCARGAS")
    base = Path(personalizada) if personalizada else carpeta_documentos()
    ruta = base / "PDF Split Certificates"
    try:
        ruta.mkdir(parents=True, exist_ok=True)
        return ruta
    except OSError:
        return base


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

