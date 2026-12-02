"""Lector de PDF: xref clásica, xref en stream, ObjStm y reconstrucción de archivos dañados."""
import base64
import re

from .filtros import inflate, lzw_decode, png_unpredict, rle_decode
from .lexico import RE_OBJ, Lexer, Ref, Stream


class PDFError(Exception):
    """El PDF no se puede leer (archivo dañado, estructura no soportada...)."""


class PDFCifrado(PDFError):
    """El PDF está protegido con contraseña o cifrado."""


class PDF:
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
            raise PDFCifrado("El PDF está cifrado/protegido. Quita la protección (Imprimir > "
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
        if rl <= 0:
            return dct
        # Un /Size o /Index mayor que los datos reales (PDF truncado) no debe
        # recorrer millones de entradas: se corta con lo que hay en el stream.
        maximo = len(data) // rl
        pos = 0
        for a in range(0, len(idx) - 1, 2):
            s, c = int(idx[a]), int(idx[a + 1])
            for k in range(min(max(0, c), maximo)):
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
