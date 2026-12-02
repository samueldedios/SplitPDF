"""Nombres de archivo seguros y portables (Windows, macOS y Linux)."""
import csv
import re
import unicodedata

from .texto_util import PARTICULAS, quitar_tildes  # noqa: F401
from .texto_util import palabras as _palabras


def _quitar_acentos(t):
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _capitalizar(palabra):
    if not palabra:
        return palabra
    if "-" in palabra:
        return "-".join(_capitalizar(p) for p in palabra.split("-"))
    if "'" in palabra:
        return "'".join(_capitalizar(p) for p in palabra.split("'"))
    if palabra.isupper() or palabra.islower():
        return palabra[:1].upper() + palabra[1:].lower()
    return palabra


def aplicar_caso(nombre, modo):
    """modo: igual | titulo | titulo_suave | mayus | auto"""
    if not nombre:
        return nombre
    if modo == "mayus":
        return nombre.upper()
    if modo == "igual":
        return nombre
    if modo == "auto":
        if nombre == nombre.upper() and nombre != nombre.lower():
            modo = "titulo_suave"
        else:
            return nombre
    palabras = _palabras(nombre)
    out = []
    for i, p in enumerate(palabras):
        cap = _capitalizar(p)
        if modo == "titulo_suave" and 0 < i < len(palabras) - 1 and p.lower() in PARTICULAS:
            cap = p.lower()
        out.append(cap)
    return " ".join(out)


def _recortar_bytes(texto, limite):
    """Recorta un texto a `limite` bytes UTF-8 sin partir un carácter."""
    datos = texto.encode("utf-8")
    if len(datos) <= limite:
        return texto
    datos = datos[:max(0, limite)]
    while datos:
        try:
            return datos.decode("utf-8")
        except UnicodeDecodeError:
            datos = datos[:-1]
    return ""


def limpiar_nombre_archivo(texto, separador="_", max_len=100, sin_acentos=False,
                           max_bytes=None):
    """Convierte un texto libre en un nombre de archivo seguro y portable.

    - Nunca deja espacios, guiones (-), ni caracteres prohibidos (Windows,
      macOS o Linux): todo lo que no sea letra o número pasa a `separador`.
    - `max_len` es el límite en caracteres (Windows) y `max_bytes` el límite en
      bytes UTF-8 (macOS/Linux, 255 por componente).
    """
    t = unicodedata.normalize("NFC", texto or "")
    if sin_acentos:
        t = _quitar_acentos(t)
    t = t.replace("'", "").replace("’", "").replace("´", "").replace("`", "")
    piezas, buf = [], []
    for ch in t:
        if ch.isalnum() and unicodedata.category(ch)[0] in ("L", "N"):
            buf.append(ch)
        elif unicodedata.category(ch).startswith("M"):
            buf.append(ch)                      # acentos combinados
        else:
            if buf:
                piezas.append("".join(buf))
                buf = []
    if buf:
        piezas.append("".join(buf))
    if not piezas:
        return ""

    def unir(ps):
        return separador.join(ps)

    def cabe(ps):
        if len(unir(ps)) > max_len:
            return False
        if max_bytes is not None and len(unir(ps).encode("utf-8")) > max_bytes:
            return False
        return True

    # recorta por palabras completas si es demasiado largo
    while piezas and not cabe(piezas):
        if len(piezas) == 1:
            piezas[0] = piezas[0][:max_len]
            if max_bytes is not None:
                piezas[0] = _recortar_bytes(piezas[0], max_bytes)
            while piezas[0] and not cabe(piezas):
                piezas[0] = piezas[0][:-1]
            break
        piezas.pop()

    base = unir(piezas)
    base = base.strip(separador) if separador else base
    base = re.sub(re.escape(separador) + r"{2,}", separador, base) if separador else base
    base = base.strip(" .-")
    if not base:
        return ""
    if base.upper() in RESERVADOS:
        base += "_1"
    return base


def clave_nombre(base):
    """Clave para comparar nombres sin distinguir mayúsculas ni forma Unicode.

    Evita que en Linux se creen "juan.pdf" y "Juan.pdf" (dos archivos que al
    copiarse a Windows/macOS se pisarían) y los problemas de NFC/NFD de macOS.
    """
    return unicodedata.normalize("NFC", base).casefold()


def nombre_unico(carpeta, base, usados=None, sobrescribir=False, existentes=None):
    """Devuelve una ruta libre: nombre.pdf, nombre(2).pdf, nombre(3).pdf...

    `usados` son las claves (`clave_nombre`) ya usadas en esta ejecución.
    `existentes` son las claves que ya había en la carpeta. La comparación no
    distingue mayúsculas, así el resultado es el mismo en cualquier sistema.
    `sobrescribir` permite reemplazar archivos de una ejecución anterior.
    """
    usados = usados if usados is not None else set()
    candidato = base
    n = 2
    while True:
        clave = clave_nombre(candidato)
        ruta = carpeta / (candidato + ".pdf")
        ocupado = clave in usados
        if not ocupado and not sobrescribir:
            ocupado = clave in (existentes or ()) or ruta.exists()
        if not ocupado:
            break
        candidato = "%s(%d)" % (base, n)
        n += 1
    usados.add(clave_nombre(candidato))
    return carpeta / (candidato + ".pdf")


def cargar_nombres(ruta):
    """Lee una lista de nombres.

    Devuelve (lista_ordenada, dict_por_pagina).
    Acepta .txt (uno por línea), .csv con una columna, o .csv con columnas
    "pagina" y "nombre" (se usa el número de página). Detecta si el CSV usa
    ";" o "," como separador.
    """
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        if ruta.suffix.lower() == ".csv":
            muestra = f.read(8192)
            f.seek(0)
            primera = muestra.splitlines()[0] if muestra.strip() else ""
            delim = ";" if ";" in primera else ("," if "," in primera else ";")
            filas = [fila for fila in csv.reader(f, delimiter=delim)
                     if any(c.strip() for c in fila)]
            por_pagina = {}
            if filas:
                cab = [quitar_tildes(c.strip().lower()) for c in filas[0]]
                ip = next((k for k, c in enumerate(cab) if c in ("pagina", "página", "hoja")), None)
                ino = next((k for k, c in enumerate(cab)
                            if c.startswith("nombre") or c in ("participante", "alumno")), None)
                if ip is not None and ino is not None:
                    for fila in filas[1:]:
                        try:
                            por_pagina[int(fila[ip])] = fila[ino].strip()
                        except (ValueError, IndexError):
                            continue
                    lista = [por_pagina[k] for k in sorted(por_pagina)]
                    return lista, por_pagina
            return [fila[0].strip() for fila in filas if fila and fila[0].strip()], {}
        return [l.strip() for l in f if l.strip()], {}


RESERVADOS = ({"CON", "PRN", "AUX", "NUL"}
              | {"COM%d" % i for i in range(1, 10)}
              | {"LPT%d" % i for i in range(1, 10)})

