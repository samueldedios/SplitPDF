#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
separar_certificados.py  -  Separador de certificados (Windows, macOS y Linux)
=============================================================================
Toma un PDF con un certificado por página, lo parte en un PDF por página y nombra
cada archivo con el nombre del participante.

Solo usa la biblioteca estándar de Python (3.8 o superior). No requiere pip.

VERSIÓN .EXE (sin Python)
  Este mismo programa se distribuye compilado como "Separar certificados.exe":
  no necesita Python ni instala nada (es portable). Se usa igual: arrastra el
  PDF sobre el .exe, o haz doble clic para elegir el PDF.

MULTIPLATAFORMA
  El mismo archivo funciona en Windows, macOS y Linux:
    Windows  -> Separar certificados.bat  o  Separar certificados.exe
    macOS    -> "Separar certificados.command"  (o  python3 separar_certificados.py)
    Linux    -> separar_certificados.sh          (o  python3 separar_certificados.py)
  Se adaptan solos: el límite de largo del nombre (MAX_PATH en Windows y 255
  bytes en macOS/Linux), la forma de abrir la carpeta al terminar, la
  comparación de mayúsculas (FAT/NTFS/APFS no distinguen; ext4 sí) y la
  normalización Unicode NFC/NFD de macOS.

NOMBRES DE ARCHIVO (importante)
  Los archivos se generan SIN espacios y SIN guiones: las palabras se unen con
  guion bajo, así:  Certificado_Juan_Perez_Garcia.pdf
  Reglas:
    - espacios, guiones (-), puntos, comas, barras, etc. se convierten en "_"
    - los "_" repetidos se reducen a uno y no queda "_" al inicio ni al final
    - los apóstrofos se quitan (O'Brien -> OBrien)
    - si el nombre viene en MAYÚSCULAS se pasa a Tipo Título (María, no MARÍA)
    - si dos páginas dan el mismo nombre: Juan_Perez.pdf, Juan_Perez(2).pdf, ...
    - si no se detecta el nombre: pagina_001.pdf, pagina_002.pdf, ...
  Opciones: --separador "_" | "." | "" (pegado)   y   --sin-acentos (Perez por Pérez)

USO RÁPIDO EN WINDOWS
  - Arrastra el PDF (o varios) sobre "Separar certificados.bat", o
  - doble clic en el .bat / en este .py: se abre una ventana para elegir el PDF.

USO POR CONSOLA (opciones avanzadas)
  py separar_certificados.py certificados.pdf
  py separar_certificados.py certificados.pdf --vista-previa
  py separar_certificados.py certificados.pdf --debug --vista-previa
  py separar_certificados.py certificados.pdf -o C:\\Salida --prefijo "Certificado - "
  py separar_certificados.py certificados.pdf --patron "otorga a:?\\s*(.+)"
  py separar_certificados.py certificados.pdf --linea 3
  py separar_certificados.py certificados.pdf --nombres participantes.txt
  py separar_certificados.py certificados.pdf --mayusculas titulo --sin-acentos
  py separar_certificados.py certificados.pdf --paginas 2-50 --lista-envio lista.csv
  py separar_certificados.py certificados.pdf --sobrescribir

CÓMO DETECTA EL NOMBRE (en este orden)
  1. --nombres lista.txt / .csv  -> un nombre por página, en orden (o por número de página).
  2. --patron "regex"            -> el grupo 1 de tu expresión regular.
  3. --linea N                   -> la línea N del texto de la página.
  4. Automático                  -> busca "Otorgado a", "Se otorga a", "Certifica que",
                                    "A favor de", "Nombre:", "Awarded to", etc. y, si no
                                    hay frase clave, elige el texto MÁS GRANDE de la
                                    página que parezca un nombre de persona.
  Si no encuentra nada, guarda la página como "pagina_001.pdf".

LIMITACIONES
  - PDF escaneado (solo imagen): no hay texto que leer; usa --nombres.
  - PDF con contraseña/cifrado: quita la protección antes
    (abrir el PDF > Imprimir > "Microsoft Print to PDF").
"""

import argparse
import base64
import copy
import csv
import os
import re
import subprocess
import sys
import unicodedata
import zlib
from pathlib import Path

VERSION = "2.1"

# --- plataforma --------------------------------------------------------------
# Todo el programa funciona en Windows, macOS y Linux; solo cambian estas
# pequeñas diferencias (límites de nombre, cómo se abre la carpeta, etc.).
ES_WINDOWS = os.name == "nt"
ES_MACOS = sys.platform == "darwin"
ES_LINUX = sys.platform.startswith("linux")
if ES_WINDOWS:
    NOMBRE_SO = "Windows"
elif ES_MACOS:
    NOMBRE_SO = "macOS"
elif ES_LINUX:
    NOMBRE_SO = "Linux"
else:
    NOMBRE_SO = sys.platform

for _s in (sys.stdout, sys.stderr):
    try:
        if (_s.encoding or "").lower() in ("ascii", "ansi_x3.4-1968", "us-ascii"):
            _s.reconfigure(encoding="utf-8", errors="replace")
        else:
            _s.reconfigure(errors="replace")
    except Exception:
        pass


# =============================================================================
#  LECTOR / ESCRITOR PDF MÍNIMO (solo biblioteca estándar)
# =============================================================================

class PDFError(Exception):
    pass


class Name(str):
    pass


class Keyword(str):
    pass


class PdfStr(bytes):
    pass


class Ref(object):
    __slots__ = ("num", "gen")

    def __init__(self, num, gen=0):
        self.num, self.gen = num, gen

    def __eq__(self, o):
        return isinstance(o, Ref) and o.num == self.num and o.gen == self.gen

    def __hash__(self):
        return hash((self.num, self.gen))


class Stream(object):
    def __init__(self, dct, raw):
        self.dict, self.raw = dct, raw


WS = b"\x00\t\n\x0c\r "
DELIM = b"()<>[]{}/%"
RE_INT = re.compile(rb"[+-]?\d+$")
RE_REAL = re.compile(rb"[+-]?(\d+\.\d*|\.\d+)$")
RE_REF = re.compile(rb"\s+(\d+)\s+R(?=[\s/\[\]<>()%]|$)")
RE_OBJ = re.compile(rb"\s*(\d+)\s+(\d+)\s+obj")


class Lexer(object):
    def __init__(self, data, pos=0, refs=True):
        self.d, self.p, self.n, self.refs = data, pos, len(data), refs

    def skip(self):
        d, n, p = self.d, self.n, self.p
        while p < n:
            c = d[p]
            if c in WS:
                p += 1
            elif c == 37:  # comentario %
                while p < n and d[p] not in (10, 13):
                    p += 1
            else:
                break
        self.p = p

    def obj(self):
        self.skip()
        d, p, n = self.d, self.p, self.n
        if p >= n:
            raise EOFError
        c = d[p]
        if c == 47:  # /Nombre
            p += 1
            s = p
            while p < n and d[p] not in WS and d[p] not in DELIM:
                p += 1
            raw = d[s:p]
            self.p = p
            if b"#" in raw:
                raw = re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]), raw)
            return Name(raw.decode("latin-1"))
        if c == 60:  # < o <<
            if d[p + 1:p + 2] == b"<":
                self.p = p + 2
                res = {}
                while True:
                    self.skip()
                    if self.p >= n:
                        raise EOFError
                    if d[self.p:self.p + 2] == b">>":
                        self.p += 2
                        return res
                    k = self.obj()
                    if isinstance(k, Name):
                        self.skip()
                        if d[self.p:self.p + 2] == b">>":
                            res[k] = None
                            continue
                        res[k] = self.obj()
            e = d.find(b">", p)
            if e < 0:
                e = n
            h = re.sub(rb"[^0-9A-Fa-f]", b"", d[p + 1:e])
            if len(h) % 2:
                h += b"0"
            self.p = e + 1
            return PdfStr(bytes.fromhex(h.decode("ascii")))
        if c == 40:
            return self._literal()
        if c == 91:  # [
            self.p = p + 1
            arr = []
            while True:
                self.skip()
                if self.p >= n:
                    raise EOFError
                if d[self.p] == 93:
                    self.p += 1
                    return arr
                arr.append(self.obj())
        if c in b")]>{}":
            self.p = p + 1
            return Keyword(chr(c))
        s = p
        while p < n and d[p] not in WS and d[p] not in DELIM:
            p += 1
        tok = d[s:p]
        self.p = p
        if RE_INT.match(tok):
            v = int(tok)
            if self.refs and v >= 0:
                m = RE_REF.match(d, p)
                if m:
                    self.p = m.end()
                    return Ref(v, int(m.group(1)))
            return v
        if RE_REAL.match(tok):
            return float(tok)
        if tok == b"true":
            return True
        if tok == b"false":
            return False
        if tok == b"null":
            return None
        return Keyword(tok.decode("latin-1"))

    def _literal(self):
        d, n = self.d, self.n
        p = self.p + 1
        depth = 1
        out = bytearray()
        esc = {110: 10, 114: 13, 116: 9, 98: 8, 102: 12}
        while p < n:
            c = d[p]
            if c == 92:  # barra invertida
                p += 1
                if p >= n:
                    break
                c = d[p]
                if c in esc:
                    out.append(esc[c])
                    p += 1
                elif 48 <= c <= 55:
                    j = p
                    while j < p + 3 and j < n and 48 <= d[j] <= 55:
                        j += 1
                    out.append(int(d[p:j], 8) & 255)
                    p = j
                elif c == 13:
                    p += 1
                    if p < n and d[p] == 10:
                        p += 1
                elif c == 10:
                    p += 1
                else:
                    out.append(c)
                    p += 1
                continue
            if c == 40:
                depth += 1
            elif c == 41:
                depth -= 1
                if depth == 0:
                    p += 1
                    break
            out.append(c)
            p += 1
        self.p = p
        return PdfStr(bytes(out))


def inflate(b):
    try:
        return zlib.decompress(b)
    except zlib.error:
        pass
    for wbits in (15, -15):
        dec = zlib.decompressobj(wbits)
        src = b if wbits == 15 else b[2:]
        out = bytearray()
        try:
            for i in range(0, len(src), 256):
                out += dec.decompress(src[i:i + 256])
        except zlib.error:
            pass
        if out:
            return bytes(out)
    return b""


def lzw_decode(data, early=1):
    """LZW de PDF (filtro LZWDecode), sin dependencias."""
    out = bytearray()
    tabla = [bytes([i]) for i in range(256)] + [b"", b""]
    bits, buf, nbits, prev = 9, 0, 0, None
    i, n = 0, len(data)
    while True:
        while nbits < bits:
            if i >= n:
                return bytes(out)
            buf = (buf << 8) | data[i]
            i += 1
            nbits += 8
        nbits -= bits
        code = (buf >> nbits) & ((1 << bits) - 1)
        if code == 256:
            tabla = [bytes([j]) for j in range(256)] + [b"", b""]
            bits, prev = 9, None
            continue
        if code == 257:
            break
        if prev is None:
            entrada = tabla[code]
        elif code < len(tabla):
            entrada = tabla[code]
            tabla.append(prev + entrada[:1])
        elif code == len(tabla):
            entrada = prev + prev[:1]
            tabla.append(entrada)
        else:
            break
        out += entrada
        prev = entrada
        if len(tabla) + early >= (1 << bits) and bits < 12:
            bits += 1
    return bytes(out)


def rle_decode(data):
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        L = data[i]
        i += 1
        if L == 128:
            break
        if L < 128:
            out += data[i:i + L + 1]
            i += L + 1
        else:
            if i < n:
                out += bytes([data[i]]) * (257 - L)
            i += 1
    return bytes(out)


def png_unpredict(data, cols, colors, bpc):
    bpp = max(1, colors * bpc // 8)
    rowlen = (cols * colors * bpc + 7) // 8
    out = bytearray()
    prev = bytearray(rowlen)
    i = 0
    while i < len(data):
        ft = data[i]
        row = bytearray(data[i + 1:i + 1 + rowlen])
        i += rowlen + 1
        row.extend(b"\0" * (rowlen - len(row)))
        for j in range(rowlen):
            a = row[j - bpp] if j >= bpp else 0
            b = prev[j]
            c = prev[j - bpp] if j >= bpp else 0
            if ft == 1:
                row[j] = (row[j] + a) & 255
            elif ft == 2:
                row[j] = (row[j] + b) & 255
            elif ft == 3:
                row[j] = (row[j] + ((a + b) >> 1)) & 255
            elif ft == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[j] = (row[j] + pr) & 255
        out += row
        prev = row
    return bytes(out)


class PDF(object):
    def __init__(self, data):
        if b"%PDF" not in data[:1024]:
            raise PDFError("El archivo no parece ser un PDF.")
        self.d = data
        self.xref = {}
        self.trailer = {}
        self.cache = {}
        self.objstm = {}
        self.rebuilt = False
        try:
            self._read_xref()
        except Exception:
            self.xref, self.trailer = {}, {}
        if "Root" not in self.trailer or not isinstance(self.r(self.trailer.get("Root")), dict):
            self._rebuild()
        if self.trailer.get("Encrypt") is not None:
            raise PDFError("El PDF está cifrado/protegido. Quita la protección (Imprimir > "
                           "'Microsoft Print to PDF') y vuelve a intentarlo.")

    # --- tabla de referencias cruzadas ---------------------------------------
    def _read_xref(self):
        d = self.d
        i = d.rfind(b"startxref")
        if i < 0:
            raise PDFError("Sin startxref")
        m = re.match(rb"startxref\s+(\d+)", d[i:])
        if not m:
            raise PDFError("startxref ilegible")
        off = int(m.group(1))
        seen = set()
        while isinstance(off, int) and off not in seen and off < len(d):
            seen.add(off)
            lx = Lexer(d, off)
            lx.skip()
            if d.startswith(b"xref", lx.p):
                tr = self._xref_table(lx.p + 4)
                if isinstance(tr.get("XRefStm"), int):
                    self._xref_stream(tr["XRefStm"])
            else:
                tr = self._xref_stream(off)
            for k, v in tr.items():
                self.trailer.setdefault(k, v)
            off = tr.get("Prev")

    def _xref_table(self, pos):
        d = self.d
        lx = Lexer(d, pos)
        sub = re.compile(rb"(\d+)\s+(\d+)")
        ent = re.compile(rb"(\d{1,10})\s+(\d{1,5})\s+([nf])")
        while True:
            lx.skip()
            if d.startswith(b"trailer", lx.p):
                lx.p += 7
                return lx.obj()
            m = sub.match(d, lx.p)
            if not m:
                raise PDFError("xref")
            start, count = int(m.group(1)), int(m.group(2))
            lx.p = m.end()
            for k in range(count):
                lx.skip()
                e = ent.match(d, lx.p)
                if not e:
                    raise PDFError("xref")
                lx.p = e.end()
                if e.group(3) == b"n":
                    self.xref.setdefault(start + k, ("o", int(e.group(1))))
                else:
                    self.xref.setdefault(start + k, None)

    def _xref_stream(self, off):
        _, _, st = self._parse_indirect(off)
        dct = st.dict
        data = decode_stream(st, self)
        W = [int(x) for x in dct["W"]]
        idx = dct.get("Index") or [0, int(dct["Size"])]
        rl = sum(W)
        pos = 0
        for a in range(0, len(idx) - 1, 2):
            s, c = int(idx[a]), int(idx[a + 1])
            for k in range(c):
                rec = data[pos:pos + rl]
                pos += rl
                f, q = [], 0
                for w in W:
                    f.append(int.from_bytes(rec[q:q + w], "big") if w else 0)
                    q += w
                t = f[0] if W[0] else 1
                if t == 1:
                    self.xref.setdefault(s + k, ("o", f[1]))
                elif t == 2:
                    self.xref.setdefault(s + k, ("s", f[1], f[2]))
                elif t == 0:
                    self.xref.setdefault(s + k, None)
        return dct

    def _rebuild(self):
        """Reconstruye el índice escaneando el archivo (PDF dañado o poco estándar)."""
        self.rebuilt = True
        self.cache, self.objstm = {}, {}
        self.xref = {}
        for m in re.finditer(rb"(?<![0-9])(\d+)\s+(\d+)\s+obj\b", self.d):
            self.xref[int(m.group(1))] = ("o", m.start(1))
        tr = {}
        for m in re.finditer(rb"trailer", self.d):
            try:
                t = Lexer(self.d, m.end()).obj()
                if isinstance(t, dict):
                    tr.update(t)
            except Exception:
                pass
        for n in list(self.xref):
            o = self.get(n)
            if isinstance(o, Stream):
                t = o.dict.get("Type")
                if t == "ObjStm":
                    try:
                        for i, (num, _) in enumerate(self._load_objstm(n)[2]):
                            self.xref.setdefault(num, ("s", n, i))
                    except Exception:
                        pass
                elif t == "XRef":
                    for k in ("Root", "Info", "Encrypt"):
                        if k in o.dict and k not in tr:
                            tr[k] = o.dict[k]
        if not isinstance(self.r(tr.get("Root")), dict):
            for n in list(self.xref):
                o = self.get(n)
                if isinstance(o, dict) and o.get("Type") == "Catalog":
                    tr["Root"] = Ref(n, 0)
                    break
        if not isinstance(self.r(tr.get("Root")), dict):
            raise PDFError("No se pudo leer la estructura del PDF (¿está dañado o protegido?).")
        self.trailer = tr

    # --- objetos ---------------------------------------------------------------
    def _parse_indirect(self, off):
        d = self.d
        m = RE_OBJ.match(d, off)
        if not m:
            raise PDFError("objeto")
        lx = Lexer(d, m.end())
        o = lx.obj()
        lx.skip()
        if isinstance(o, dict) and d.startswith(b"stream", lx.p):
            p = lx.p + 6
            if d[p:p + 2] == b"\r\n":
                p += 2
            elif d[p:p + 1] in (b"\n", b"\r"):
                p += 1
            L = o.get("Length")
            if isinstance(L, Ref):
                try:
                    L = self.get(L)
                except Exception:
                    L = None
            raw = None
            if isinstance(L, int) and L >= 0 and d[p + L:p + L + 40].lstrip().startswith(b"endstream"):
                raw = d[p:p + L]
            if raw is None:
                e = d.find(b"endstream", p)
                if e < 0:
                    e = len(d)
                raw = d[p:e]
                if raw.endswith(b"\r\n"):
                    raw = raw[:-2]
                elif raw.endswith(b"\n") or raw.endswith(b"\r"):
                    raw = raw[:-1]
            o = Stream(o, raw)
        return int(m.group(1)), int(m.group(2)), o

    def _load_objstm(self, stm):
        if stm not in self.objstm:
            s = self.get(stm)
            data = decode_stream(s, self)
            N, first = int(s.dict["N"]), int(s.dict["First"])
            lx = Lexer(data, 0, refs=False)
            pairs = [(lx.obj(), lx.obj()) for _ in range(N)]
            self.objstm[stm] = (data, first, pairs)
        return self.objstm[stm]

    def get(self, r):
        n = r.num if isinstance(r, Ref) else r
        if n in self.cache:
            return self.cache[n]
        self.cache[n] = None  # evita ciclos
        e = self.xref.get(n)
        o = None
        try:
            if e is not None:
                if e[0] == "o":
                    num, _, o = self._parse_indirect(e[1])
                    if num != n:
                        raise PDFError("desfase")
                else:
                    data, first, pairs = self._load_objstm(e[1])
                    off = None
                    for a, b in pairs:
                        if a == n:
                            off = b
                            break
                    if off is None and e[2] is not None:
                        off = pairs[e[2]][1]
                    o = Lexer(data, first + off).obj()
        except Exception:
            if not self.rebuilt:
                try:
                    self._rebuild()
                    return self.get(n)
                except PDFError:
                    o = None
            else:
                o = None
        self.cache[n] = o
        return o

    def r(self, o):
        """Resuelve una referencia indirecta."""
        k = 0
        while isinstance(o, Ref) and k < 20:
            o = self.get(o)
            k += 1
        return o

    # --- páginas ---------------------------------------------------------------
    def pages(self):
        root = self.r(self.trailer["Root"])
        out = []
        seen = set()
        inherit = ("Resources", "MediaBox", "CropBox", "Rotate")

        def walk(ref, node, inh, depth):
            node = self.r(node)
            if not isinstance(node, dict) or depth > 50:
                return
            key = ref.num if isinstance(ref, Ref) else id(node)
            if key in seen:
                return
            seen.add(key)
            kids = self.r(node.get("Kids"))
            if node.get("Type") != "Page" and isinstance(kids, list):
                inh2 = dict(inh)
                for k in inherit:
                    if k in node:
                        inh2[k] = node[k]
                for kid in kids:
                    walk(kid, kid, inh2, depth + 1)
            else:
                out.append((ref, node, inh))

        walk(root.get("Pages"), root.get("Pages"), {}, 0)
        return out


def decode_stream(s, pdf):
    if not isinstance(s, Stream):
        return b""
    flt = pdf.r(s.dict.get("Filter"))
    prm = pdf.r(s.dict.get("DecodeParms", s.dict.get("DP")))
    if flt is None:
        return s.raw
    flts = flt if isinstance(flt, list) else [flt]
    prms = prm if isinstance(prm, list) else [prm] * len(flts)
    data = s.raw
    for i, name in enumerate(flts):
        name = pdf.r(name)
        p = pdf.r(prms[i]) if i < len(prms) else None
        if name in ("FlateDecode", "Fl"):
            data = inflate(data)
            if isinstance(p, dict) and int(pdf.r(p.get("Predictor", 1)) or 1) >= 10:
                data = png_unpredict(data, int(pdf.r(p.get("Columns", 1))),
                                     int(pdf.r(p.get("Colors", 1))),
                                     int(pdf.r(p.get("BitsPerComponent", 8))))
        elif name in ("ASCIIHexDecode", "AHx"):
            h = re.sub(rb"[^0-9A-Fa-f]", b"", data.split(b">")[0])
            data = bytes.fromhex((h + b"0" * (len(h) % 2)).decode())
        elif name in ("ASCII85Decode", "A85"):
            t = re.sub(rb"\s", b"", data)
            if t.startswith(b"<~"):
                t = t[2:]
            t = t.split(b"~>")[0]
            data = base64.a85decode(t)
        elif name in ("LZWDecode", "LZW"):
            early = 1
            if isinstance(p, dict) and p.get("EarlyChange") is not None:
                early = int(pdf.r(p.get("EarlyChange")))
            data = lzw_decode(data, early)
        elif name in ("RunLengthDecode", "RL"):
            data = rle_decode(data)
        elif name in ("DCTDecode", "JPXDecode", "CCITTFaxDecode", "JBIG2Decode"):
            # imágenes: no contienen texto, no hace falta decodificarlas
            return b""
        else:
            raise PDFError("Filtro no soportado: %s" % name)
    return data


# --- escritura de una página como PDF independiente ---------------------------

def _ser_name(n):
    out = bytearray(b"/")
    for b in n.encode("latin-1", "replace"):
        if b < 33 or b > 126 or b in b"#()<>[]{}/%":
            out += b"#%02X" % b
        else:
            out.append(b)
    return bytes(out)


def ser(o):
    if o is None:
        return b"null"
    if o is True:
        return b"true"
    if o is False:
        return b"false"
    if isinstance(o, Name):
        return _ser_name(o)
    if isinstance(o, Keyword):
        return o.encode("latin-1")
    if isinstance(o, (bytes, bytearray)):
        return b"<" + bytes(o).hex().encode() + b">"
    if isinstance(o, int):
        return str(o).encode()
    if isinstance(o, float):
        s = ("%.6f" % o).rstrip("0").rstrip(".")
        return (s if s not in ("", "-", "-0") else "0").encode()
    if isinstance(o, Ref):
        return b"%d %d R" % (o.num, o.gen)
    if isinstance(o, list):
        return b"[" + b" ".join(ser(x) for x in o) + b"]"
    if isinstance(o, dict):
        return b"<<" + b"".join(_ser_name(k) + b" " + ser(v) for k, v in o.items()) + b">>"
    if isinstance(o, str):
        return o.encode("latin-1", "replace")
    raise PDFError("No se puede serializar %r" % type(o))


def write_single_page(pdf, pref, page, inh, destino):
    nueva = dict(page)
    for k, v in inh.items():
        nueva.setdefault(k, v)
    for k in ("Parent", "B"):
        nueva.pop(k, None)
    nueva.setdefault(Name("MediaBox"), [0, 0, 612, 792])
    nueva.setdefault(Name("Resources"), {})

    mapping = {}
    if isinstance(pref, Ref):
        mapping[pref.num] = 3
    objs = {}
    cola = []
    sig = [4]

    def conv(o):
        if isinstance(o, Ref):
            if o.num in mapping:
                return Ref(mapping[o.num], 0)
            t = pdf.get(o)
            if t is None or (isinstance(t, dict) and t.get("Type") in ("Page", "Pages")):
                return None  # no arrastrar otras páginas
            n = sig[0]
            sig[0] += 1
            mapping[o.num] = n
            cola.append((n, t))
            return Ref(n, 0)
        if isinstance(o, dict):
            res = dict((k, conv(v)) for k, v in o.items())
            if res.get("Type") == "Annot":
                res.pop("P", None)  # /P apuntaría a la página original
            return res
        if isinstance(o, list):
            return [conv(v) for v in o]
        return o

    pagina = conv(nueva)
    pagina["Parent"] = Ref(2, 0)
    pagina["Type"] = Name("Page")
    objs[1] = {Name("Type"): Name("Catalog"), Name("Pages"): Ref(2, 0)}
    objs[2] = {Name("Type"): Name("Pages"), Name("Kids"): [Ref(3, 0)], Name("Count"): 1}
    objs[3] = pagina
    while cola:
        n, t = cola.pop()
        if isinstance(t, Stream):
            dct = conv(t.dict)
            objs[n] = Stream(dct, t.raw)
        else:
            objs[n] = conv(t)

    buf = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    maxn = max(objs)
    offs = {}
    for n in range(1, maxn + 1):
        o = objs.get(n)
        offs[n] = len(buf)
        buf += b"%d 0 obj\n" % n
        if isinstance(o, Stream):
            dct = dict(o.dict)
            dct[Name("Length")] = len(o.raw)
            buf += ser(dct) + b"\nstream\n" + o.raw + b"\nendstream"
        else:
            buf += ser(o)
        buf += b"\nendobj\n"
    xref = len(buf)
    buf += b"xref\n0 %d\n0000000000 65535 f \n" % (maxn + 1)
    for n in range(1, maxn + 1):
        buf += b"%010d 00000 n \n" % offs[n]
    buf += b"trailer\n<</Size %d /Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (maxn + 1, xref)
    with open(destino, "wb") as f:
        f.write(buf)


# =============================================================================
#  EXTRACCIÓN DE TEXTO
# =============================================================================

GLYPHS = {
    "space": " ", "nbspace": " ", "exclam": "!", "quotedbl": '"', "numbersign": "#",
    "dollar": "$", "percent": "%", "ampersand": "&", "quotesingle": "'", "quoteright": "'",
    "quoteleft": "'", "parenleft": "(", "parenright": ")", "asterisk": "*", "plus": "+",
    "comma": ",", "hyphen": "-", "minus": "-", "period": ".", "slash": "/", "colon": ":",
    "semicolon": ";", "less": "<", "equal": "=", "greater": ">", "question": "?", "at": "@",
    "bracketleft": "[", "backslash": "\\", "bracketright": "]", "underscore": "_",
    "quotedblleft": '"', "quotedblright": '"', "endash": "-", "emdash": "-", "degree": "\u00b0",
    "ordfeminine": "\u00aa", "ordmasculine": "\u00ba", "exclamdown": "\u00a1",
    "questiondown": "\u00bf", "bullet": "\u2022", "ellipsis": "...", "fi": "fi",
    "fl": "fl", "ff": "ff", "periodcentered": "\u00b7", "guillemotleft": "\u00ab",
    "guillemotright": "\u00bb", "germandbls": "\u00df", "ae": "\u00e6", "oe": "\u0153",
    "oslash": "\u00f8", "aring": "\u00e5",
}
for _i, _d in enumerate("zero one two three four five six seven eight nine".split()):
    GLYPHS[_d] = str(_i)
for _l in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
    for _suf, _un in (("acute", "ACUTE"), ("grave", "GRAVE"), ("dieresis", "DIAERESIS"),
                      ("circumflex", "CIRCUMFLEX"), ("tilde", "TILDE"), ("cedilla", "CEDILLA"),
                      ("ring", "RING ABOVE")):
        try:
            GLYPHS[_l + _suf] = unicodedata.lookup("LATIN %s LETTER %s WITH %s" % (
                "SMALL" if _l.islower() else "CAPITAL", _l.upper(), _un))
        except KeyError:
            pass


def glyph_to_uni(g):
    g = g.split(".")[0].split("_")[0]
    if g in GLYPHS:
        return GLYPHS[g]
    if len(g) == 1:
        return g
    m = re.match(r"^uni([0-9A-Fa-f]{4})", g) or re.match(r"^u([0-9A-Fa-f]{4,6})$", g)
    if m:
        try:
            return chr(int(m.group(1), 16))
        except ValueError:
            return ""
    return ""


def parse_cmap(data):
    m = {}
    lens = set()

    def u16(h):
        h = re.sub(rb"\s", b"", h)
        try:
            return bytes.fromhex(h.decode()).decode("utf-16-be", "ignore").replace("\x00", "")
        except ValueError:
            return ""

    for b in re.finditer(rb"begincodespacerange(.*?)endcodespacerange", data, re.S):
        for h in re.findall(rb"<([0-9A-Fa-f]+)>", b.group(1)):
            lens.add(len(h) // 2)
    for b in re.finditer(rb"beginbfchar(.*?)endbfchar", data, re.S):
        t = re.findall(rb"<([0-9A-Fa-f\s]*)>", b.group(1))
        for i in range(0, len(t) - 1, 2):
            m[int(re.sub(rb"\s", b"", t[i]) or b"0", 16)] = u16(t[i + 1])
    for b in re.finditer(rb"beginbfrange(.*?)endbfrange", b"" + data, re.S):
        for r in re.finditer(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f\s]*>|\[[^\]]*\])",
                             b.group(1)):
            lo, hi, dst = int(r.group(1), 16), int(r.group(2), 16), r.group(3)
            if dst.startswith(b"["):
                for k, it in enumerate(re.findall(rb"<([0-9A-Fa-f\s]*)>", dst)):
                    m[lo + k] = u16(it)
            else:
                h = re.sub(rb"[^0-9A-Fa-f]", b"", dst)
                if not h:
                    continue
                base = int(h, 16)
                nb = len(h) // 2
                for c in range(lo, min(hi, lo + 65535) + 1):
                    try:
                        m[c] = (base + c - lo).to_bytes(nb, "big").decode("utf-16-be", "ignore")
                    except OverflowError:
                        break
    return m, lens


class Font(object):
    def __init__(self, pdf, fd):
        r = pdf.r
        self.two = r(fd.get("Subtype")) == "Type0"
        self.tu, lens = {}, set()
        tu = r(fd.get("ToUnicode"))
        if isinstance(tu, Stream):
            try:
                self.tu, lens = parse_cmap(decode_stream(tu, pdf))
            except Exception:
                self.tu = {}
        if self.two and lens == {1}:
            self.two = False
        self.widths, self.dw, self.diff, self.codec = {}, 0.0, {}, "cp1252"
        if self.two:
            desc = r(fd.get("DescendantFonts"))
            desc = r(desc[0]) if isinstance(desc, list) and desc else {}
            desc = desc if isinstance(desc, dict) else {}
            self.dw = float(r(desc.get("DW", 1000)) or 1000)
            W = r(desc.get("W")) or []
            i = 0
            while i < len(W):
                c = r(W[i])
                nxt = r(W[i + 1]) if i + 1 < len(W) else None
                if isinstance(nxt, list):
                    for k, w in enumerate(nxt):
                        self.widths[c + k] = float(r(w) or 0)
                    i += 2
                elif i + 2 < len(W):
                    for cc in range(int(c), int(nxt) + 1):
                        self.widths[cc] = float(r(W[i + 2]) or 0)
                    i += 3
                else:
                    break
        else:
            fc = int(r(fd.get("FirstChar", 0)) or 0)
            for k, w in enumerate(r(fd.get("Widths")) or []):
                self.widths[fc + k] = float(r(w) or 0)
            desc = r(fd.get("FontDescriptor"))
            mw = r(desc.get("MissingWidth")) if isinstance(desc, dict) else None
            self.dw = float(mw) if mw else (0.0 if self.widths else 500.0)
            enc = r(fd.get("Encoding"))
            if isinstance(enc, dict):
                base = r(enc.get("BaseEncoding"))
                if base == "MacRomanEncoding":
                    self.codec = "mac_roman"
                code = 0
                for it in r(enc.get("Differences")) or []:
                    it = r(it)
                    if isinstance(it, int):
                        code = it
                    elif isinstance(it, str):
                        self.diff[code] = glyph_to_uni(it)
                        code += 1
            elif enc == "MacRomanEncoding":
                self.codec = "mac_roman"

    def decode(self, s, fs, tc, tw, th):
        out = []
        adv = 0.0
        if self.two:
            codes = [(int.from_bytes(s[i:i + 2], "big"), 2) for i in range(0, len(s), 2)]
        else:
            codes = [(b, 1) for b in s]
        for code, nb in codes:
            if code in self.tu:
                u = self.tu[code]
            elif self.two:
                u = ""
            elif code in self.diff:
                u = self.diff[code]
            else:
                u = bytes([code]).decode(self.codec, "ignore")
            out.append(u)
            w = self.widths.get(code, self.dw) / 1000.0
            adv += (w * fs + tc + (tw if (nb == 1 and code == 32) else 0)) * th
        return "".join(out), adv


IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mmul(m1, m2):
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (a1 * a2 + b1 * c2, a1 * b2 + b1 * d2,
            c1 * a2 + d1 * c2, c1 * b2 + d1 * d2,
            e1 * a2 + f1 * c2 + e2, e1 * b2 + f1 * d2 + f2)


def _nums(ops, k):
    v = [float(x) for x in ops[-k:] if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return v if len(v) == k else None


def run_content(pdf, data, res, ctm, chunks, fonts, depth=0):
    res = pdf.r(res)
    res = res if isinstance(res, dict) else {}
    font_res = pdf.r(res.get("Font")) or {}
    xobj_res = pdf.r(res.get("XObject")) or {}
    lx = Lexer(data, 0, refs=False)
    ops = []
    stack = []
    tm = lm = IDENT
    font, fs, tc, tw, th, tl, rise = None, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0
    re_id = re.compile(rb"\sID\s")
    re_ei = re.compile(rb"\sEI(?=\s|$)")
    # Texto recortado por un clipping degenerado: es la capa de texto "invisible"
    # de algunos diseños, con posiciones poco fiables. Para esas líneas no se
    # inventan espacios a partir de la coordenada x.
    recortado = False
    clip_pendiente = None
    alfa_texto = 1.0
    modo_texto = 0

    def show(s):
        nonlocal tm
        if font is None or not isinstance(s, bytes):
            return
        txt, adv = font.decode(s, fs, tc, tw, th)
        trm = mmul((fs * th, 0, 0, fs, 0, rise), mmul(tm, ctm))
        tm = mmul((1, 0, 0, 1, adv, 0), tm)
        end = mmul(tm, ctm)
        size = abs(trm[3]) or abs(trm[2]) or abs(fs)
        invisible = recortado or alfa_texto <= 0.01 or modo_texto in (3, 7)
        if txt:
            chunks.append((trm[4], trm[5], end[4], size, txt, invisible))

    while True:
        try:
            o = lx.obj()
        except EOFError:
            break
        except Exception:
            lx.p += 1
            continue
        if not isinstance(o, Keyword):
            ops.append(o)
            continue
        op = str(o)
        try:
            if op == "BI":
                m = re_id.search(data, lx.p)
                m2 = re_ei.search(data, m.end()) if m else None
                lx.p = m2.end() if m2 else len(data)
            elif op == "q":
                stack.append((ctm, recortado, alfa_texto, modo_texto))
            elif op == "Q":
                if stack:
                    ctm, recortado, alfa_texto, modo_texto = stack.pop()
            elif op == "cm":
                v = _nums(ops, 6)
                if v:
                    ctm = mmul(tuple(v), ctm)
            elif op == "gs" and ops and isinstance(ops[-1], str):
                egs = pdf.r(res.get("ExtGState")) or {}
                estado = pdf.r(egs.get(ops[-1])) if isinstance(egs, dict) else None
                if isinstance(estado, dict):
                    ca = pdf.r(estado.get("ca"))
                    if isinstance(ca, (int, float)):
                        alfa_texto = float(ca)
            elif op == "Tr" and ops:
                v = ops[-1]
                if isinstance(v, (int, float)):
                    modo_texto = int(v)
            elif op == "re":
                v = _nums(ops, 4)
                if v:
                    x, y, w, h = v
                    xs, ys = [], []
                    for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
                        xs.append(ctm[0] * px + ctm[2] * py + ctm[4])
                        ys.append(ctm[1] * px + ctm[3] * py + ctm[5])
                    clip_pendiente = (max(xs) - min(xs)) * (max(ys) - min(ys)) < 0.5
            elif op in ("n", "f", "F", "f*", "S", "s", "B", "B*", "b", "b*"):
                if clip_pendiente is not None:
                    recortado = recortado or clip_pendiente
                    clip_pendiente = None
            elif op == "BT":
                tm = lm = IDENT
            elif op == "Tf" and len(ops) >= 2:
                fd = pdf.r(font_res.get(ops[-2])) if isinstance(ops[-2], str) else None
                if isinstance(fd, dict):
                    if id(fd) not in fonts:
                        fonts[id(fd)] = (fd, Font(pdf, fd))
                    font = fonts[id(fd)][1]
                else:
                    font = None
                fs = float(ops[-1]) if isinstance(ops[-1], (int, float)) else fs
            elif op in ("Tc", "Tw", "Tz", "TL", "Ts") and ops:
                v = float(ops[-1]) if isinstance(ops[-1], (int, float)) else 0.0
                if op == "Tc":
                    tc = v
                elif op == "Tw":
                    tw = v
                elif op == "Tz":
                    th = v / 100.0
                elif op == "TL":
                    tl = v
                else:
                    rise = v
            elif op in ("Td", "TD"):
                v = _nums(ops, 2)
                if v:
                    if op == "TD":
                        tl = -v[1]
                    lm = mmul((1, 0, 0, 1, v[0], v[1]), lm)
                    tm = lm
            elif op == "Tm":
                v = _nums(ops, 6)
                if v:
                    tm = lm = tuple(v)
            elif op == "T*":
                lm = mmul((1, 0, 0, 1, 0, -tl), lm)
                tm = lm
            elif op == "Tj" and ops:
                show(ops[-1])
            elif op == "'" and ops:
                lm = mmul((1, 0, 0, 1, 0, -tl), lm)
                tm = lm
                show(ops[-1])
            elif op == '"' and len(ops) >= 3:
                tw, tc = float(ops[-3]), float(ops[-2])
                lm = mmul((1, 0, 0, 1, 0, -tl), lm)
                tm = lm
                show(ops[-1])
            elif op == "TJ" and ops and isinstance(ops[-1], list):
                for el in ops[-1]:
                    if isinstance(el, bytes):
                        show(el)
                    elif isinstance(el, (int, float)):
                        tm = mmul((1, 0, 0, 1, -float(el) / 1000.0 * fs * th, 0), tm)
            elif op == "Do" and ops and depth < 8:
                xo = pdf.r(xobj_res.get(ops[-1])) if isinstance(ops[-1], str) else None
                if isinstance(xo, Stream) and xo.dict.get("Subtype") == "Form":
                    mat = pdf.r(xo.dict.get("Matrix"))
                    mat = tuple(float(pdf.r(x)) for x in mat) if isinstance(mat, list) and len(mat) == 6 else IDENT
                    run_content(pdf, decode_stream(xo, pdf), xo.dict.get("Resources", res),
                                mmul(mat, ctm), chunks, fonts, depth + 1)
        except Exception:
            pass
        ops = []


def chunks_to_lines(chunks):
    """Agrupa los fragmentos de texto en líneas: (texto, y, tamaño de letra, x)."""
    lineas = []
    for c in sorted(chunks, key=lambda c: (-c[1], c[0])):
        tam = max(c[3], 1)
        if lineas and abs(lineas[-1]["y"] - c[1]) <= 0.45 * max(tam, lineas[-1]["tam"]):
            lineas[-1]["chunks"].append(c)
        else:
            lineas.append({"y": c[1], "tam": tam, "chunks": [c]})
    out = []
    for ln in lineas:
        cs = sorted(ln["chunks"], key=lambda c: c[0])
        txt = cs[0][4]
        for prev, c in zip(cs, cs[1:]):
            gap = c[0] - prev[2]
            ancho_medio = (prev[2] - prev[0]) / max(1, len(prev[4]))
            umbral = max(0.18 * max(c[3], 1), 0.34 * ancho_medio)
            if (gap > umbral and not txt.endswith(" ") and not c[4].startswith(" ")
                    and not prev[5] and not c[5]):
                txt += " "
            txt += c[4]
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt:
            out.append({"texto": txt, "y": ln["y"], "tam": max(ln["tam"], max(c[3] for c in cs)),
                        "x": cs[0][0]})
    return out


def _texto_campos_formulario(pdf, page):
    """Texto de los campos de formulario (AcroForm) de la página: muchos
    certificados generados con Word/Adobe escriben el nombre ahí, no en el
    contenido de la página."""
    salida = []
    notas = pdf.r(page.get("Annots"))
    if not isinstance(notas, list):
        return salida
    for a in notas:
        a = pdf.r(a)
        if not isinstance(a, dict):
            continue
        if a.get("Subtype") not in (None, "Widget"):
            continue
        v = pdf.r(a.get("V"))
        texto = ""
        if isinstance(v, bytes):
            if v[:2] == b"\xfe\xff":
                texto = v[2:].decode("utf-16-be", "ignore")
            else:
                try:
                    texto = v.decode("cp1252")
                except Exception:
                    texto = v.decode("latin-1", "ignore")
        elif isinstance(v, str):
            texto = v
        texto = re.sub(r"\s+", " ", texto).strip()
        if texto and re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", texto):
            salida.append(texto)
    return salida


def lineas_pagina(pdf, page, inh):
    page = dict(page)
    for k, v in inh.items():
        page.setdefault(k, v)
    cont = pdf.r(page.get("Contents"))
    partes = cont if isinstance(cont, list) else [cont]
    trozos = []
    for p in partes:
        if p is not None:
            try:
                trozos.append(decode_stream(pdf.r(p), pdf))
            except PDFError:
                pass
    chunks = []
    run_content(pdf, b"\n".join(trozos), page.get("Resources"), IDENT, chunks, {})
    return chunks_to_lines(chunks)


def campos_pagina(pdf, page, inh):
    """Nombres escritos en los campos de formulario (AcroForm) de la página."""
    page = dict(page)
    for k, v in inh.items():
        page.setdefault(k, v)
    return _texto_campos_formulario(pdf, page)


def page_text(pdf, page, inh):
    return "\n".join(ln["texto"] for ln in lineas_pagina(pdf, page, inh))


# =============================================================================
#  DETECCIÓN DEL NOMBRE
# =============================================================================

FRASES_CLAVE = [
    r"otorgad[oa]s?\s+a",
    r"(?:se\s+)?(?:le\s+)?otorga(?:mos)?\s+(?:el\s+|la\s+)?(?:presente\s+|siguiente\s+)?"
    r"(?:certificado|diploma|constancia|reconocimiento|menci[oó]n)?\s*(?:a|al)\b",
    r"(?:se\s+)?(?:le\s+)?confiere(?:mos)?\s+(?:el\s+|la\s+)?(?:presente\s+|siguiente\s+)?"
    r"(?:certificado|diploma|constancia|reconocimiento|menci[oó]n)?\s*(?:a|al)\b",
    r"(?:se\s+)?(?:le\s+)?concede(?:mos)?\s+(?:el\s+|la\s+)?(?:presente\s+|siguiente\s+)?"
    r"(?:certificado|diploma|constancia|reconocimiento|menci[oó]n)?\s*(?:a|al)\b",
    r"entregad[oa]s?\s+a",
    r"concedid[oa]s?\s+a",
    r"a\s+favor\s+de",
    r"en\s+favor\s+de",
    r"a\s+nombre\s+de",
    r"certificamos?\s+que",
    r"se\s+certifica\s+que",
    r"certifica\s+que",
    r"hace(?:mos)?\s+constar\s+que",
    r"deja(?:mos)?\s+constancia\s+que",
    r"reconocimiento\s+a",
    r"awarded\s+to",
    r"presented\s+to",
    r"certifies\s+that",
    r"this\s+is\s+to\s+certify\s+that",
    r"has\s+(?:successfully\s+)?completed",
    r"ha\s+(?:completado|cumplido|aprobado)\s+(?:con\s+[eé]xito)?",
    r"particip[oó]\s+en",
    r"nombre\s*(?:y\s+apellidos)?\s*:",
    r"participante\s*:",
    r"alumn[oa]\s*:",
    r"estudiante\s*:",
    r"asistente\s*:",
    r"otorgad[oa]\s+el\s+presente",
]

PALABRAS_DESCARTE = {
    # tipos de documento y palabras de los certificados
    "certificado", "certificada", "certificados", "certificate", "diploma", "diplomas",
    "constancia", "reconocimiento", "mencion", "mención", "distincion", "distinción",
    "participacion", "participación", "conclusion", "conclusión", "finalizacion",
    "finalización", "culminacion", "culminación", "aprobacion", "aprobación",
    "por", "haber", "participado", "completado", "culminado", "finalizado", "aprobado",
    "curso", "cursos", "taller", "talleres", "seminario", "diplomado", "programa",
    "semana", "jornada", "congreso", "conferencia", "capacitacion", "capacitación",
    "modalidad", "virtual", "presencial", "distancia", "duracion", "duración",
    "horas", "hora", "creditos", "créditos", "academicos", "académicos",
    "fecha", "fechas", "lugar", "ciudad", "lima", "peru", "perú", "arequipa", "trujillo",
    "direccion", "dirección", "subdireccion", "gerencia", "coordinacion", "coordinación",
    "director", "directora", "gerente", "coordinador", "coordinadora", "presidente",
    "rector", "rectora", "vicerrector", "secretario", "secretaria", "firma", "firmado",
    "sello", "codigo", "código", "registro", "folio", "pagina", "página", "version",
    "versión", "documento", "identidad", "dni", "ruc", "pasaporte", "carnet", "carné",
    "unico", "único", "contribuyente", "correo", "email", "telefono", "teléfono",
    "celular", "www", "http", "https", "org", "com", "gob", "edu",
    "participante", "participantes", "alumno", "alumna", "alumnos", "alumnas",
    "estudiante", "estudiantes", "egresado", "egresada", "egresados", "docente",
    "docentes", "profesor", "profesora", "colaborador", "colaboradora", "colaboradores",
    "señor", "señora", "señores", "señorita", "distinguido", "distinguida",
    "instituto", "universidad", "escuela", "facultad", "centro", "area", "área",
    "oficina", "empresa", "organizacion", "organización", "institucion", "institución",
    "fundacion", "fundación", "asociacion", "asociación", "camara", "cámara",
    "nombre", "nombres", "apellido", "apellidos", "dni", "documento", "nacionalidad",
    "este", "esta", "presente", "dicho", "mencionado", "mencionada", "acreditacion",
    "acreditación", "excelencia", "excelente", "desempeño", "desempeno", "logro",
    "nota", "calificacion", "calificación", "nivel", "basico", "básico", "intermedio",
    "avanzado", "horas", "cronologicas", "cronológicas", "otorgado", "otorgada",
    "otorga", "otorgamos", "confiere", "confiere", "concede", "entrega", "entregado",
    "promocion", "promoción", "primera", "primero", "segunda", "segundo", "tercera",
    "tercero", "cuarta", "cuarto", "quinta", "quinto", "edicion", "edición",
    "generacion", "generación", "aniversario", "aniversario", "promoción",
    "invitacion", "invitación", "invitado", "invitada", "invitamos",
    "federacion", "federación", "iglesia", "iglesias", "congregacion", "congregación",
    "concilio", "asamblea", "comite", "comité", "directiva", "junta", "consejo",
    "mision", "misión", "movimiento", "sociedad", "colegio", "gremio", "sindicato",
    "senado", "congreso", "republica", "república", "nacion", "nación", "estado",
    "vicepresidente", "vocal", "tesorero", "tesorera", "secretario", "secretaria",
    "prosecretario", "fiscal", "consejero", "consejera", "delegado", "delegada",
    "representante", "fundador", "fundadora", "miembro", "miembros", "vocero", "vocera",
    "canciller", "embajador", "embajadora", "congresista", "parlamentario", "legislador",
    "diputado", "senador", "alcalde", "alcaldesa", "gobernador", "gobernadora",
    "ministro", "ministra", "subdirector", "subdirectora", "jefe", "jefa", "asesor",
    "asesora", "consultor", "consultora", "encargado", "encargada", "portavoz",
    "award", "awarded", "certifies", "certified", "completed", "successfully",
    "presented", "this", "that", "with", "has", "have", "the", "and", "for",
    "reconocido", "reconocida", "resolucion", "resolución", "resolutiva",
}

TRATAMIENTOS = (r"^(?:(?:sr\.?|sra\.?|srta\.?|dr\.?|dra\.?|ing\.?|lic\.?|mg\.?|abg\.?|"
                r"arq\.?|c\.p\.c\.?|don|doña|prof\.?|profesora?|señor|señora|"
                r"pastora?|reverend[oa]|rev\.?|rdo\.?|rvdo\.?|padre|herman[oa]|hnos?\.?|"
                r"hna\.?|apóstol|apostol|obispo|diácono|diacono|presb[íi]tero|"
                r"monseñor|monsenor|maestr[oa]|pr\.?|ps\.?|"
                r"excelent[íi]sim[oa]|distinguid[oa])\s+)+")

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "setiembre", "octubre", "noviembre", "diciembre")

PARTICULAS = {"de", "del", "la", "las", "los", "el", "y", "e", "da", "das", "do", "dos",
              "du", "van", "von", "der", "den", "di", "le", "les", "und"}


def quitar_tildes(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _palabras(t):
    return [p for p in re.split(r"\s+", t.strip()) if p]


def parece_nombre(linea, permitir_una=False):
    """Devuelve True si la línea tiene pinta de nombre de persona."""
    l = re.sub(TRATAMIENTOS, "", linea.strip(), flags=re.I).strip(" :.-,;\"'“”|/\\*_°ºª")
    l = re.sub(r"\s+", " ", l)
    if not l or len(l) > 60:
        return False
    if re.search(r"\d", l):
        return False
    if re.search(r"[@/\\|<>\[\]{}#*+=_~^`$%&!?¡¿°ºª()\[\]]", l):
        return False
    if not re.match(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñÀ-ÖØ-öø-ÿÇç'’ .\-]+$", l):
        return False
    palabras = _palabras(l)
    if not palabras:
        return False
    if not (2 <= len(palabras) <= 7):
        if not (permitir_una and len(palabras) == 1 and len(l) >= 4):
            return False
    if any(len(p) == 1 and p.lower() not in ("y", "e", "o", "u") for p in palabras):
        return False
    if not palabras[0][:1].isupper() and palabras[0].lower() not in PARTICULAS:
        return False
    normalizadas = {quitar_tildes(p.lower()).strip(".,'-") for p in palabras}
    if normalizadas & PALABRAS_DESCARTE:
        return False
    if normalizadas & set(MESES):
        return False
    # "Universidad Nacional de Ingeniería" y similares
    if any(p.lower() in ("universidad", "instituto", "escuela", "colegio", "centro",
                        "fundacion", "asociacion", "empresa", "grupo", "ministerio",
                        "municipalidad", "gobierno", "region", "caja", "banco")
           for p in palabras):
        return False
    return True


def normalizar_nombre(nombre):
    n = unicodedata.normalize("NFC", nombre or "").strip()
    n = re.sub(TRATAMIENTOS, "", n, flags=re.I)
    n = re.sub(r"\([^)]*\)", " ", n)          # (INGENIERO), (DNI 1234)
    n = re.sub(r"\[[^\]]*\]", " ", n)
    n = n.replace("&", " y ")
    n = n.strip(" :.-,;\"'“”|/\\*_°ºª")
    partes = re.split(r",", n, maxsplit=1)
    n = partes[0]
    n = re.split(r"\s+[-–—]\s+", n, maxsplit=1)[0]
    n = re.split(r"\s+(?:por|identificad[oa]|con\s+(?:dni|documento|carn[eé]|ruc|"
                 r"n[uú]mero)|dn[ií]|n[°º]|c[oó]digo)\b", n, maxsplit=1, flags=re.I)[0]
    n = re.sub(r"\d.*$", "", n)
    n = re.sub(r"\s+", " ", n)
    return n.strip(" .,-;:")


def _fusionar_lineas_cortas(lineas):
    """Une líneas tipo "A:" / "A" / ":" con la línea anterior
    (certificados que cortan "OTORGADO A" en dos renglones)."""
    out = []
    for ln in lineas:
        t = ln["texto"].strip()
        if out and len(t) <= 3 and re.fullmatch(r"(?:a|al|:)+", t, re.I):
            out[-1] = dict(out[-1], texto=(out[-1]["texto"] + " " + t).strip())
        else:
            out.append(dict(ln))
    return out


RE_SOLO_LETRAS = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñÀ-ÖØ-öø-ÿÇç'’ .\-]+$")


def _unir_lineas_nombre(lineas):
    """Une nombres partidos en dos renglones ("CARLA" / "MENDOZA VEGA"),
    que es muy común cuando el nombre es largo y el diseño lo centra."""
    out = []
    for ln in lineas:
        if out:
            prev = out[-1]
            t1, t2 = prev["texto"], ln["texto"]
            tam = max(prev["tam"], ln["tam"])
            if (abs(prev["tam"] - ln["tam"]) <= 0.12 * tam
                    and RE_SOLO_LETRAS.match(t1) and RE_SOLO_LETRAS.match(t2)
                    and 0 < prev["y"] - ln["y"] <= 2.2 * tam):
                unido = re.sub(r"\s+", " ", t1 + " " + t2).strip()
                if len(_palabras(unido)) <= 6 and parece_nombre(unido):
                    out[-1] = {"texto": unido, "y": prev["y"], "tam": tam,
                               "x": min(prev.get("x", 0), ln.get("x", 0))}
                    continue
        out.append(dict(ln))
    return out


def _bloque_sospechoso(lineas, idx):
    """Detecta si la línea forma parte de un bloque de 3+ líneas del mismo
    tamaño que contiene palabras de título/institución (por ejemplo un nombre
    de institución repartido en varios renglones)."""
    tam = lineas[idx]["tam"]
    a = idx
    while (a - 1 >= 0 and abs(lineas[a - 1]["tam"] - tam) <= 0.10 * tam
           and 0 < lineas[a - 1]["y"] - lineas[a]["y"] <= 1.6 * tam):
        a -= 1
    b = idx
    while (b + 1 < len(lineas) and abs(lineas[b + 1]["tam"] - tam) <= 0.10 * tam
           and 0 < lineas[b]["y"] - lineas[b + 1]["y"] <= 1.6 * tam):
        b += 1
    if b - a + 1 < 3:
        return False
    texto = " ".join(lineas[k]["texto"] for k in range(a, b + 1))
    for p in _palabras(texto):
        if quitar_tildes(p.lower()).strip(".,;:") in PALABRAS_DESCARTE:
            return True
    return False


def _zona_alta(lineas, idx, fraccion=0.75):
    """True si la línea está en la parte de arriba de la página: en un
    certificado el nombre del participante nunca es la firma del pie."""
    if len(lineas) < 4:
        return True
    ys = [l["y"] for l in lineas]
    alto = max(ys) - min(ys)
    if alto <= 0:
        return True
    return lineas[idx]["y"] >= max(ys) - fraccion * alto


def _mediana(valores):
    v = sorted(valores)
    if not v:
        return 0.0
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2.0


def _posible_linea_nombre(texto, permitir_una=False):
    """Devuelve el nombre normalizado si toda la línea parece un nombre."""
    t = (texto or "").strip()
    if not t or len(_palabras(t)) > 8 or t.endswith(":") or ";" in t:
        return None
    cand = normalizar_nombre(t)
    if not cand or not parece_nombre(cand, permitir_una=permitir_una):
        return None
    return cand


def detectar_nombre(lineas, campos=()):
    """Devuelve (nombre, metodo) o (None, '')."""
    # 0) Campos de formulario: es el sitio más fiable cuando existen.
    for valor in campos:
        cand = normalizar_nombre(valor)
        if cand and parece_nombre(cand, permitir_una=True):
            return cand, "auto (campo de formulario)"
    if not lineas:
        return None, ""
    lineas = _unir_lineas_nombre(_fusionar_lineas_cortas(lineas))
    textos = [ln["texto"] for ln in lineas]

    # 1) Frase clave + nombre en la misma línea o en las dos siguientes
    for i, texto in enumerate(textos):
        for frase in FRASES_CLAVE:
            m = re.search(r"\b" + frase + r"\b\s*:?\s*(.*)$", texto, flags=re.I)
            if not m:
                m = re.search(r"(?:" + frase + r")\s*:?\s*(.*)$", texto, flags=re.I)
            if not m:
                continue
            resto = normalizar_nombre(m.group(1))
            if resto and parece_nombre(resto, permitir_una=True):
                return resto, "auto (frase clave)"
            for sig in textos[i + 1:i + 3]:
                cand = _posible_linea_nombre(sig)
                if cand:
                    return cand, "auto (frase clave)"
            # la frase está al final y el nombre puede estar al inicio de la página
            for prev in textos[max(0, i - 2):i]:
                cand = _posible_linea_nombre(prev)
                if cand:
                    return cand, "auto (frase clave)"

    # 2) El texto más grande de la página que parezca un nombre
    #    (en los certificados el nombre suele ser el texto de mayor tamaño)
    mediana = _mediana([l["tam"] for l in lineas]) or 1.0
    candidatos = []
    for pos, ln in enumerate(lineas):
        cand = _posible_linea_nombre(ln["texto"])
        if (cand and _zona_alta(lineas, pos)
                and not _bloque_sospechoso(lineas, pos)):
            candidatos.append((ln["tam"], -pos, cand))
    if candidatos:
        candidatos.sort(reverse=True)
        tam_max = candidatos[0][0]
        # el nombre debe destacar sobre el tamaño habitual del texto
        if tam_max >= 1.2 * mediana or len(candidatos) == 1 and tam_max >= 16:
            return candidatos[0][2], "auto (texto más grande)"

    # 3) Cualquier línea con pinta de nombre (de arriba hacia abajo)
    for pos, ln in enumerate(lineas):
        cand = _posible_linea_nombre(ln["texto"])
        if (cand and _zona_alta(lineas, pos)
                and not _bloque_sospechoso(lineas, pos)):
            return cand, "auto (primera línea con nombre)"

    return None, ""


def detectar_automatico(texto):
    """Compatibilidad: detecta el nombre a partir del texto plano."""
    lineas = [{"texto": l.strip(), "y": -i, "tam": 12.0, "x": 0.0}
              for i, l in enumerate(texto.splitlines()) if l.strip()]
    return detectar_nombre(lineas)[0]


# =============================================================================
#  NOMBRES DE ARCHIVO
# =============================================================================

RESERVADOS = ({"CON", "PRN", "AUX", "NUL"}
              | {"COM%d" % i for i in range(1, 10)}
              | {"LPT%d" % i for i in range(1, 10)})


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


def _clave_nombre(base):
    """Clave para comparar nombres sin distinguir mayúsculas ni forma Unicode.

    Evita que en Linux se creen "juan.pdf" y "Juan.pdf" (dos archivos que al
    copiarse a Windows/macOS se pisarían) y los problemas de NFC/NFD de macOS.
    """
    return unicodedata.normalize("NFC", base).casefold()


def nombre_unico(carpeta, base, usados=None, sobrescribir=False, existentes=None):
    """Devuelve una ruta libre: nombre.pdf, nombre(2).pdf, nombre(3).pdf...

    `usados` son las claves (`_clave_nombre`) ya usadas en esta ejecución.
    `existentes` son las claves que ya había en la carpeta. La comparación no
    distingue mayúsculas, así el resultado es el mismo en cualquier sistema.
    `sobrescribir` permite reemplazar archivos de una ejecución anterior.
    """
    usados = usados if usados is not None else set()
    candidato = base
    n = 2
    while True:
        clave = _clave_nombre(candidato)
        ruta = carpeta / (candidato + ".pdf")
        ocupado = clave in usados
        if not ocupado and not sobrescribir:
            ocupado = clave in (existentes or ()) or ruta.exists()
        if not ocupado:
            break
        candidato = "%s(%d)" % (base, n)
        n += 1
    usados.add(_clave_nombre(candidato))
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


# =============================================================================
#  PROGRAMA PRINCIPAL
# =============================================================================

def _limites_nombre(carpeta, sufijo=".pdf"):
    """(máximo de caracteres, máximo de bytes) para el nombre de cada PDF.

    Windows: límite clásico de ruta (260 caracteres, salvo rutas largas).
    macOS/Linux: 255 bytes por componente del nombre (UTF-8), no caracteres.
    """
    if ES_WINDOWS:
        try:
            largo_carpeta = len(str(Path(carpeta).resolve()))
        except Exception:
            largo_carpeta = 100
        disponible = 250 - largo_carpeta - len(sufijo) - 5
        return max(30, min(110, disponible)), None
    limite = 255 - len(sufijo.encode("utf-8")) - 5
    return limite, limite


def abrir_carpeta(ruta):
    """Abre la carpeta en el explorador de archivos del sistema."""
    try:
        if ES_WINDOWS:
            os.startfile(str(ruta))                      # noqa: S606 (solo Windows)
        elif ES_MACOS:
            subprocess.Popen(["open", str(ruta)])
        elif ES_LINUX:
            subprocess.Popen(["xdg-open", str(ruta)])
    except Exception:
        pass


def verificar_salida(ruta, texto_esperado):
    """Comprueba que el PDF generado se puede volver a leer y tiene 1 página."""
    try:
        p = PDF(ruta.read_bytes())
        pags = p.pages()
        if len(pags) != 1:
            return "tiene %d páginas" % len(pags)
        pref, page, inh = pags[0]
        texto = page_text(p, page, inh)
        if texto_esperado and texto.strip() and texto.strip() != texto_esperado.strip():
            return "el texto no coincide con la página original"
        return None
    except Exception as e:
        return "%s" % e


def procesar_pdf(path, args, avisos):
    pdf = PDF(path.read_bytes())
    paginas = pdf.pages()
    total = len(paginas)
    if not total:
        raise PDFError("No se encontraron páginas en el PDF.")

    if args.salida:
        if len(args.pdf) > 1:
            carpeta = args.salida / (path.stem + "_separados")
        else:
            carpeta = args.salida
    else:
        carpeta = path.with_name(path.stem + "_separados")
    if not args.vista_previa:
        carpeta.mkdir(parents=True, exist_ok=True)

    lista = por_pagina = None
    if args.nombres:
        lista, por_pagina = cargar_nombres(args.nombres)
        if lista is not None and not por_pagina and len(lista) != total:
            avisos.append("La lista tiene %d nombres y el PDF %d páginas (%s)."
                          % (len(lista), total, path.name))
    regex = re.compile(args.patron, re.I | re.M) if args.patron else None

    seleccion = None
    if args.paginas:
        seleccion = _parsear_paginas(args.paginas, total, avisos)

    largo_max, bytes_max = _limites_nombre(carpeta)
    registro, sin_detectar = [], 0
    usados = set()
    existentes = set()
    if not args.sobrescribir:
        try:
            existentes = {_clave_nombre(p.stem) for p in carpeta.glob("*.pdf")}
        except OSError:
            existentes = set()
    procesadas = 0

    for i, (pref, page, inh) in enumerate(paginas, start=1):
        if seleccion is not None and i not in seleccion:
            continue
        procesadas += 1
        nombre, metodo = None, ""
        text = ""
        if por_pagina:
            if i in por_pagina:
                nombre, metodo = por_pagina[i], "lista (por página)"
        elif lista is not None:
            if i <= len(lista):
                nombre, metodo = lista[i - 1], "lista"
        else:
            try:
                lineas = lineas_pagina(pdf, page, inh)
                campos = campos_pagina(pdf, page, inh)
            except Exception:
                lineas, campos = [], []
            text = "\n".join(ln["texto"] for ln in lineas)
            if args.debug:
                print("\n----- Texto página %d (%s) -----" % (i, path.name))
                for k, ln in enumerate(lineas, start=1):
                    print("  %2d [%5.1fpt] %s" % (k, ln["tam"], ln["texto"]))
                for c in campos:
                    print("   campo de formulario: %s" % c)
                print("")
            if regex:
                m = regex.search(text)
                if m:
                    nombre = normalizar_nombre(m.group(1) if m.groups() else m.group(0))
                metodo = "patrón"
            elif args.linea:
                if 0 < args.linea <= len(lineas):
                    nombre = normalizar_nombre(lineas[args.linea - 1]["texto"])
                metodo = "línea %d" % args.linea
            else:
                nombre, metodo = detectar_nombre(lineas, campos)
            if not text.strip() and not campos:
                metodo = "sin texto (¿escaneado?)"

        if nombre:
            nombre = aplicar_caso(nombre, args.mayusculas)
            base = limpiar_nombre_archivo(args.prefijo + nombre + args.sufijo,
                                          separador=args.separador,
                                          max_len=largo_max,
                                          max_bytes=bytes_max,
                                          sin_acentos=args.sin_acentos)
            if not base:
                base = ""
        else:
            base = ""

        if not base:
            sin_detectar += 1
            base = "pagina_%03d" % i
            metodo = metodo if metodo.startswith("sin texto") else "no detectado"

        if args.vista_previa:
            print("Página %3d: %s.pdf   [%s]" % (i, base, metodo))
            continue

        destino = nombre_unico(carpeta, base, usados, args.sobrescribir, existentes)
        write_single_page(pdf, pref, page, inh, destino)

        if args.verificar:
            fallo = verificar_salida(destino, text)
            if fallo:
                avisos.append("Revisar %s: %s" % (destino.name, fallo))

        registro.append([i, nombre or "", destino.name, metodo])
        print("OK  Página %3d -> %s" % (i, destino.name))

    if args.vista_previa:
        return total, sin_detectar, procesadas, None

    with open(carpeta / "_registro.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["pagina", "nombre_detectado", "archivo", "metodo"])
        w.writerows(registro)

    if args.lista_envio and registro:
        ruta_lista = args.lista_envio
        if len(args.pdf) > 1:
            ruta_lista = carpeta / (args.lista_envio.stem + ".csv")
        try:
            ruta_lista.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        with open(ruta_lista, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Correo", "Nombre", "Archivo"])
            for fila in registro:
                w.writerow(["", fila[1], fila[2]])
        print("Lista para el envío de correos: %s" % ruta_lista)

    return total, sin_detectar, procesadas, carpeta


def _parsear_paginas(especificacion, total, avisos):
    seleccion = set()
    for trozo in especificacion.split(","):
        trozo = trozo.strip()
        if not trozo:
            continue
        m = re.fullmatch(r"(\d+)\s*-\s*(\d+)", trozo)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                a, b = b, a
            seleccion.update(range(a, b + 1))
        elif trozo.isdigit():
            seleccion.add(int(trozo))
        else:
            raise PDFError("--paginas no se entiende: %r (usa por ejemplo 1-10,15)" % trozo)
    fuera = sorted(p for p in seleccion if p < 1 or p > total)
    if fuera:
        avisos.append("--paginas incluye páginas que no existen: %s (el PDF tiene %d)."
                      % (", ".join(map(str, fuera[:5])), total))
    seleccion = {p for p in seleccion if 1 <= p <= total}
    if not seleccion:
        raise PDFError("--paginas no deja ninguna página por procesar.")
    return seleccion


def modo_ventana():
    """Doble clic sin argumentos: elegir el PDF con una ventana."""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except Exception:
        print("No está disponible la ventana para elegir archivos (tkinter).")
        if ES_LINUX:
            print("En Linux instálalo con:  sudo apt install python3-tk   "
                  "(o el equivalente de tu distribución).")
        print("Mientras tanto, indica la ruta del PDF a mano.")
        ruta = input("Ruta del PDF de certificados: ").strip().strip('"')
        return ([Path(ruta)] if ruta else []), None
    raiz = tk.Tk()
    raiz.withdraw()
    rutas = filedialog.askopenfilenames(title="Elige el PDF (o varios) de certificados",
                                        filetypes=[("PDF", "*.pdf"), ("Todos", "*.*")])
    return [Path(r) for r in rutas], messagebox


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog=("Separar certificados" if getattr(sys, "frozen", False)
              else "separar_certificados.py"),
        description="Separa un PDF de certificados (una página por certificado) en un PDF "
                    "por participante, con nombres de archivo sin espacios ni guiones.",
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
    ap.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = ap.parse_args(argv)

    avisos = []
    msg = None
    if not args.pdf:
        args.pdf, msg = modo_ventana()
        if not args.pdf:
            return 0

    for p in args.pdf:
        if not p.is_file():
            print("No se encontró el archivo: %s" % p)
            return 1

    args.verificar = not args.sin_verificar
    if args.nombres and len(args.pdf) > 1:
        avisos.append("--nombres se aplicará solo al primer PDF.")
    if args.linea and (args.patron or args.nombres):
        avisos.append("--linea se ignora si usas --patron o --nombres.")

    resumen, errores = [], 0
    for idx, path in enumerate(args.pdf):
        argumentos = args
        try:
            if idx > 0 and args.nombres:
                argumentos = copy.copy(args)
                argumentos.nombres = None
            total, sin, procesadas, carpeta = procesar_pdf(path, argumentos, avisos)
            resumen.append((path, total, sin, procesadas, carpeta))
        except PDFError as e:
            errores += 1
            print("ERROR en %s: %s" % (path.name, e))
            if msg:
                msg.showerror("Separar certificados", "%s\n\n%s" % (path.name, e))
        except Exception as e:
            errores += 1
            print("ERROR inesperado en %s: %s" % (path.name, e))
            if msg:
                msg.showerror("Separar certificados", "%s\n\n%s" % (path.name, e))

    if not args.vista_previa:
        print("")
        for path, total, sin, procesadas, carpeta in resumen:
            print("%s: %d páginas -> %s" % (path.name, procesadas, carpeta))
            if sin:
                print("   %d página(s) sin nombre (quedaron como pagina_NNN). "
                      "Prueba --debug o --nombres." % sin)
        if avisos:
            print("\nAVISOS:")
            for a in avisos:
                print(" - %s" % a)
        if errores:
            print("\n%d archivo(s) con error." % errores)

        if msg and resumen:
            texto = "\n".join("%s: %d PDF en %s" % (p.name, n, c)
                              for p, _, _, n, c in resumen if c)
            if any(s for _, _, s, _, _ in resumen):
                texto += "\n\nHay páginas sin nombre detectado (pagina_NNN)."
            msg.showinfo("Separar certificados", texto)
            abrir_carpeta(resumen[0][4])

    return 1 if errores else 0


def cli():
    """Punto de entrada para `pip install` / pipx (console_scripts)."""
    codigo = main()
    # En el .exe la ventana se cerraría de golpe al terminar: esperamos una tecla.
    if getattr(sys, "frozen", False):
        try:
            if sys.stdin is not None and sys.stdin.isatty():
                input("\nPresione Enter para cerrar...")
        except Exception:
            pass
    sys.exit(codigo)


if __name__ == "__main__":
    cli()
