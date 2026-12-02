"""Interfaz de consola y lanzador de la interfaz web."""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path
from typing import List, Optional

from . import __version__, ventanas
from .errores import Explicacion, explicar
from .pdf.lector import PDFError
from .servicio import Opciones, Resultado, separar_pdf

DESCRIPCION = ("Separa un PDF de certificados (una página por certificado) en un PDF por "
               "participante, con nombres de archivo sin espacios ni guiones.\n"
               "Sin argumentos abre la interfaz gráfica en el navegador.")


def configurar_consola() -> None:
    """Evita que un carácter no representable tumbe el programa en consolas viejas."""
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
        return "PDF Split Certificates"
    return "pdf_split_certificates.py"


def crear_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog=nombre_programa(), description=DESCRIPCION,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("pdf", type=Path, nargs="*", help="PDF(s) de entrada")
    ap.add_argument("-o", "--salida", type=Path, help="Carpeta de salida (defecto: <pdf>_separados)")
    ap.add_argument("--prefijo", default="", help='Texto antes del nombre. Ej: "Certificado - "')
    ap.add_argument("--sufijo", default="", help='Texto después del nombre. Ej: " - Taller 2026"')
    ap.add_argument("--separador", default="_", choices=["_", ".", ""],
                    help="_ (defecto) | . | \"\" (pegado, sin separador)")
    ap.add_argument("--sin-acentos", action="store_true",
                    help="Quita las tildes y la ñ de los nombres de archivo (Perez, Munoz)")
    ap.add_argument("--mayusculas", choices=["auto", "igual", "titulo", "titulo_suave", "mayus"],
                    default="auto",
                    help="auto (defecto): MAYÚSCULAS -> Titulo; igual; titulo; titulo_suave; mayus")
    ap.add_argument("--patron", help='Regex con un grupo para el nombre. Ej: "otorga a:?\\s*(.+)"')
    ap.add_argument("--linea", type=int, help="Usar la línea N del texto como nombre (1 = primera)")
    ap.add_argument("--nombres", type=Path, help=".txt o .csv con los nombres en orden de páginas")
    ap.add_argument("--paginas", help='Solo estas páginas. Ej: "1-10,15"')
    ap.add_argument("--lista-envio", type=Path,
                    help="Crea un CSV (Correo;Nombre;Archivo) listo para Enviar-Certificados")
    ap.add_argument("--vista-previa", action="store_true", help="Solo mostrar nombres, sin crear archivos")
    ap.add_argument("--debug", action="store_true", help="Mostrar el texto extraído de cada página")
    ap.add_argument("--sin-verificar", action="store_true",
                    help="No revisar los PDF generados (más rápido)")
    ap.add_argument("--sobrescribir", action="store_true",
                    help="Reemplaza los PDF que ya existían con el mismo nombre (por defecto "
                         "se guardan como Nombre(2).pdf)")
    ap.add_argument("--web", action="store_true",
                    help="Abrir la interfaz gráfica (por defecto en ventana propia)")
    ap.add_argument("--navegador", action="store_true",
                    help="Forzar la apertura en el navegador en vez de la ventana propia")
    ap.add_argument("--puerto", type=int, default=0,
                    help="Puerto de la interfaz web (0 = elegir uno libre)")
    ap.add_argument("--sin-navegador", action="store_true",
                    help="No abrir ninguna ventana (solo mostrar la dirección)")
    ap.add_argument("--tamano", default="1160x800",
                    help="Tamaño de la ventana propia, por ejemplo 1160x800")
    ap.add_argument("--version", action="version", version="%(prog)s " + __version__)
    return ap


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


def _lineas_resumen(resultados: List[Resultado], avisos: List[str],
                    errores: int) -> List[str]:
    lineas: List[str] = []
    for res in resultados:
        lineas.append("%s: %d páginas → %s" % (res.pdf.name, res.procesadas, res.carpeta))
        if res.sin_nombre:
            lineas.append("   %d página(s) sin nombre (quedaron como pagina_NNN). "
                          "Prueba --debug o --nombres." % res.sin_nombre)
    if avisos:
        lineas.append("")
        lineas.append("AVISOS:")
        lineas.extend(" • %s" % aviso for aviso in avisos)
    if errores:
        lineas.append("")
        lineas.append("%d archivo(s) con error." % errores)
    return lineas


def _resumen(resultados: List[Resultado], avisos: List[str], errores: int) -> None:
    print("")
    for linea in _lineas_resumen(resultados, avisos, errores):
        print(linea)


def _ventana_final(resultados: List[Resultado], avisos: List[str], errores: int,
                   fallos: List[Explicacion]) -> None:
    """Resumen final en una ventana nativa (una sola ventana, sin consola)."""
    idioma = ventanas.idioma_del_sistema()
    titulo = "PDF Split Certificates"
    if not resultados and errores:
        primera = fallos[0]
        texto = [primera.causa, "", "¿Qué hacer?", primera.solucion]
        for otra in fallos[1:]:
            texto += ["", "• %s" % otra.titulo]
        ventanas.mensaje("%s · %s" % (titulo, primera.titulo), "\n".join(texto), "error")
        return
    generados = sum(res.procesadas for res in resultados)
    lineas = _lineas_resumen(resultados, avisos, errores)
    if errores and fallos:
        lineas += ["", "Qué pasó con los archivos con error:"]
        for fallo in fallos:
            lineas.append("• %s: %s" % (fallo.titulo, fallo.solucion))
    cabecera = "%d PDF generados" % generados if idioma == "es" else "%d PDFs generated"
    ventanas.mensaje("%s · %s" % (titulo, cabecera),
                     "\n".join(lineas), "aviso" if errores else "info")


def _tamano(texto: str) -> tuple:
    try:
        ancho, alto = texto.lower().split("x")
        return max(820, int(ancho)), max(560, int(alto))
    except (ValueError, AttributeError):
        return 1160, 800


def _vigilar_ventana(servidor, proceso) -> None:
    """Cierra el servidor cuando se cierra la ventana propia."""
    try:
        proceso.wait()
    except Exception:
        return
    import time
    time.sleep(1.0)
    if getattr(servidor, "consultas", 0) > 0:
        servidor.detener()


def lanzar_interfaz(args: argparse.Namespace) -> int:
    """Abre la interfaz local: ventana de aplicación propia o navegador."""
    import threading
    import webbrowser

    from .web.servidor import ServidorWeb

    try:
        servidor = ServidorWeb(puerto=max(0, args.puerto or 0),
                               abrir_navegador=False,
                               registro=lambda texto: print(texto, flush=True))
    except RuntimeError as e:
        if getattr(sys, "frozen", False):
            ventanas.explicar_y_mostrar(e, ventanas.idioma_del_sistema())
        else:
            print("ERROR: %s" % e)
        return 1
    servidor.iniciar()
    # Espera a que el puerto responda antes de abrir la ventana (evita carreras).
    import socket
    import time as _time
    for _ in range(30):
        try:
            with socket.create_connection(("127.0.0.1", servidor.puerto), timeout=0.3):
                break
        except OSError:
            _time.sleep(0.1)

    modo, proceso = "navegador", None
    if not args.sin_navegador and not args.navegador:
        from .escritorio import abrir_ventana, nombre_motor

        abierta, proceso = abrir_ventana(servidor.url_ventana,
                                         _tamano(args.tamano), espera=1.5)
        if abierta:
            modo = "ventana"
            print("  Ventana propia abierta con %s." % (nombre_motor() or "el motor web"),
                  flush=True)
    if modo == "navegador" and not args.sin_navegador:
        try:
            webbrowser.open(servidor.url)
        except Exception:
            pass
        print("  Se abre en tu navegador.", flush=True)

    print("  Para terminar, cierra esta ventana o pulsa Ctrl+C.", flush=True)
    # Una sola ventana: si la interfaz se abrió, se oculta la consola del .exe.
    if getattr(sys, "frozen", False) and not args.sin_navegador:
        ventanas.esconder_consola()
    if proceso is not None:
        threading.Thread(target=_vigilar_ventana, args=(servidor, proceso),
                         daemon=True).start()
    try:
        servidor.servir_para_siempre()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.detener()
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    configurar_consola()
    args = crear_parser().parse_args(argv)
    avisos: List[str] = []
    pdfs = list(args.pdf)
    if args.web or not pdfs:
        if pdfs:
            print("Con --web se ignora la lista de PDF: añádelos desde la interfaz.")
        return lanzar_interfaz(args)

    for ruta in pdfs:
        if not ruta.is_file():
            print("No se encontró el archivo: %s" % ruta)
            if getattr(sys, "frozen", False):
                ventanas.explicar_y_mostrar(FileNotFoundError(str(ruta)),
                                            ventanas.idioma_del_sistema())
            return 1

    opciones = opciones_desde_argumentos(args, varios=len(pdfs) > 1)
    if args.nombres and len(pdfs) > 1:
        avisos.append("--nombres se aplicará solo al primer PDF.")
    if args.linea and (args.patron or args.nombres):
        avisos.append("--linea se ignora si usas --patron o --nombres.")

    resultados: List[Resultado] = []
    fallos: List[Explicacion] = []
    errores = 0
    for indice, ruta in enumerate(pdfs):
        opciones_pdf = opciones
        try:
            if indice > 0 and opciones.nombres:
                opciones_pdf = replace(opciones, nombres=None)
            resultados.append(separar_pdf(ruta, opciones_pdf, avisos))
        except PDFError as e:
            errores += 1
            fallos.append(explicar(e, ventanas.idioma_del_sistema()))
            print("ERROR en %s: %s" % (ruta.name, e))
        except Exception as e:  # noqa: BLE001 - un PDF raro no debe tumbar la app
            errores += 1
            fallos.append(explicar(e, ventanas.idioma_del_sistema()))
            print("ERROR inesperado en %s: %s" % (ruta.name, e))

    if not args.vista_previa:
        _resumen(resultados, avisos, errores)
        if getattr(sys, "frozen", False) and ventanas.disponible():
            _ventana_final(resultados, avisos, errores, fallos)

    return 1 if errores else 0


def cli() -> None:
    """Punto de entrada de consola (también para el .exe y console_scripts).

    En el ejecutable el resumen y los errores se muestran en ventanas, así que
    no se espera a que el usuario pulse Enter.
    """
    sys.exit(main())
