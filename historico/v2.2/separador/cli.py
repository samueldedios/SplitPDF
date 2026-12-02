"""Interfaz de consola: argumentos, mensajes y ventanas de diÃ¡logo."""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path
from typing import List, Optional, Tuple

from . import __version__
from .pdf.lector import PDFError
from .plataforma import ES_LINUX, abrir_carpeta
from .servicio import Opciones, Resultado, separar_pdf

DESCRIPCION = ("Separa un PDF de certificados (una pÃ¡gina por certificado) en un PDF por "
               "participante, con nombres de archivo sin espacios ni guiones.")


def configurar_consola() -> None:
    """Evita que un carÃ¡cter no representable tumbe el programa en consolas viejas."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            if (flujo.encoding or "").lower() in ("ascii", "ansi_x3.4-1968", "us-ascii"):
                flujo.reconfigure(encoding="utf-8", errors="replace")
            else:
                flujo.reconfigure(errors="replace")
        except Exception:
            pass


def nombre_programa() -> str:
    if getattr(sys, "frozen", False):
        return "Separar certificados"
    return "separar_certificados.py"


def crear_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog=nombre_programa(), description=DESCRIPCION,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("pdf", type=Path, nargs="*", help="PDF(s) de entrada")
    ap.add_argument("-o", "--salida", type=Path, help="Carpeta de salida (defecto: <pdf>_separados)")
    ap.add_argument("--prefijo", default="", help='Texto antes del nombre. Ej: "Certificado - "')
    ap.add_argument("--sufijo", default="", help='Texto despuÃ©s del nombre. Ej: " - Taller 2026"')
    ap.add_argument("--separador", default="_", choices=["_", ".", ""],
                    help="_ (defecto) | . | \"\" (pegado, sin separador)")
    ap.add_argument("--sin-acentos", action="store_true",
                    help="Quita las tildes y la Ã± de los nombres de archivo (Perez, Munoz)")
    ap.add_argument("--mayusculas", choices=["auto", "igual", "titulo", "titulo_suave", "mayus"],
                    default="auto",
                    help="auto (defecto): MAYÃšSCULAS -> Titulo; igual; titulo; titulo_suave; mayus")
    ap.add_argument("--patron", help='Regex con un grupo para el nombre. Ej: "otorga a:?\\s*(.+)"')
    ap.add_argument("--linea", type=int, help="Usar la lÃ­nea N del texto como nombre (1 = primera)")
    ap.add_argument("--nombres", type=Path, help=".txt o .csv con los nombres en orden de pÃ¡ginas")
    ap.add_argument("--paginas", help='Solo estas pÃ¡ginas. Ej: "1-10,15"')
    ap.add_argument("--lista-envio", type=Path,
                    help="Crea un CSV (Correo;Nombre;Archivo) listo para Enviar-Certificados")
    ap.add_argument("--vista-previa", action="store_true", help="Solo mostrar nombres, sin crear archivos")
    ap.add_argument("--debug", action="store_true", help="Mostrar el texto extraÃ­do de cada pÃ¡gina")
    ap.add_argument("--sin-verificar", action="store_true",
                    help="No revisar los PDF generados (mÃ¡s rÃ¡pido)")
    ap.add_argument("--sobrescribir", action="store_true",
                    help="Reemplaza los PDF que ya existÃ­an con el mismo nombre (por defecto "
                         "se guardan como Nombre(2).pdf)")
    ap.add_argument("--version", action="version", version="%(prog)s " + __version__)
    return ap


def modo_ventana() -> Tuple[List[Path], object]:
    """Doble clic sin argumentos: elegir el PDF con una ventana."""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except Exception:
        print("No estÃ¡ disponible la ventana para elegir archivos (tkinter).")
        if ES_LINUX:
            print("En Linux instÃ¡lalo con:  sudo apt install python3-tk   "
                  "(o el equivalente de tu distribuciÃ³n).")
        print("Mientras tanto, indica la ruta del PDF a mano.")
        ruta = input("Ruta del PDF de certificados: ").strip().strip('"')
        return ([Path(ruta)] if ruta else []), None
    raiz = tk.Tk()
    raiz.withdraw()
    rutas = filedialog.askopenfilenames(title="Elige el PDF (o varios) de certificados",
                                        filetypes=[("PDF", "*.pdf"), ("Todos", "*.*")])
    return [Path(r) for r in rutas], messagebox


def opciones_desde_argumentos(args: argparse.Namespace, varios: bool) -> Opciones:
    return Opciones(
        salida=args.salida,
        prefijo=args.prefijo,
        sufijo=args.sufijo,
        separador=args.separador,
        sin_acentos=args.sin_acentos,
        mayusculas=args.mayusculas,
        patron=args.patron,
        linea=args.linea,
        nombres=args.nombres,
        paginas=args.paginas,
        lista_envio=args.lista_envio,
        vista_previa=args.vista_previa,
        debug=args.debug,
        verificar=not args.sin_verificar,
        sobrescribir=args.sobrescribir,
        varios=varios,
    )


def _resumen(resultados: List[Resultado], avisos: List[str], errores: int) -> None:
    print("")
    for res in resultados:
        print("%s: %d pÃ¡ginas -> %s" % (res.pdf.name, res.procesadas, res.carpeta))
        if res.sin_nombre:
            print("   %d pÃ¡gina(s) sin nombre (quedaron como pagina_NNN). "
                  "Prueba --debug o --nombres." % res.sin_nombre)
    if avisos:
        print("\nAVISOS:")
        for aviso in avisos:
            print(" - %s" % aviso)
    if errores:
        print("\n%d archivo(s) con error." % errores)


def main(argv: Optional[List[str]] = None) -> int:
    configurar_consola()
    args = crear_parser().parse_args(argv)
    avisos: List[str] = []
    msg = None
    pdfs = list(args.pdf)
    if not pdfs:
        pdfs, msg = modo_ventana()
        if not pdfs:
            return 0

    for ruta in pdfs:
        if not ruta.is_file():
            print("No se encontrÃ³ el archivo: %s" % ruta)
            return 1

    opciones = opciones_desde_argumentos(args, varios=len(pdfs) > 1)
    if args.nombres and len(pdfs) > 1:
        avisos.append("--nombres se aplicarÃ¡ solo al primer PDF.")
    if args.linea and (args.patron or args.nombres):
        avisos.append("--linea se ignora si usas --patron o --nombres.")

    resultados: List[Resultado] = []
    errores = 0
    for indice, ruta in enumerate(pdfs):
        opciones_pdf = opciones
        try:
            if indice > 0 and opciones.nombres:
                opciones_pdf = replace(opciones, nombres=None)
            resultados.append(separar_pdf(ruta, opciones_pdf, avisos))
        except PDFError as e:
            errores += 1
            print("ERROR en %s: %s" % (ruta.name, e))
            if msg:
                msg.showerror("Separar certificados", "%s\n\n%s" % (ruta.name, e))
        except Exception as e:  # noqa: BLE001 - un PDF raro no debe tumbar la app
            errores += 1
            print("ERROR inesperado en %s: %s" % (ruta.name, e))
            if msg:
                msg.showerror("Separar certificados", "%s\n\n%s" % (ruta.name, e))

    if not args.vista_previa:
        _resumen(resultados, avisos, errores)
        if msg and resultados:
            texto = "\n".join("%s: %d PDF en %s" % (r.pdf.name, r.procesadas, r.carpeta)
                              for r in resultados)
            if any(r.sin_nombre for r in resultados):
                texto += "\n\nHay pÃ¡ginas sin nombre detectado (pagina_NNN)."
            msg.showinfo("Separar certificados", texto)
            abrir_carpeta(resultados[0].carpeta)

    return 1 if errores else 0


def cli() -> None:
    """Punto de entrada de consola (tambiÃ©n para el .exe y console_scripts)."""
    codigo = main()
    if getattr(sys, "frozen", False):
        try:
            if sys.stdin is not None and sys.stdin.isatty():
                input("\nPresione Enter para cerrar...")
        except Exception:
            pass
    sys.exit(codigo)

