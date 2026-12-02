"""Compila la versión portable de "Split Certificates PDF" en el sistema actual.

PyInstaller NO compila para otros sistemas: hay que ejecutar este script en
Windows, en macOS y en Linux para obtener los tres artefactos (o usar el flujo
de GitHub Actions incluido en build/github-workflow-build.yml).

Uso:
    py build.py            (Windows)
    python3 build.py       (macOS / Linux)

Genera en ./dist:
    Windows : "Split_Certificates_PDF.exe"  (un solo archivo, sin Python)
    macOS   : binario "Split Certificates PDF" + "Split Certificates PDF.app"
    Linux   : binario "Split Certificates PDF" + .tar.gz
"""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
APP = RAIZ / "split_certificates_pdf.py"
DIST = RAIZ / "dist"
TRABAJO = RAIZ / "build"
NOMBRE = "Split_Certificates_PDF"


def ejecutar(orden, **kw):
    print("+", " ".join(str(x) for x in orden))
    subprocess.run([str(x) for x in orden], check=True, **kw)


def asegurar_pyinstaller():
    if shutil.which("pyinstaller") or _modulo_instalado("PyInstaller"):
        return
    print("Instalando PyInstaller...")
    ejecutar([sys.executable, "-m", "pip", "install", "--upgrade", "pyinstaller"])


def _modulo_instalado(nombre):
    try:
        __import__(nombre)
        return True
    except ImportError:
        return False


def pyinstaller(extra):
    base = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--console",
        "--distpath", DIST, "--workpath", TRABAJO / "work", "--specpath", TRABAJO,
        "--name", NOMBRE,
        APP,
    ]
    # Interfaz web: se incluye dentro del ejecutable.
    web = RAIZ / "separador" / "web"
    for recurso in ("index.html", "app.css", "app.js", "favicon.svg"):
        base += ["--add-data", "%s%s%s" % (web / recurso, os.pathsep, "separador/web")]
    idiomas = web / "idiomas"
    if idiomas.is_dir():
        base += ["--add-data", "%s%s%s" % (idiomas, os.pathsep, "separador/web/idiomas")]
    ejecutar(base + extra)


def main():
    asegurar_pyinstaller()
    sistema = platform.system()
    DIST.mkdir(exist_ok=True)
    icono_ico = RAIZ / "assets" / "split_certificates_pdf.ico"
    version_txt = RAIZ / "assets" / "version_info.txt"
    extra = []
    if sistema == "Windows":
        if icono_ico.exists():
            extra += ["--icon", str(icono_ico)]
        if version_txt.exists():
            extra += ["--version-file", str(version_txt)]
    elif sistema == "Darwin":
        icono_icns = RAIZ / "assets" / "split_certificates_pdf.icns"
        if icono_icns.exists():
            extra += ["--icon", str(icono_icns)]
    pyinstaller(extra)

    if sistema == "Windows":
        exe = DIST / (NOMBRE + ".exe")
        print("\nListo:", exe)
    elif sistema == "Darwin":
        binario = DIST / NOMBRE
        print("\nListo:", binario)
        print("Para un .app nativo: pyinstaller --onefile --windowed ... (ver LEEME)")
    else:
        binario = DIST / NOMBRE
        os.chmod(binario, 0o755)
        archivo = shutil.make_archive(str(DIST / "split-certificates-pdf-linux"), "gztar", DIST, NOMBRE)
        print("\nListo:", binario, "y", archivo)


if __name__ == "__main__":
    main()

