"""Comprueba que cada PDF generado se ve EXACTAMENTE igual que su página del
PDF original, usando el motor de PDF de Windows (Windows.Data.Pdf) como
tercero independiente: renderiza ambos a PNG y compara los bytes.

Uso:  python tests/verificar_render.py [carpeta_de_pdfs]
Requiere Windows 10/11 y PowerShell 5.1.
"""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "pdf_split_certificates.py"
RENDER = Path(__file__).resolve().parent / "render_winrt.ps1"


def render(pdf, png, pagina=0):
    p = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-File", str(RENDER), "-Pdf", str(pdf), "-OutPng", str(png),
                        "-Page", str(pagina)],
                       capture_output=True, text=True, timeout=180)
    if p.returncode != 0 or not Path(png).exists():
        raise RuntimeError("no se pudo renderizar %s: %s" % (pdf, p.stderr[-300:]))
    return hashlib.sha256(Path(png).read_bytes()).hexdigest()


def main():
    carpeta_pdfs = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / ".tmp" / "pdfs"
    temporales = RAIZ / ".tmp" / "render_tmp"
    shutil.rmtree(temporales, ignore_errors=True)
    temporales.mkdir(parents=True, exist_ok=True)
    fallos = 0
    probados = 0
    try:
        for pdf in sorted(carpeta_pdfs.glob("*.pdf")):
            if pdf.stem == "cifrado":
                continue
            salida = temporales / ("sal_" + pdf.stem)
            p = subprocess.run([sys.executable, str(SCRIPT), str(pdf), "-o", str(salida),
                                "--sin-verificar"], capture_output=True, timeout=300)
            if p.returncode != 0:
                print("ERROR  %s: la separación falló (%s)"
                      % (pdf.name, p.stderr.decode("utf-8", "replace")[-300:]))
                fallos += 1
                continue
            registro = (salida / "_registro.csv")
            filas = registro.read_text(encoding="utf-8-sig").splitlines()[1:]
            for fila in filas:
                pagina, _, archivo, _ = fila.split(";")
                pagina = int(pagina)
                try:
                    h1 = render(salida / archivo, temporales / ("a_%s_%s.png" % (pdf.stem, pagina)))
                    h2 = render(pdf, temporales / ("b_%s_%s.png" % (pdf.stem, pagina)),
                                pagina - 1)
                except Exception as e:
                    print("ERROR  %s p%d: %s" % (pdf.name, pagina, e))
                    fallos += 1
                    continue
                probados += 1
                if h1 != h2:
                    fallos += 1
                    print("DISTINTO %s p%d -> %s" % (pdf.name, pagina, archivo))
                else:
                    print("igual    %s p%d -> %s" % (pdf.name, pagina, archivo))
    finally:
        shutil.rmtree(temporales, ignore_errors=True)
    print("\n%d páginas renderizadas, %d diferencias" % (probados, fallos))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
