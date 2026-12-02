"""Diálogos nativos del sistema para elegir PDF y carpetas (sin dependencias).

Devuelven rutas reales, que es lo que permite guardar los certificados junto al
PDF original. En Windows se usa PowerShell (siempre presente); en macOS
AppleScript; en Linux zenity/kdialog y, si no hay, tkinter.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

ES_WINDOWS = os.name == "nt"
ES_MACOS = sys.platform == "darwin"


def _ejecutar(orden: List[str], entrada: Optional[str] = None) -> Optional[str]:
    try:
        proceso = subprocess.run(
            orden, input=entrada, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=600,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if ES_WINDOWS else 0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proceso.returncode != 0:
        return None
    return proceso.stdout


# --- Windows ----------------------------------------------------------------
_PS_ARCHIVOS = r"""
Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$dialogo = New-Object System.Windows.Forms.OpenFileDialog
$dialogo.Title = "Elige los PDF de certificados"
$dialogo.Filter = "PDF (*.pdf)|*.pdf"
$dialogo.Multiselect = $true
$dialogo.CheckFileExists = $true
if ($dialogo.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
  foreach ($archivo in $dialogo.FileNames) { Write-Output $archivo }
}
"""

_PS_CARPETA = r"""
Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$dialogo = New-Object System.Windows.Forms.FolderBrowserDialog
$dialogo.Description = "Elige la carpeta donde guardar los certificados"
if ($dialogo.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
  Write-Output $dialogo.SelectedPath
}
"""


def _powershell(script: str) -> Optional[str]:
    return _ejecutar(["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
                      "-Command", script])


# --- macOS ------------------------------------------------------------------
_OSA_ARCHIVOS = '''
set salida to ""
try
  set archivos to choose file with prompt "Elige los PDF de certificados" with multiple selections allowed ¬
    of type {"public.pdf"}
  repeat with a in archivos
    set salida to salida & (POSIX path of a) & linefeed
  end repeat
end try
return salida
'''

_OSA_CARPETA = '''
try
  set carpeta to choose folder with prompt "Elige la carpeta donde guardar los certificados"
  return POSIX path of carpeta
end try
return ""
'''


def _osascript(script: str) -> Optional[str]:
    return _ejecutar(["osascript", "-e", script])


# --- Linux ------------------------------------------------------------------
def _zenity(argumentos: List[str]) -> Optional[str]:
    if not shutil.which("zenity"):
        return None
    return _ejecutar(["zenity"] + argumentos)


def _kdialog(argumentos: List[str]) -> Optional[str]:
    if not shutil.which("kdialog"):
        return None
    return _ejecutar(["kdialog"] + argumentos)


def _tk_archivos() -> Optional[str]:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None
    raiz = tk.Tk()
    raiz.withdraw()
    try:
        rutas = filedialog.askopenfilenames(title="Elige los PDF de certificados",
                                            filetypes=[("PDF", "*.pdf")])
    finally:
        raiz.destroy()
    return "\n".join(rutas)


def _tk_carpeta() -> Optional[str]:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None
    raiz = tk.Tk()
    raiz.withdraw()
    try:
        return filedialog.askdirectory(title="Elige la carpeta de salida")
    finally:
        raiz.destroy()


# --- API --------------------------------------------------------------------
def elegir_pdfs() -> Optional[List[Path]]:
    """Muestra el diálogo del sistema y devuelve las rutas elegidas.

    ``None`` si el usuario cancela y ``[]`` si no hay forma de mostrar diálogo.
    """
    salida: Optional[str] = None
    if ES_WINDOWS:
        salida = _powershell(_PS_ARCHIVOS)
    elif ES_MACOS:
        salida = _osascript(_OSA_ARCHIVOS)
    else:
        salida = _zenity(["--file-selection", "--multiple", "--separator=\n",
                          "--title=Elige los PDF de certificados",
                          "--file-filter=PDF (*.pdf) | *.pdf"])
        if salida is None:
            salida = _kdialog(["--getopenfilename", str(Path.home()),
                               "PDF (*.pdf)", "--multiple", "--separate-output"])
        if salida is None:
            salida = _tk_archivos()
    if salida is None:
        return []
    rutas = [Path(linea.strip()) for linea in salida.splitlines() if linea.strip()]
    return [r for r in rutas if r.suffix.lower() == ".pdf" and r.is_file()]


def elegir_carpeta(inicial: Optional[Path] = None) -> Optional[Path]:
    """Diálogo de carpeta; ``None`` si se cancela o no hay diálogo disponible."""
    salida: Optional[str] = None
    inicial = inicial or Path.home()
    if ES_WINDOWS:
        salida = _powershell(_PS_CARPETA)
    elif ES_MACOS:
        salida = _osascript(_OSA_CARPETA)
    else:
        salida = _zenity(["--file-selection", "--directory",
                          "--title=Elige la carpeta de salida"])
        if salida is None:
            salida = _kdialog(["--getexistingdirectory", str(inicial),
                               "Elige la carpeta de salida"])
        if salida is None:
            salida = _tk_carpeta()
    if not salida:
        return None
    ruta = Path(salida.strip())
    return ruta if ruta.is_dir() else None


def disponible() -> bool:
    """Indica si hay algún diálogo nativo disponible."""
    if ES_WINDOWS:
        return shutil.which("powershell.exe") is not None or shutil.which("powershell") is not None
    if ES_MACOS:
        return shutil.which("osascript") is not None
    return bool(shutil.which("zenity") or shutil.which("kdialog")) or _tk_disponible()


def _tk_disponible() -> bool:
    try:
        import tkinter  # noqa: F401
        return True
    except Exception:
        return False
