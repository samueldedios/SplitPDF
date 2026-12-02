"""Interfaz web local: un servidor HTTP mínimo (biblioteca estándar) que sirve
una página HTML/CSS/JS y ejecuta el separador desde el navegador.

No necesita instalar nada: se abre en el navegador del sistema, escucha solo en
127.0.0.1, exige un token de sesión y no sale a internet.
"""
from __future__ import annotations

import csv
import io
import json
import os
import secrets
import shutil
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
import zipfile
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

from .. import __version__, preferencias
from ..errores import codigo_de
from ..novedades import novedades
from ..pdf.lector import PDF, PDFError
from ..plataforma import carpeta_salida_por_defecto
from ..servicio import Opciones, separar_pdf

MAX_SUBIDA = 300 * 1024 * 1024          # 300 MB por PDF
MAX_ENTRADAS = 50
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
    ".ico": "image/x-icon",
}
IDIOMAS = ("es", "en", "pt")


def carpeta_de_trabajo() -> Path:
    """Carpeta temporal (configurable con SEPARADOR_TMP)."""
    base = os.environ.get("SEPARADOR_TMP") or os.path.join(tempfile.gettempdir(),
                                                           "pdf-split-certificates")
    ruta = Path(base)
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def _leer_recurso(nombre: str) -> bytes:
    """Lee un archivo de la interfaz (funciona también dentro del .exe)."""
    candidatos = [Path(__file__).resolve().parent / nombre]
    empaquetado = getattr(sys, "_MEIPASS", "")
    if empaquetado:
        candidatos.append(Path(empaquetado) / "separador" / "web" / nombre)
    for ruta in candidatos:
        if ruta.is_file():
            return ruta.read_bytes()
    raise FileNotFoundError(nombre)


@dataclass
class Entrada:
    """Un PDF a procesar (subido o elegido del disco)."""

    id: str
    nombre: str
    ruta: Path
    paginas: int = 0
    tamano: int = 0
    local: bool = False
    carpeta_salida: Optional[Path] = None

    def json(self) -> dict:
        datos = {"id": self.id, "nombre": self.nombre, "paginas": self.paginas,
                 "tamano": self.tamano, "local": self.local}
        if self.local:
            datos["ruta"] = str(self.ruta)
            datos["carpeta"] = str(self.ruta.parent)
        return datos


@dataclass
class Trabajo:
    """Una ejecución completa: uno o varios PDF y sus resultados."""

    id: str
    carpeta: Path
    entradas: List[Entrada] = field(default_factory=list)
    opciones: Opciones = field(default_factory=Opciones)
    estado: str = "pendiente"            # pendiente | procesando | listo | error
    eventos: List[dict] = field(default_factory=list)
    condicion: threading.Condition = field(default_factory=threading.Condition)
    resultado: List[dict] = field(default_factory=list)
    avisos: List[str] = field(default_factory=list)
    error: str = ""
    zip: Optional[Path] = None
    total_paginas: int = 0
    hechas: int = 0
    local: bool = False
    misma_carpeta: bool = False
    inicio: float = 0.0
    fin: float = 0.0

    def agregar(self, tipo: str, **datos) -> None:
        with self.condicion:
            self.eventos.append(dict(tipo=tipo, **datos))
            self.condicion.notify_all()

    def resumen(self) -> dict:
        peso = sum(r.get("peso", 0) for r in self.resultado)
        segundos = round((self.fin or 0) - (self.inicio or 0), 1) if self.inicio else 0
        return {
            "id": self.id,
            "estado": self.estado,
            "error": self.error,
            "paginas": self.total_paginas,
            "procesadas": self.hechas,
            "generados": len(self.resultado),
            "peso_total": peso,
            "segundos": max(0, segundos),
            "avisos": self.avisos,
            "local": self.local,
            "archivos": [{"archivo": r["archivo"], "nombre": r["nombre"],
                          "metodo": r["metodo"], "pestana": r["pestana"],
                          "carpeta": r.get("carpeta", ""),
                          "peso": r.get("peso", 0),
                          "pagina": r.get("pagina", 0)}
                         for r in self.resultado],
            "zip": bool(self.zip),
            "carpeta": self.resultado[0].get("carpeta", "") if self.resultado else "",
        }


class _ServidorHTTP(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        """Silencia los cortes normales del navegador (recarga, cierre de pestaña)."""
        error = sys.exc_info()[1]
        if isinstance(error, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


class ServidorWeb:
    """Servidor local de la interfaz web."""

    def __init__(self, puerto: int = 0, abrir_navegador: bool = True,
                 registro=print) -> None:
        self.token = secrets.token_urlsafe(24)
        self.sala = carpeta_de_trabajo() / ("sala-" + uuid.uuid4().hex[:8])
        (self.sala / "subidas").mkdir(parents=True, exist_ok=True)
        (self.sala / "trabajos").mkdir(parents=True, exist_ok=True)
        self.entradas: Dict[str, Entrada] = {}
        self.trabajos: Dict[str, Trabajo] = {}
        self.rutas_permitidas: Dict[str, Entrada] = {}
        self.consultas = 0
        self.bloqueo = threading.Lock()
        self.registro = registro
        self.abrir_navegador = abrir_navegador
        self._detener = threading.Event()
        try:
            self.httpd = _ServidorHTTP(("127.0.0.1", puerto), _Manejador)
        except OSError as e:
            raise RuntimeError(
                "No se pudo abrir el puerto %s (%s). Prueba con --puerto 0."
                % (puerto or "automático", e)) from e
        self.httpd.daemon_threads = True
        self.httpd.app = self          # type: ignore[attr-defined]
        self.puerto = self.httpd.server_address[1]
        self.url = "http://127.0.0.1:%d/?t=%s" % (self.puerto, self.token)
        # Ruta propia para la ventana: evita el "&" en la URL al lanzar el navegador.
        self.url_ventana = "http://127.0.0.1:%d/escritorio?t=%s" % (self.puerto, self.token)

    # --- ciclo de vida ---------------------------------------------------
    def iniciar(self) -> str:
        self.hilo = threading.Thread(target=self.httpd.serve_forever, daemon=True,
                                     name="separador-web")
        self.hilo.start()
        self.registro("Interfaz web: %s" % self.url)
        if self.abrir_navegador:
            threading.Thread(target=self._abrir_navegador, daemon=True).start()
        return self.url

    def _abrir_navegador(self) -> None:
        time.sleep(0.4)
        try:
            webbrowser.open(self.url)
        except Exception:
            pass

    def servir_para_siempre(self) -> None:
        try:
            while not self._detener.wait(0.5):
                pass
        except KeyboardInterrupt:
            pass
        finally:
            self.detener()

    def detener(self) -> None:
        self._detener.set()
        try:
            self.httpd.shutdown()
        except Exception:
            pass
        try:
            self.httpd.server_close()
        except Exception:
            pass
        shutil.rmtree(self.sala, ignore_errors=True)

    # --- entradas --------------------------------------------------------
    def guardar_pdf(self, nombre: str, datos: bytes) -> Entrada:
        if not datos.startswith(b"%PDF"):
            raise ValueError("El archivo no parece un PDF.")
        if len(self.entradas) >= MAX_ENTRADAS:
            raise ValueError("Demasiados PDF a la vez (máximo %d)." % MAX_ENTRADAS)
        identificador = uuid.uuid4().hex[:12]
        ruta = self.sala / "subidas" / (identificador + ".pdf")
        ruta.write_bytes(datos)
        try:
            paginas = len(PDF(datos).pages())
        except PDFError:
            ruta.unlink(missing_ok=True)
            raise
        nombre = (nombre or "certificados.pdf").strip() or "certificados.pdf"
        if not nombre.lower().endswith(".pdf"):
            nombre += ".pdf"
        entrada = Entrada(id=identificador, nombre=nombre[:120], ruta=ruta,
                          paginas=paginas, tamano=len(datos))
        with self.bloqueo:
            self.entradas[identificador] = entrada
        return entrada

    def quitar_entrada(self, identificador: str) -> bool:
        with self.bloqueo:
            entrada = self.entradas.pop(identificador, None)
        if not entrada:
            return False
        entrada.ruta.unlink(missing_ok=True)
        return True

    # --- archivos locales (elegidos con el diálogo del sistema) -----------
    def registrar_rutas(self, rutas: List[Path]) -> List[Entrada]:
        """Valida PDF reales elegidos por el usuario y los recuerda para poder
        procesarlos después (solo se aceptan rutas de este diálogo)."""
        nuevas: List[Entrada] = []
        for ruta in rutas:
            ruta = Path(ruta).resolve()
            if ruta.suffix.lower() != ".pdf" or not ruta.is_file():
                continue
            pagina = len(PDF(ruta.read_bytes()).pages())
            entrada = Entrada(id=uuid.uuid4().hex[:12], nombre=ruta.name, ruta=ruta,
                              paginas=pagina, tamano=ruta.stat().st_size, local=True)
            with self.bloqueo:
                self.rutas_permitidas[str(ruta)] = entrada
            nuevas.append(entrada)
        return nuevas

    def salida_configurada(self) -> Optional[Path]:
        """Carpeta elegida por el usuario, si existe y admite escritura."""
        valor = preferencias.leer().get("salida") or ""
        if not valor:
            return None
        ruta = Path(valor)
        try:
            ruta.mkdir(parents=True, exist_ok=True)
            prueba = ruta / ".prueba-escritura"
            prueba.write_text("ok", encoding="utf-8")
            prueba.unlink()
        except OSError:
            return None
        return ruta

    def carpeta_para_abrir(self, ruta: str) -> Optional[Path]:
        """Devuelve la carpeta si pertenece a un trabajo o a un PDF registrado."""
        candidata = Path(ruta).resolve()
        for trabajo in self.trabajos.values():
            for fila in trabajo.resultado:
                if candidata == Path(fila["ruta"]).parent:
                    return candidata
        for entrada in self.rutas_permitidas.values():
            if candidata == entrada.ruta.parent:
                return candidata
        return None

    def _carpeta_de_salida(self, trabajo: Trabajo, indice: int) -> Path:
        entrada = trabajo.entradas[indice - 1]
        if not trabajo.local:
            # Archivo subido (arrastrado): el navegador no da la ruta original,
            # así que se guarda en una carpeta visible y permanente.
            base = self.salida_configurada() or carpeta_salida_por_defecto()
            return base / (Path(entrada.nombre).stem + "_separados")
        origen = entrada.ruta.parent
        if trabajo.misma_carpeta:
            return origen
        return origen / (entrada.ruta.stem + "_separados")

    # --- trabajos --------------------------------------------------------
    def crear_trabajo(self, ids: List[str], opciones: Opciones,
                      rutas: Optional[List[str]] = None,
                      misma_carpeta: bool = False,
                      nombres_pagina: Optional[dict] = None) -> Trabajo:
        opciones.validar()
        if nombres_pagina:
            opciones.nombres_pagina = nombres_pagina
        with self.bloqueo:
            if rutas:
                entradas = [self.rutas_permitidas[r] for r in rutas
                            if r in self.rutas_permitidas]
            else:
                entradas = [self.entradas[i] for i in ids if i in self.entradas]
        if not entradas:
            raise ValueError("Elige al menos un PDF." if rutas else "Sube al menos un PDF.")
        trabajo = Trabajo(id=uuid.uuid4().hex[:12],
                          carpeta=self.sala / "trabajos" / uuid.uuid4().hex[:12],
                          entradas=entradas, opciones=opciones,
                          total_paginas=sum(e.paginas for e in entradas),
                          local=bool(rutas), misma_carpeta=bool(misma_carpeta))
        trabajo.carpeta.mkdir(parents=True, exist_ok=True)
        trabajo.inicio = time.time()
        with self.bloqueo:
            self.trabajos[trabajo.id] = trabajo
        threading.Thread(target=self._ejecutar, args=(trabajo,), daemon=True,
                         name="trabajo-" + trabajo.id).start()
        return trabajo

    def vista_previa(self, ids: List[str], opciones: Opciones,
                     rutas: Optional[List[str]] = None) -> List[dict]:
        """Nombres detectados para cada página, sin escribir ningún archivo."""
        with self.bloqueo:
            if rutas:
                entradas = [self.rutas_permitidas[r] for r in rutas
                            if r in self.rutas_permitidas]
            else:
                entradas = [self.entradas[i] for i in ids if i in self.entradas]
        if not entradas:
            raise ValueError("No hay PDF que revisar.")
        paginas = []
        for entrada in entradas:
            copia = Opciones(
                salida=None, prefijo=opciones.prefijo, sufijo=opciones.sufijo,
                separador=opciones.separador, sin_acentos=opciones.sin_acentos,
                mayusculas=opciones.mayusculas, patron=opciones.patron,
                linea=opciones.linea, paginas=opciones.paginas,
                vista_previa=True, verificar=False)
            resultado = separar_pdf(entrada.ruta, copia, [], progreso=None)
            for numero, nombre, archivo, metodo in resultado.registro:
                paginas.append({"archivo": entrada.nombre, "id": entrada.id,
                                "pagina": numero, "nombre": nombre,
                                "propuesta": archivo, "metodo": metodo})
        return paginas

    def _ejecutar(self, trabajo: Trabajo) -> None:
        trabajo.estado = "procesando"
        trabajo.agregar("estado", estado="procesando")
        try:
            for indice, entrada in enumerate(trabajo.entradas, start=1):
                trabajo.agregar("archivo", nombre=entrada.nombre, indice=indice,
                                total=len(trabajo.entradas))
                salida = self._carpeta_de_salida(trabajo, indice)
                entrada.carpeta_salida = salida

                def al_pagina(numero, total, archivo, _e=entrada):
                    trabajo.hechas += 1
                    trabajo.agregar("pagina", hechas=trabajo.hechas,
                                    total=trabajo.total_paginas,
                                    archivo=archivo, pdf=_e.nombre)

                opciones = Opciones(
                    salida=salida, prefijo=trabajo.opciones.prefijo,
                    sufijo=trabajo.opciones.sufijo, separador=trabajo.opciones.separador,
                    sin_acentos=trabajo.opciones.sin_acentos,
                    mayusculas=trabajo.opciones.mayusculas, patron=trabajo.opciones.patron,
                    linea=trabajo.opciones.linea, paginas=trabajo.opciones.paginas,
                    nombres_pagina=trabajo.opciones.nombres_pagina,
                    verificar=trabajo.opciones.verificar)
                resultado = separar_pdf(
                    entrada.ruta, opciones, trabajo.avisos,
                    progreso=lambda texto: trabajo.agregar("log", texto=texto),
                    al_pagina=al_pagina)
                for fila in resultado.registro:
                    ruta = salida / fila[2]
                    if ruta.is_file():
                        trabajo.resultado.append({
                            "archivo": fila[2], "ruta": ruta, "pagina": fila[0],
                            "nombre": fila[1], "metodo": fila[3],
                            "pestana": entrada.nombre, "carpeta": str(salida),
                            "peso": ruta.stat().st_size,
                        })
            self._crear_zip(trabajo)
            trabajo.fin = time.time()
            trabajo.estado = "listo"
            trabajo.agregar("fin", resumen=trabajo.resumen())
        except PDFError as e:
            trabajo.fin = time.time()
            trabajo.estado = "error"
            trabajo.error = str(e)
            trabajo.agregar("error", mensaje=str(e), codigo=codigo_de(e))
        except Exception as e:  # noqa: BLE001
            trabajo.fin = time.time()
            trabajo.estado = "error"
            trabajo.error = "Error inesperado: %s" % e
            trabajo.agregar("error", mensaje=trabajo.error, codigo=codigo_de(e))

    def _crear_zip(self, trabajo: Trabajo) -> None:
        destino = trabajo.carpeta / "certificados.zip"
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            for fila in trabajo.resultado:
                z.write(fila["ruta"], arcname=fila["archivo"])
        trabajo.zip = destino

    def avanzar(self, trabajo: Trabajo, indice: int) -> List[dict]:
        with trabajo.condicion:
            return trabajo.eventos[indice:]


def _opciones_de(datos: dict) -> Opciones:
    """Construye `Opciones` a partir del JSON que envía la interfaz."""
    return Opciones(
        prefijo=str(datos.get("prefijo") or "")[:80],
        sufijo=str(datos.get("sufijo") or "")[:80],
        separador=str(datos.get("separador", "_")),
        sin_acentos=bool(datos.get("sin_acentos")),
        mayusculas=str(datos.get("mayusculas", "auto")),
        patron=(str(datos["patron"]) if datos.get("patron") else None),
        linea=(int(datos["linea"]) if datos.get("linea") else None),
        paginas=(str(datos["paginas"]) if datos.get("paginas") else None),
        verificar=bool(datos.get("verificar", True)),
    )


class _Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "PDFSplitCertificates/" + __version__

    # --- utilidades ------------------------------------------------------
    @property
    def app(self) -> ServidorWeb:
        return self.server.app  # type: ignore[attr-defined]

    def log_message(self, formato, *args):  # silencio: la consola es del usuario
        pass

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0].strip("[]")
        return host in ("127.0.0.1", "localhost", "::1")

    def _token_ok(self, parametros: dict) -> bool:
        enviado = self.headers.get("X-Token") or (parametros.get("t") or [""])[0]
        # compare_digest solo admite ASCII: un token con acentos lanzaría
        # TypeError y la petición se quedaría sin respuesta.
        if not enviado or not enviado.isascii():
            return False
        correcto = secrets.compare_digest(enviado, self.app.token)
        if correcto:
            self.app.consultas += 1
        return correcto

    def _drenar(self, limite: int = 64 * 1024) -> None:
        """Consume el cuerpo para no desincronizar la conexión keep-alive."""
        try:
            self._cuerpo(limite)
        except ValueError:
            self.close_connection = True

    def _peticion(self, limite: int = 1024 * 1024) -> Optional[dict]:
        """Cuerpo JSON; None si no es válido o no es un objeto."""
        try:
            datos = json.loads(self._cuerpo(limite) or b"{}")
        except (ValueError, json.JSONDecodeError, RecursionError):
            return None
        return datos if isinstance(datos, dict) else None

    def _json(self, estado: int, datos: dict, cerrar: bool = False) -> None:
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if cerrar:
            # Un error puede dejar bytes sin leer en el socket: mejor cerrar la
            # conexión que reutilizarla y desincronizar la siguiente petición.
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        self.wfile.write(cuerpo)

    def _error(self, estado: int, mensaje: str, codigo: Optional[str] = None) -> None:
        datos = {"error": mensaje}
        if codigo:
            datos["codigo"] = codigo
        self._json(estado, datos, cerrar=True)

    def _bytes(self, tipo: str, datos: bytes, nombre: Optional[str] = None) -> None:
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if nombre:
            self.send_header("Content-Disposition",
                             'attachment; filename="%s"' % nombre)
        self.end_headers()
        self.wfile.write(datos)

    def _cuerpo(self, limite: int = MAX_SUBIDA) -> bytes:
        try:
            largo = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return b""
        if largo <= 0:
            return b""
        if largo > limite:
            raise ValueError("El archivo supera el límite de %d MB." % (limite // (1024 * 1024)))
        return self.rfile.read(largo)

    # --- GET -------------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802
        if not self._host_ok():
            return self._error(403, "Host no permitido.", "host")
        partes = urlparse(self.path)
        ruta = partes.path
        consulta = parse_qs(partes.query)

        if ruta in ("/", "/index.html", "/escritorio", "/navegador"):
            if not self._token_ok(consulta):
                return self._error(401, "Falta el token de la sesión.", "token")
            return self._bytes(TIPOS[".html"], _leer_recurso("index.html"))
        if ruta in ("/app.css", "/app.js", "/favicon.svg", "/favicon.png", "/inter.woff2"):
            return self._bytes(TIPOS[Path(ruta).suffix], _leer_recurso(ruta.lstrip("/")))
        if ruta.startswith("/idiomas/") and ruta.endswith(".json"):
            codigo = ruta[len("/idiomas/"):-len(".json")]
            if codigo not in IDIOMAS:
                return self._error(404, "No encontrado.", "no_encontrado")
            return self._bytes(TIPOS[".json"], _leer_recurso("idiomas/%s.json" % codigo))
        if ruta == "/api/version":
            destino = self.app.salida_configurada() or carpeta_salida_por_defecto()
            return self._json(200, {"version": __version__, "salida": str(destino)})
        if ruta == "/api/preferencias":
            return self._json(200, preferencias.leer())
        if ruta == "/api/novedades":
            idioma = (consulta.get("idioma") or ["es"])[0]
            return self._json(200, novedades(idioma))
        if not self._token_ok(consulta):
            return self._error(401, "Falta el token de la sesión.", "token")

        trozos = [t for t in ruta.split("/") if t]
        if len(trozos) == 3 and trozos[:2] == ["api", "progreso"]:
            return self._sse(trozos[2])
        if len(trozos) == 3 and trozos[:2] == ["api", "estado"]:
            trabajo = self.app.trabajos.get(trozos[2])
            if not trabajo:
                return self._error(404, "Trabajo no encontrado.", "trabajo")
            return self._json(200, trabajo.resumen())
        if len(trozos) == 3 and trozos[:2] == ["api", "zip"]:
            trabajo = self.app.trabajos.get(trozos[2])
            if not trabajo or not trabajo.zip:
                return self._error(404, "Todavía no hay ZIP.", "no_encontrado")
            return self._bytes("application/zip", trabajo.zip.read_bytes(),
                               "certificados.zip")
        if len(trozos) == 3 and trozos[:2] == ["api", "registro"]:
            trabajo = self.app.trabajos.get(trozos[2])
            if not trabajo:
                return self._error(404, "Trabajo no encontrado.", "trabajo")
            if not trabajo.resultado:
                return self._error(404, "Todavía no hay registro.", "no_encontrado")
            salida = io.StringIO()
            escritor = csv.writer(salida, delimiter=";")
            escritor.writerow(["pagina", "nombre_detectado", "archivo", "metodo"])
            for fila in trabajo.resultado:
                escritor.writerow([fila["pagina"], fila["nombre"], fila["archivo"],
                                   fila["metodo"]])
            datos = ("\ufeff" + salida.getvalue()).encode("utf-8")
            return self._bytes("text/csv; charset=utf-8", datos, "_registro.csv")
        if len(trozos) == 4 and trozos[:2] == ["api", "archivo"]:
            trabajo = self.app.trabajos.get(trozos[2])
            if not trabajo:
                return self._error(404, "Trabajo no encontrado.", "trabajo")
            try:
                indice = int(trozos[3])
            except ValueError:
                return self._error(400, "Índice no válido.", "indice")
            if not 0 <= indice < len(trabajo.resultado):
                return self._error(404, "Archivo no encontrado.", "no_encontrado")
            fila = trabajo.resultado[indice]
            return self._bytes("application/pdf", fila["ruta"].read_bytes(),
                               fila["archivo"])
        return self._error(404, "No encontrado.", "no_encontrado")

    # --- HEAD y OPTIONS ---------------------------------------------------
    def do_HEAD(self) -> None:  # noqa: N802
        """Solo cabeceras; evita el 501 del servidor base."""
        if not self._host_ok():
            return self._error(403, "Host no permitido.", "host")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def do_OPTIONS(self) -> None:  # noqa: N802
        """Sin CORS no se necesita preflight: se responde 405 y se cierra."""
        self.send_response(405)
        self.send_header("Allow", "GET, POST, DELETE, HEAD")
        self.send_header("Content-Length", "0")
        self.send_header("Connection", "close")
        self.close_connection = True
        self.end_headers()

    # --- POST ------------------------------------------------------------
    def do_POST(self) -> None:  # noqa: N802
        if not self._host_ok():
            return self._error(403, "Host no permitido.", "host")
        partes = urlparse(self.path)
        consulta = parse_qs(partes.query)
        if not self._token_ok(consulta):
            return self._error(401, "Falta el token de la sesión.", "token")
        if partes.path == "/api/subir":
            try:
                datos = self._cuerpo()
            except ValueError as e:
                return self._error(413, str(e))
            if not datos:
                return self._error(400, "No llegó ningún archivo.", "sin_archivo")
            nombre = unquote(self.headers.get("X-Nombre") or "")
            try:
                entrada = self.app.guardar_pdf(nombre, datos)
            except ValueError as e:
                return self._error(400, str(e), codigo_de(e))
            except PDFError as e:
                return self._error(400, str(e), codigo_de(e))
            return self._json(200, entrada.json())
        if partes.path == "/api/elegir":
            from .. import dialogos

            # Hay que consumir el cuerpo (la interfaz envía `{}`): si se deja en
            # el socket, la siguiente petición de la misma conexión se desincroniza
            # y el servidor responde 501.
            try:
                self._cuerpo(64 * 1024)
            except ValueError:
                return self._error(400, "Petición no válida.", "peticion")
            try:
                rutas = dialogos.elegir_pdfs()
            except Exception:  # noqa: BLE001 - un diálogo roto no debe tumbar la app
                rutas = []
            if rutas is None:
                return self._json(200, {"cancelado": True, "archivos": []})
            if not rutas:
                return self._json(200, {"cancelado": False, "archivos": [],
                                        "disponible": dialogos.disponible()})
            try:
                entradas = self.app.registrar_rutas(rutas)
            except PDFError as e:
                return self._error(400, str(e), codigo_de(e))
            return self._json(200, {"cancelado": False,
                                    "archivos": [e.json() for e in entradas]})
        if partes.path == "/api/preferencias":
            peticion = self._peticion(16 * 1024)
            if peticion is None:
                return self._error(400, "Petición no válida.", "peticion")
            cambios = {str(clave)[:40]: str(valor)[:4096]
                       for clave, valor in peticion.items()
                       if isinstance(valor, (str, int, float))}
            return self._json(200, preferencias.actualizar(**cambios))
        if partes.path == "/api/abrir-carpeta":
            from ..plataforma import abrir_carpeta

            peticion = self._peticion(64 * 1024)
            if peticion is None:
                return self._error(400, "Petición no válida.", "peticion")
            carpeta = self.app.carpeta_para_abrir(str(peticion.get("carpeta") or ""))
            if carpeta is None:
                return self._error(400, "Carpeta no válida.", "carpeta")
            if not abrir_carpeta(carpeta):
                return self._error(500, "No se pudo abrir la carpeta.", "permisos")
            return self._json(200, {"abierta": str(carpeta)})
        if partes.path == "/api/elegir-carpeta":
            from .. import dialogos

            self._drenar()
            actual = self.app.salida_configurada() or carpeta_salida_por_defecto()
            elegida = dialogos.elegir_carpeta(actual)
            if elegida is None:
                return self._json(200, {"cancelado": True, "carpeta": str(actual)})
            preferencias.actualizar(salida=str(elegida))
            return self._json(200, {"cancelado": False, "carpeta": str(elegida)})
        if partes.path == "/api/procesar":
            peticion = self._peticion(1024 * 1024)
            if peticion is None:
                return self._error(400, "Petición no válida.", "peticion")
            ids = peticion.get("ids") or []
            rutas = peticion.get("rutas") or []
            if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
                return self._error(400, "Lista de archivos no válida.", "lista")
            if not isinstance(rutas, list) or not all(isinstance(r, str) for r in rutas):
                return self._error(400, "Lista de rutas no válida.", "lista")
            datos = peticion.get("opciones") or {}
            if not isinstance(datos, dict):
                return self._error(400, "Petición no válida.", "peticion")
            nombres = peticion.get("nombres")
            mapa = None
            if nombres is not None:
                mapa = {}
                if not isinstance(nombres, list):
                    return self._error(400, "Lista de nombres no válida.", "lista")
                for item in nombres:
                    if not isinstance(item, dict):
                        return self._error(400, "Lista de nombres no válida.", "lista")
                    try:
                        pagina = int(item.get("pagina"))
                    except (TypeError, ValueError):
                        return self._error(400, "Lista de nombres no válida.", "lista")
                    valor = item.get("nombre")
                    if not isinstance(valor, str):
                        return self._error(400, "Lista de nombres no válida.", "lista")
                    mapa[pagina] = valor.strip()[:120]
            try:
                opciones = _opciones_de(datos)
                trabajo = self.app.crear_trabajo(
                    ids, opciones, rutas=rutas,
                    misma_carpeta=bool(peticion.get("misma_carpeta")),
                    nombres_pagina=mapa)
            except ValueError as e:
                return self._error(400, str(e))
            return self._json(200, {"id": trabajo.id, "paginas": trabajo.total_paginas,
                                    "local": trabajo.local})
        if partes.path == "/api/vista-previa":
            peticion = self._peticion(1024 * 1024)
            if peticion is None:
                return self._error(400, "Petición no válida.", "peticion")
            ids = peticion.get("ids") or []
            rutas = peticion.get("rutas") or []
            if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
                return self._error(400, "Lista de archivos no válida.", "lista")
            if not isinstance(rutas, list) or not all(isinstance(r, str) for r in rutas):
                return self._error(400, "Lista de rutas no válida.", "lista")
            datos = peticion.get("opciones") or {}
            if not isinstance(datos, dict):
                return self._error(400, "Petición no válida.", "peticion")
            try:
                opciones = _opciones_de(datos)
                paginas = self.app.vista_previa(ids, opciones, rutas)
            except PDFError as e:
                return self._error(400, str(e), codigo_de(e))
            except ValueError as e:
                return self._error(400, str(e), "opciones")
            return self._json(200, {"paginas": paginas})
        return self._error(404, "No encontrado.", "no_encontrado")

    # --- DELETE ----------------------------------------------------------
    def do_DELETE(self) -> None:  # noqa: N802
        if not self._host_ok():
            return self._error(403, "Host no permitido.", "host")
        partes = urlparse(self.path)
        if not self._token_ok(parse_qs(partes.query)):
            return self._error(401, "Falta el token de la sesión.", "token")
        self._drenar()
        trozos = [t for t in partes.path.split("/") if t]
        if len(trozos) == 3 and trozos[:2] == ["api", "entrada"]:
            return self._json(200, {"quitado": self.app.quitar_entrada(trozos[2])})
        return self._error(404, "No encontrado.", "no_encontrado")

    # --- SSE -------------------------------------------------------------
    def _sse(self, identificador: str) -> None:
        trabajo = self.app.trabajos.get(identificador)
        if not trabajo:
            return self._error(404, "Trabajo no encontrado.", "trabajo")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        self.close_connection = True
        indice = 0
        try:
            while True:
                nuevos = self.app.avanzar(trabajo, indice)
                if not nuevos:
                    if trabajo.estado in ("listo", "error"):
                        break
                    self.wfile.write(b": latido\n\n")
                    self.wfile.flush()
                    time.sleep(0.35)
                    continue
                for evento in nuevos:
                    linea = json.dumps(evento, ensure_ascii=False)
                    self.wfile.write(("data: %s\n\n" % linea).encode("utf-8"))
                indice += len(nuevos)
                self.wfile.flush()
                if trabajo.estado in ("listo", "error") and indice >= len(trabajo.eventos):
                    break
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
