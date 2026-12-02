"""Validador independiente (no usa el código de split_certificates_pdf.py).

Comprueba la estructura de un PDF con tabla xref clásica: offsets correctos,
trailer, catálogo, árbol de páginas, MediaBox/Resources/Contents y que el
contenido descomprima e incluya el texto esperado.
"""
import re
import sys
import zlib
from pathlib import Path


class Fallo(Exception):
    pass


def cargar(ruta):
    data = Path(ruta).read_bytes()
    if not data.startswith(b"%PDF-"):
        raise Fallo("no empieza por %PDF-")
    i = data.rfind(b"startxref")
    if i < 0:
        raise Fallo("sin startxref")
    m = re.match(rb"startxref\s+(\d+)\s*%%EOF", data[i:])
    if not m:
        raise Fallo("startxref mal formado")
    off = int(m.group(1))
    if data[off:off + 4] != b"xref":
        raise Fallo("startxref no apunta a una tabla xref")
    p = off + 4
    entradas = {}
    while True:
        m = re.compile(rb"\s*(\d+)\s+(\d+)\s*").match(data, p)
        if not m:
            raise Fallo("sección xref mal formada")
        ini, cnt = int(m.group(1)), int(m.group(2))
        p = m.end()
        for k in range(cnt):
            m = re.compile(rb"(\d{10}) (\d{5}) ([nf])\s*").match(data, p)
            if not m:
                raise Fallo("entrada xref mal formada")
            p = m.end()
            if m.group(3) == b"n":
                entradas[ini + k] = int(m.group(1))
        if data[p:p + 7] == b"trailer":
            p += 7
            break
    fin = data.find(b">>", p)
    trailer = data[p:fin + 2]
    if b"/Root" not in trailer:
        raise Fallo("trailer sin /Root")
    mroot = re.search(rb"/Root\s+(\d+)\s+0\s+R", trailer)
    msize = re.search(rb"/Size\s+(\d+)", trailer)
    if not msize:
        raise Fallo("trailer sin /Size")
    if int(msize.group(1)) != max(entradas) + 1:
        raise Fallo("/Size no coincide con la tabla xref")
    # cada offset debe apuntar a "n 0 obj"
    for num, o in entradas.items():
        if o <= 0 or o >= len(data):
            raise Fallo("objeto %d con offset fuera de rango" % num)
        m = re.compile(rb"\s*(\d+)\s+(\d+)\s+obj").match(data, o)
        if not m:
            raise Fallo("objeto %d: el offset no apunta a un objeto" % num)
        if int(m.group(1)) != num:
            raise Fallo("objeto %d: el offset apunta al objeto %s" % (num, m.group(1)))
    return data, entradas, int(mroot.group(1))


def objeto(data, off):
    m = re.compile(rb"\s*(\d+)\s+(\d+)\s+obj").match(data, off)
    if not m:
        raise Fallo("objeto ilegible")
    return data[m.end():]


def valor(dic, clave):
    m = re.search(rb"/" + clave + rb"\s+(\d+)\s+0\s+R", dic)
    return int(m.group(1)) if m else None


def validar(ruta, texto_esperado=None, paginas=1):
    data, entradas, root = cargar(ruta)
    cat = objeto(data, entradas[root])
    if b"/Type /Catalog" not in cat and b"/Type/Catalog" not in cat:
        raise Fallo("el root no es un catálogo")
    pages_num = valor(cat, b"Pages")
    if pages_num is None:
        raise Fallo("catálogo sin /Pages")
    pages = objeto(data, entradas[pages_num])
    m = re.search(rb"/Count\s+(\d+)", pages)
    if not m or int(m.group(1)) != paginas:
        raise Fallo("el árbol de páginas no declara %d página(s): %r"
                    % (paginas, m.group(0) if m else None))
    kids = re.search(rb"/Kids\s*\[(.*?)\]", pages, re.S)
    if not kids:
        raise Fallo("páginas sin /Kids")
    refs = [int(x) for x in re.findall(rb"(\d+)\s+0\s+R", kids.group(1))]
    if len(refs) != paginas:
        raise Fallo("/Kids tiene %d páginas" % len(refs))
    page = objeto(data, entradas[refs[0]])
    for clave in (b"MediaBox", b"Resources", b"Contents"):
        if b"/" + clave not in page:
            raise Fallo("la página no tiene /%s" % clave.decode())
    cont = valor(page, b"Contents")
    if cont is None:
        raise Fallo("/Contents no es una referencia")
    flujo = objeto(data, entradas[cont])
    m = re.search(rb"stream\r?\n", flujo)
    if not m:
        raise Fallo("el contenido no tiene stream")
    fin = flujo.rfind(b"endstream")
    crudo = flujo[m.end():fin]
    if crudo.endswith(b"\n"):
        crudo = crudo[:-1]
    if crudo.endswith(b"\r"):
        crudo = crudo[:-1]
    if b"/FlateDecode" in flujo[:m.start()]:
        try:
            crudo = zlib.decompress(crudo)
        except zlib.error as e:
            raise Fallo("el contenido no descomprime: %s" % e) from e
    if texto_esperado:
        buscado = texto_esperado.encode("cp1252", "ignore")
        if buscado not in crudo:
            raise Fallo("el contenido no incluye %r" % texto_esperado)
    if not data.rstrip().endswith(b"%%EOF"):
        raise Fallo("el archivo no termina en %%EOF")
    return True


if __name__ == "__main__":
    args = sys.argv[1:]
    ok = validar(args[0], args[1] if len(args) > 1 else None,
                 int(args[2]) if len(args) > 2 else 1)
    print("OK" if ok else "FALLO")
