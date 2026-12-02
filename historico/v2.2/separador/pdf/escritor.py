"""Escritura de una página suelta como PDF independiente."""
from .lector import PDFError
from .lexico import Keyword, Name, Ref, Stream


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
