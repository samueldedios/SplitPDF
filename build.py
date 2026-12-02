"""Compila la versión portable de "PDF Split Certificates" en el sistema actual.

PyInstaller NO compila para otros sistemas: hay que ejecutar este script en
Windows, en macOS y en Linux para obtener los tres artefactos (o usar el flujo
de GitHub Actions incluido en .github/workflows/build.yml).

Uso:
    py build.py              (Windows)   -> un solo archivo .exe
    py build.py --carpeta    (Windows)   -> carpeta portable + ZIP (menos avisos
                                           de antivirus: no se autoextrae)
    python3 build.py         (macOS / Linux)

Genera en ./dist:
    Windows : "PDF-Split_Certificates.exe" (un solo archivo, sin Python)
              "PDF-Split_Certificates-portable.zip" con --carpeta
    macOS   : binario "PDF-Split_Certificates"
    Linux   : binario "PDF-Split_Certificates" + .tar.gz
"""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
APP = RAIZ / "pdf_split_certificates.py"
DIST = RAIZ / "dist"
TRABAJO = RAIZ / "build"
NOMBRE = "PDF-Split_Certificates"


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


def pyinstaller(extra, en_carpeta=False):
    base = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--console",
        "--onedir" if en_carpeta else "--onefile",
        "--distpath", DIST, "--workpath", TRABAJO / "work", "--specpath", TRABAJO,
        "--name", NOMBRE,
        APP,
    ]
    # Interfaz web: se incluye dentro del ejecutable.
    web = RAIZ / "separador" / "web"
    for recurso in ("index.html", "app.css", "app.js", "favicon.svg", "favicon.png",
                "inter.woff2", "inter-OFL.txt"):
        base += ["--add-data", "%s%s%s" % (web / recurso, os.pathsep, "separador/web")]
    idiomas = web / "idiomas"
    if idiomas.is_dir():
        base += ["--add-data", "%s%s%s" % (idiomas, os.pathsep, "separador/web/idiomas")]
    ejecutar(base + extra)


def empaquetar_carpeta():
    """Comprime la carpeta portable para distribuirla en un ZIP."""
    origen = DIST / NOMBRE
    if not origen.is_dir():
        raise SystemExit("No existe la carpeta %s" % origen)
    destino = DIST / (NOMBRE + "-portable")
    archivo = shutil.make_archive(str(destino), "zip", DIST, NOMBRE)
    print("\nCarpeta portable:", origen)
    print("ZIP:", archivo)
    return archivo


def main():
    en_carpeta = "--carpeta" in sys.argv
    asegurar_pyinstaller()
    sistema = platform.system()
    DIST.mkdir(exist_ok=True)
    icono_ico = RAIZ / "assets" / "pdf_split_certificates.ico"
    version_txt = RAIZ / "assets" / "version_info.txt"
    extra = []
    if sistema == "Windows":
        if icono_ico.exists():
            extra += ["--icon", str(icono_ico)]
        if version_txt.exists():
            extra += ["--version-file", str(version_txt)]
    elif sistema == "Darwin":
        icono_icns = RAIZ / "assets" / "pdf_split_certificates.icns"
        if icono_icns.exists():
            extra += ["--icon", str(icono_icns)]
    pyinstaller(extra, en_carpeta=en_carpeta)

    if sistema == "Windows":
        exe = DIST / (NOMBRE + ".exe")
        print("\nListo:", exe)
        if en_carpeta:
            empaquetar_carpeta()
    elif sistema == "Darwin":
        binario = DIST / NOMBRE
        print("\nListo:", binario)
        print("Para un .app nativo: pyinstaller --windowed ... (ver docs/ejecutables.md)")
    else:
        binario = DIST / NOMBRE
        os.chmod(binario, 0o755)
        archivo = shutil.make_archive(str(DIST / "pdf-split-certificates-linux"), "gztar", DIST, NOMBRE)
        print("\nListo:", binario, "y", archivo)


if __name__ == "__main__":
    main()
