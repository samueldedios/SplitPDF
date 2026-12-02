"""Núcleo del programa: procesa un PDF y devuelve un informe.

Esta capa no imprime nada por sí misma (recibe un callback `progreso`), no
depende de argparse y no abre ventanas, para que se pueda reutilizar desde
otro programa o desde una interfaz gráfica.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

from .deteccion import detectar_nombre, normalizar_nombre
from .nombres import (
    aplicar_caso,
    cargar_nombres,
    clave_nombre,
    limpiar_nombre_archivo,
    nombre_unico,
)
from .pdf.escritor import write_single_page
from .pdf.lector import PDF, PDFError
from .pdf.texto import campos_pagina, lineas_pagina, page_text
from .plataforma import limites_nombre

MODOS_MAYUSCULAS = ("auto", "igual", "titulo", "titulo_suave", "mayus")
SEPARADORES = ("_", ".", "")

Progreso = Optional[Callable[[str], None]]


@dataclass
class Opciones:
    """Parámetros de una ejecución (equivalente a las opciones de consola)."""

    salida: Optional[Path] = None
    prefijo: str = ""
    sufijo: str = ""
    separador: str = "_"
    sin_acentos: bool = False
    mayusculas: str = "auto"
    patron: Optional[str] = None
    linea: Optional[int] = None
    nombres: Optional[Path] = None
    nombres_pagina: Optional[dict] = None   # {página: nombre} revisado en la interfaz
    paginas: Optional[str] = None
    lista_envio: Optional[Path] = None
    vista_previa: bool = False
    debug: bool = False
    verificar: bool = True
    sobrescribir: bool = False
    varios: bool = False  # True si se procesan varios PDF en la misma corrida

    def validar(self) -> None:
        if self.mayusculas not in MODOS_MAYUSCULAS:
            raise ValueError("--mayusculas debe ser uno de: %s" % ", ".join(MODOS_MAYUSCULAS))
        if self.separador not in SEPARADORES:
            raise ValueError("--separador debe ser '_', '.' o '' (pegado)")
        if self.linea is not None and self.linea < 1:
            raise ValueError("--linea empieza en 1")


@dataclass
class Resultado:
    """Informe de lo que se hizo con un PDF."""

    pdf: Path
    carpeta: Optional[Path] = None
    paginas: int = 0
    procesadas: int = 0
    sin_nombre: int = 0
    registro: List[list] = field(default_factory=list)
    lista_envio: Optional[Path] = None
    avisos: List[str] = field(default_factory=list)


def verificar_pdf(ruta: Path, texto_esperado: str = "") -> Optional[str]:
    """Comprueba que el PDF generado se puede volver a leer y tiene 1 página.

    Devuelve None si está bien o una descripción del problema.
    """
    try:
        pdf = PDF(Path(ruta).read_bytes())
        paginas = pdf.pages()
        if len(paginas) != 1:
            return "tiene %d páginas" % len(paginas)
        _ref, page, heredado = paginas[0]
        texto = page_text(pdf, page, heredado)
        if texto_esperado and texto.strip() and texto.strip() != texto_esperado.strip():
            return "el texto no coincide con la página original"
        return None
    except Exception as e:  # un PDF mal formado no debe tumbar el proceso
        return "%s" % e


def parsear_paginas(especificacion: str, total: int, avisos: List[str]) -> set:
    """Convierte "1-3,7" en {1, 2, 3, 7}, validando contra el total de páginas.

    Los rangos se recortan a [1, total] **antes** de materializarlos: un valor
    como "1-100000000" no debe reservar cien millones de enteros.
    """
    seleccion = set()
    excedido = False
    for trozo in especificacion.split(","):
        trozo = trozo.strip()
        if not trozo:
            continue
        m = re.fullmatch(r"(\d+)\s*-\s*(\d+)", trozo)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                a, b = b, a
            if a < 1 or b > total:
                excedido = True
            a = max(1, a)
            b = min(b, total)
            if a <= b:
                seleccion.update(range(a, b + 1))
        elif trozo.isdigit():
            numero = int(trozo)
            if 1 <= numero <= total:
                seleccion.add(numero)
            else:
                excedido = True
        else:
            raise PDFError("--paginas no se entiende: %r (usa por ejemplo 1-10,15)" % trozo)
    if excedido:
        avisos.append("--paginas incluye páginas que no existen (el PDF tiene %d)." % total)
    if not seleccion:
        raise PDFError("--paginas no deja ninguna página por procesar.")
    return seleccion


def _carpeta_salida(pdf: Path, opciones: Opciones) -> Path:
    if opciones.salida:
        if opciones.varios:
            return opciones.salida / (pdf.stem + "_separados")
        return opciones.salida
    return pdf.with_name(pdf.stem + "_separados")


def _escribir_registro(carpeta: Path, registro: List[list]) -> None:
    with open(carpeta / "_registro.csv", "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["pagina", "nombre_detectado", "archivo", "metodo"])
        escritor.writerows(registro)


def _escribir_lista_envio(ruta: Path, registro: List[list]) -> None:
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["Correo", "Nombre", "Archivo"])
        for fila in registro:
            escritor.writerow(["", fila[1], fila[2]])


def separar_pdf(pdf: Path, opciones: Optional[Opciones] = None,
                avisos: Optional[List[str]] = None,
                progreso: Progreso = print,
                al_pagina: Optional[Callable[[int, int, str], None]] = None) -> Resultado:
    """Separa `pdf` en un archivo por página y devuelve un `Resultado`.

    `progreso` recibe cada línea de avance ("OK Página 3 -> ..."); pásalo como
    None para que no escriba nada (por ejemplo, desde una GUI).
    `al_pagina` recibe (número de página, total, nombre del archivo generado) y
    sirve para barras de progreso.
    `avisos` es una lista compartida donde se acumulan advertencias.
    """
    opciones = opciones or Opciones()
    opciones.validar()
    avisos = avisos if avisos is not None else []
    pdf = Path(pdf)

    def aviso(texto: str) -> None:
        avisos.append(texto)

    def log(texto: str = "") -> None:
        if progreso is not None:
            progreso(texto)

    documento = PDF(pdf.read_bytes())
    paginas = documento.pages()
    total = len(paginas)
    if not total:
        raise PDFError("No se encontraron páginas en el PDF.")

    carpeta = _carpeta_salida(pdf, opciones)
    if not opciones.vista_previa:
        carpeta.mkdir(parents=True, exist_ok=True)

    lista = por_pagina = None
    if opciones.nombres:
        lista, por_pagina = cargar_nombres(Path(opciones.nombres))
        if lista is not None and not por_pagina and len(lista) != total:
            aviso("La lista tiene %d nombres y el PDF %d páginas (%s)."
                  % (len(lista), total, pdf.name))
    regex = re.compile(opciones.patron, re.I | re.M) if opciones.patron else None

    seleccion = None
    if opciones.paginas:
        seleccion = parsear_paginas(opciones.paginas, total, avisos)

    largo_max, bytes_max = limites_nombre(carpeta)
    registro: List[list] = []
    sin_detectar = 0
    procesadas = 0
    usados = set()
    existentes = set()
    if not opciones.sobrescribir:
        try:
            existentes = {clave_nombre(p.stem) for p in carpeta.glob("*.pdf")}
        except OSError:
            existentes = set()

    for numero, (referencia, page, heredado) in enumerate(paginas, start=1):
        if seleccion is not None and numero not in seleccion:
            continue
        procesadas += 1
        nombre, metodo, texto = None, "", ""

        if opciones.nombres_pagina and numero in opciones.nombres_pagina:
            nombre, metodo = opciones.nombres_pagina[numero], "revisado"
        elif por_pagina:
            if numero in por_pagina:
                nombre, metodo = por_pagina[numero], "lista (por página)"
        elif lista is not None:
            if numero <= len(lista):
                nombre, metodo = lista[numero - 1], "lista"
        else:
            try:
                lineas = lineas_pagina(documento, page, heredado)
                campos = campos_pagina(documento, page, heredado)
            except Exception:
                lineas, campos = [], []
            texto = "\n".join(linea["texto"] for linea in lineas)
            if opciones.debug:
                log("\n----- Texto página %d (%s) -----" % (numero, pdf.name))
                for indice, linea in enumerate(lineas, start=1):
                    log("  %2d [%5.1fpt] %s" % (indice, linea["tam"], linea["texto"]))
                for campo in campos:
                    log("   campo de formulario: %s" % campo)
                log("")
            if regex:
                coincidencia = regex.search(texto)
                if coincidencia:
                    nombre = normalizar_nombre(coincidencia.group(1) if coincidencia.groups()
                                               else coincidencia.group(0))
                metodo = "patrón"
            elif opciones.linea:
                if 0 < opciones.linea <= len(lineas):
                    nombre = normalizar_nombre(lineas[opciones.linea - 1]["texto"])
                metodo = "línea %d" % opciones.linea
            else:
                nombre, metodo = detectar_nombre(lineas, campos)
            if not texto.strip() and not campos:
                metodo = "sin texto (¿escaneado?)"

        if nombre:
            nombre = aplicar_caso(nombre, opciones.mayusculas)
            base = limpiar_nombre_archivo(opciones.prefijo + nombre + opciones.sufijo,
                                          separador=opciones.separador,
                                          max_len=largo_max,
                                          max_bytes=bytes_max,
                                          sin_acentos=opciones.sin_acentos)
        else:
            base = ""

        if not base:
            sin_detectar += 1
            base = "pagina_%03d" % numero
            metodo = metodo if metodo.startswith("sin texto") else "no detectado"

        if opciones.vista_previa:
            log("Página %3d: %s.pdf   [%s]" % (numero, base, metodo))
            registro.append([numero, nombre or "", base + ".pdf", metodo])
            if al_pagina is not None:
                al_pagina(numero, total, base + ".pdf")
            continue

        destino = nombre_unico(carpeta, base, usados, opciones.sobrescribir, existentes)
        write_single_page(documento, referencia, page, heredado, destino)

        if opciones.verificar:
            fallo = verificar_pdf(destino, texto)
            if fallo:
                aviso("Revisar %s: %s" % (destino.name, fallo))

        registro.append([numero, nombre or "", destino.name, metodo])
        log("OK  Página %3d -> %s" % (numero, destino.name))
        if al_pagina is not None:
            al_pagina(numero, total, destino.name)

    resultado = Resultado(pdf=pdf, carpeta=None if opciones.vista_previa else carpeta,
                          paginas=total, procesadas=procesadas, sin_nombre=sin_detectar,
                          registro=registro, avisos=avisos)

    if opciones.vista_previa:
        return resultado

    _escribir_registro(carpeta, registro)

    if opciones.lista_envio and registro:
        destino_lista = Path(opciones.lista_envio)
        if opciones.varios:
            destino_lista = carpeta / (destino_lista.stem + ".csv")
        _escribir_lista_envio(destino_lista, registro)
        resultado.lista_envio = destino_lista
        log("Lista para el envío de correos: %s" % destino_lista)

    return resultado
