"""Genera PDFs de prueba (sin librerías externas) para probar el separador."""
import os
import sys
import zlib
from pathlib import Path


def esc(t):
    b = t.encode("cp1252", "replace")
    out = bytearray()
    for c in b:
        if c in (40, 41, 92):
            out.append(92)
        out.append(c)
    return bytes(out)


def T(x, y, size, text, font="F1"):
    return b"BT /%s %s Tf 1 0 0 1 %s %s Tm (%s) Tj ET\n" % (
        font.encode(), str(size).encode(), str(x).encode(), str(y).encode(), esc(text))


class Builder:
    def __init__(self, version=b"1.7"):
        self.version = version
        self.objs = {}
        self._n = 0

    def reserve(self):
        self._n += 1
        return self._n

    def put_dict(self, body, num=None):
        n = num or self.reserve()
        self.objs[n] = ("dict", body)
        return n

    def put_stream(self, dic, raw, flate=True, num=None):
        n = num or self.reserve()
        self.objs[n] = ("stream", dic, raw, flate)
        return n

    def serialize(self, root=1):
        out = bytearray(b"%PDF-" + self.version + b"\n%\xe2\xe3\xcf\xd3\n")
        offs = {}
        for n in sorted(self.objs):
            offs[n] = len(out)
            item = self.objs[n]
            out += b"%d 0 obj\n" % n
            if item[0] == "dict":
                out += item[1]
            else:
                _, dic, raw, flate = item
                data = zlib.compress(raw) if flate else raw
                dic = dic.rstrip()
                assert dic.endswith(b">>")
                extra = b"/Filter /FlateDecode " if flate else b""
                out += dic[:-2] + extra + b"/Length %d >>" % len(data)
                out += b"\nstream\n" + data + b"\nendstream"
            out += b"\nendobj\n"
        xref = len(out)
        maxn = max(self.objs)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (maxn + 1)
        for n in range(1, maxn + 1):
            out += b"%010d 00000 n \n" % offs[n]
        out += (b"trailer\n<</Size %d /Root %d 0 R>>\nstartxref\n%d\n%%%%EOF\n"
                % (maxn + 1, root, xref))
        return bytes(out)


def simple_pdf(pages, font_obj_extra=b"", annots=None, trailer_extra=b"",
               bad_startxref=False):
    """pages: lista de content streams (bytes). annots: lista de dicts extra por página."""
    b = Builder()
    cat = b.reserve()
    pages_obj = b.reserve()
    font = b.reserve()
    b.put_dict(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding "
               + font_obj_extra + b">>", font)
    kids = []
    for i, content in enumerate(pages):
        pnum = b.reserve()
        cnum = b.put_stream(b"<< >>", content)
        notas = b""
        if annots and i < len(annots) and annots[i]:
            refs = []
            for a in annots[i]:
                an = b.put_dict(a.replace(b"/P 0 0 R", b"/P %d 0 R" % pnum))
                refs.append(bytes("%d 0 R" % an, "ascii"))
            notas = b" /Annots [" + b" ".join(refs) + b"]"
        b.put_dict(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 612 792] "
                   b"/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R"
                   % (pages_obj, font, cnum) + notas + b" >>", pnum)
        kids.append(pnum)
    b.put_dict(b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids)
               + b"] /Count %d >>" % len(kids), pages_obj)
    b.put_dict(b"<< /Type /Catalog /Pages %d 0 R >>" % pages_obj, cat)
    data = b.serialize(root=cat)
    if trailer_extra:
        data = data.replace(b"trailer\n<<", b"trailer\n<<" + trailer_extra, 1)
    if bad_startxref:
        i = data.rfind(b"startxref")
        data = data[:i] + b"startxref\n0000000000\n%%EOF\n"
    return data


def objstm_pdf(pages):
    """PDF 1.5 con tabla xref en stream y objetos comprimidos en un ObjStm."""
    out = bytearray(b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    # object 1: catalog, 2: pages, 3: page, 4: content, 5: font  -> 2,3,5 van al ObjStm
    contenido = pages[0] if pages else b""
    font_body = (b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                 b"/Encoding /WinAnsiEncoding >>")

    # contenido (objeto 4, normal)
    offsets[4] = len(out)
    comp = zlib.compress(contenido)
    out += b"4 0 obj\n<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(comp)
    out += comp + b"\nendstream\nendobj\n"

    # ObjStm con 2, 3, 5
    bodies = [
        (2, b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"),
        (3, b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"),
        (5, font_body),
    ]
    cab, datos = b"", b""
    for num, body in bodies:
        cab += b"%d %d " % (num, len(datos))
        datos += body + b"\n"
    primero = len(cab)
    objstm = cab + datos
    offsets[6] = len(out)
    comp = zlib.compress(objstm)
    out += b"6 0 obj\n<< /Type /ObjStm /N %d /First %d /Length %d /Filter /FlateDecode >>\nstream\n" % (
        len(bodies), primero, len(comp))
    out += comp + b"\nendstream\nendobj\n"

    # objeto 1 catalog normal (para que el lector lo encuentre fácil)
    offsets[1] = len(out)
    out += b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"

    # xref stream (objeto 7)
    offsets[7] = len(out)
    # W = [1, 4, 2] -> tipo, campo2, campo3
    filas = []
    filas.append(bytes([0]) + (0).to_bytes(4, "big") + (65535).to_bytes(2, "big"))
    filas.append(bytes([1]) + offsets[1].to_bytes(4, "big") + (0).to_bytes(2, "big"))
    filas.append(bytes([2]) + (6).to_bytes(4, "big") + (0).to_bytes(2, "big"))
    filas.append(bytes([2]) + (6).to_bytes(4, "big") + (1).to_bytes(2, "big"))
    filas.append(bytes([1]) + offsets[4].to_bytes(4, "big") + (0).to_bytes(2, "big"))
    filas.append(bytes([2]) + (6).to_bytes(4, "big") + (2).to_bytes(2, "big"))
    filas.append(bytes([1]) + offsets[6].to_bytes(4, "big") + (0).to_bytes(2, "big"))
    filas.append(bytes([1]) + offsets[7].to_bytes(4, "big") + (0).to_bytes(2, "big"))
    tabla = b"".join(filas)
    comp = zlib.compress(tabla)
    xref_off = offsets[7]
    out += (b"7 0 obj\n<< /Type /XRef /Size 8 /W [1 4 2] /Root 1 0 R "
            b"/Length %d /Filter /FlateDecode >>\nstream\n" % len(comp))
    out += comp + b"\nendstream\nendobj\n"
    out += b"startxref\n%d\n%%%%EOF\n" % xref_off
    return bytes(out)


MAPA_TYPE0 = {}
for _i in range(26):
    MAPA_TYPE0[chr(65 + _i)] = 0x30 + _i
for _j, _c in enumerate("ÁÉÍÓÚÑ"):
    MAPA_TYPE0[_c] = 0x50 + _j
MAPA_TYPE0[" "] = 0x20
MAPA_TYPE0["."] = 0x2E


def type0_pdf(textos, usa_rango=True):
    """PDF con fuente Type0/Identity-H + ToUnicode (como los que exportan
    Canva, Figma o Word a PDF 1.7)."""
    b = Builder()
    cat = b.reserve()
    pages_obj = b.reserve()
    font = b.reserve()
    desc = b.reserve()
    tounicode = b.reserve()
    kids = []
    for texto in textos:
        pnum = b.reserve()
        trozos = []
        for k, linea in enumerate(texto.split("\n")):
            hexstr = "".join("%04X" % MAPA_TYPE0.get(ch, 0x20) for ch in linea).encode()
            if k == 0:
                trozos.append(b"BT /F1 30 Tf 1 0 0 1 72 600 Tm <" + hexstr + b"> Tj ET\n")
            else:
                trozos.append(b"BT /F1 26 Tf 1 0 0 1 72 %d Tm <" % (600 - 60 * k)
                              + hexstr + b"> Tj ET\n")
        contenido = b"".join(trozos)
        cnum = b.put_stream(b"<< >>", contenido)
        b.put_dict(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 612 792] "
                   b"/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>"
                   % (pages_obj, font, cnum), pnum)
        kids.append(pnum)
    b.put_dict(b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids)
               + b"] /Count %d >>" % len(kids), pages_obj)
    b.put_dict(b"<< /Type /Catalog /Pages %d 0 R >>" % pages_obj, cat)
    b.put_dict(b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /ABCDEF+Custom "
               b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
               b"/DW 620 /W [48 [620 620 620 620 620 620 620 620 620 620]] >>", desc)
    cmap = (b"/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
            b"/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            b"/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
            b"1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n")
    if usa_rango:
        cmap += b"1 beginbfrange\n<0030> <0049> <0041>\nendbfrange\n"
        cmap += b"8 beginbfchar\n"
    else:
        cmap += b"34 beginbfchar\n"
        for _i in range(26):
            cmap += b"<00%02X> <00%02X>\n" % (0x30 + _i, 65 + _i)
    for _j, _c in enumerate("ÁÉÍÓÚÑ"):
        cmap += b"<00%02X> <%s>\n" % (0x50 + _j, _c.encode("utf-16-be").hex().upper().encode())
    cmap += b"<0020> <0020>\n<002E> <002E>\nendbfchar\n"
    cmap += b"endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
    b.put_stream(b"<< >>", cmap, num=tounicode)
    b.put_dict(b"<< /Type /Font /Subtype /Type0 /BaseFont /ABCDEF+Custom "
               b"/Encoding /Identity-H /DescendantFonts [%d 0 R] /ToUnicode %d 0 R >>"
               % (desc, tounicode), font)
    return b.serialize(root=cat)


def invisible_pdf():
    """Capa de texto invisible (ca=0) con el nombre partido en trozos mal
    posicionados, como en los PDF exportados desde Canva/Illustrator."""
    b = Builder()
    cat = b.reserve()
    pages_obj = b.reserve()
    font = b.reserve()
    b.put_dict(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
               b"/Encoding /WinAnsiEncoding >>", font)
    pnum = b.reserve()
    contenido = (b"q /GS1 gs\n"
                 b"BT /F1 32 Tf 1 0 0 1 193 595 Tm (INVITACI\\363N)Tj ET\n"
                 b"BT /F1 32 Tf 1 0 0 1 111 541 Tm (Tomas Urbina )Tj ET\n"
                 b"BT /F1 32 Tf 1 0 0 1 356 541 Tm (Ar)Tj ET\n"
                 b"BT /F1 32 Tf 1 0 0 1 395 541 Tm (e)Tj ET\n"
                 b"BT /F1 32 Tf 1 0 0 1 414 541 Tm (valo)Tj ET\n"
                 b"BT /F1 15 Tf 1 0 0 1 151 519 Tm (Presidente de la Misi\\363n "
                 b"B\\341blica Bautista)Tj ET\n"
                 b"Q\n")
    cnum = b.put_stream(b"<< >>", contenido)
    b.put_dict(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 595 842] "
               b"/Resources << /Font << /F1 %d 0 R >> "
               b"/ExtGState << /GS1 << /Type /ExtGState /ca 0 >> >> >> /Contents %d 0 R >>"
               % (pages_obj, font, cnum), pnum)
    b.put_dict(b"<< /Type /Pages /Kids [%d 0 R] /Count 1 >>" % pnum, pages_obj)
    b.put_dict(b"<< /Type /Catalog /Pages %d 0 R >>" % pages_obj, cat)
    return b.serialize(root=cat)


def make_all(dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)

    # ---------- 1. PDF normal, 6 páginas ----------
    img = b"q 40 0 0 40 72 120 cm BI /W 2 /H 2 /BPC 8 /CS /G ID " + bytes(range(12)) + b" EI Q\n"
    p1 = (T(72, 700, 34, "CERTIFICADO DE PARTICIPACIÓN")
          + T(72, 640, 16, "Se otorga el presente certificado a")
          + T(72, 560, 30, "MARÍA DE LA CRUZ GÓMEZ")
          + T(72, 500, 12, "Por haber participado en el Taller de Liderazgo 2026"))
    p2 = (T(72, 700, 18, "CERTIFICADO")
          + T(72, 650, 14, "Otorgado a:")
          + T(72, 590, 28, "JUAN PÉREZ RODRÍGUEZ")
          + T(72, 540, 12, "Por haber completado el curso con 40 horas"))
    p3 = (T(72, 700, 20, "DIPLOMA DE PARTICIPACIÓN")
          + T(330, 560, 28, "ANA-MARÍA PÉREZ LEÓN")
          + T(72, 300, 12, "Lima, 25 de noviembre de 2026")
          + img)
    p4 = (T(72, 700, 16, "Certificamos que")
          + T(72, 620, 26, "Luis Alberto Ñaupa Quispe")
          + T(72, 560, 12, "ha completado satisfactoriamente el programa"))
    p5 = (T(220, 700, 30, "CARLA")
          + T(190, 650, 30, "MENDOZA VEGA")
          + T(72, 500, 12, "Certificado de participación otorgado por el instituto"))
    p6 = (T(72, 700, 20, "CONSTANCIA")
          + T(72, 640, 12, "Este documento no contiene el nombre del participante")
          + T(72, 600, 12, "fecha de emisión: 2026"))
    (dest / "basico.pdf").write_bytes(simple_pdf([p1, p2, p3, p4, p5, p6]))

    # ---------- 2. PDF con ObjStm + xref stream ----------
    q1 = (T(72, 700, 16, "Se certifica que")
          + T(72, 620, 30, "SOFÍA RAMOS DÍAZ")
          + T(72, 560, 12, "ha completado el diplomado"))
    (dest / "objstm.pdf").write_bytes(objstm_pdf([q1]))

    # ---------- 3. PDF con startxref roto ----------
    r1 = (T(72, 700, 16, "Otorgado a")
          + T(72, 620, 28, "JOSÉ LUIS TORRES"))
    (dest / "xref_roto.pdf").write_bytes(simple_pdf([r1], bad_startxref=True))

    # ---------- 4. Formulario AcroForm ----------
    f1 = T(72, 700, 22, "CERTIFICADO DE PARTICIPACIÓN")
    f2 = T(72, 700, 22, "CERTIFICADO DE PARTICIPACIÓN")
    wid1 = (b"<< /Type /Annot /Subtype /Widget /FT /Tx /T (Nombre) /V ("
            + "MIGUEL ÁNGEL SOSA".encode("cp1252")
            + b") /Rect [100 600 500 640] /F 4 /P 0 0 R >>")
    wid2 = (b"<< /Type /Annot /Subtype /Widget /FT /Tx /T (Nombre) /V ("
            + "ROSA ELENA PINTO".encode("cp1252")
            + b") /Rect [100 600 500 640] /F 4 /P 0 0 R >>")
    (dest / "formulario.pdf").write_bytes(simple_pdf([f1, f2], annots=[[wid1], [wid2]]))

    # ---------- 5. PDF cifrado ----------
    enc = simple_pdf([T(72, 700, 20, "OTORGADO A")], trailer_extra=b"/Encrypt 9 0 R ")
    (dest / "cifrado.pdf").write_bytes(enc)

    # ---------- 6. Nombres repetidos ----------
    reps = [T(72, 700, 16, "Otorgado a") + T(72, 620, 28, "JUAN PÉREZ") for _ in range(3)]
    (dest / "repetidos.pdf").write_bytes(simple_pdf(reps))

    # ---------- 7. Sin texto ----------
    solo = [b"q 1 0 0 1 0 0 cm 0.2 0.2 0.2 rg 100 100 300 400 re f Q\n" for _ in range(2)]
    (dest / "sin_texto.pdf").write_bytes(simple_pdf(solo))

    # ---------- 8. Caracteres especiales en el nombre ----------
    e1 = (T(72, 700, 16, "Otorgado a: JEAN-PIERRE O'BRIEN")
          + T(72, 620, 12, "Curso de especialización en gestión pública"))
    e2 = (T(72, 700, 16, "Otorgado a")
          + T(72, 620, 28, "DRA. ROSA MARÍA DE LA CRUZ"))
    e3 = (T(72, 700, 16, "Nombre: ANA LUCÍA DEL ÁGUILA ROCA")
          + T(72, 620, 12, "Seminario de actualización"))
    (dest / "especial.pdf").write_bytes(simple_pdf([e1, e2, e3]))

    # ---------- 9. Institución más grande que el nombre ----------
    u1 = (T(72, 740, 36, "UNIVERSIDAD NACIONAL DE INGENIERÍA")
          + T(72, 660, 28, "CARLOS ALBERTO RUIZ")
          + T(72, 600, 12, "ha completado el diplomado en gestión de proyectos"))
    u2 = (T(72, 740, 34, "PRIMERA PROMOCIÓN")
          + T(72, 650, 26, "VALERIA SOFÍA CASTRO")
          + T(72, 600, 12, "reconocimiento a la excelencia académica"))
    (dest / "institucion.pdf").write_bytes(simple_pdf([u1, u2]))

    # ---------- 10. Sin frase clave (solo el texto más grande) ----------
    s1 = (T(220, 650, 32, "VALERIA SOFÍA CASTRO")
          + T(72, 500, 12, "Lima, 25 de noviembre de 2026"))
    (dest / "sin_frase.pdf").write_bytes(simple_pdf([s1]))

    # ---------- 11. Fuente Type0 con ToUnicode (bfrange y bfchar) ----------
    (dest / "type0.pdf").write_bytes(type0_pdf(
        ["SE OTORGA A\nCARMEN ROSA DELGADO", "SE OTORGA A\nJOSÉ ÁNGEL MUÑOZ"],
        usa_rango=True))
    (dest / "type0_char.pdf").write_bytes(type0_pdf(
        ["SE OTORGA A\nJOSÉ ÁNGEL MUÑOZ"], usa_rango=False))

    # ---------- 12. Capa de texto invisible (ca=0) ----------
    (dest / "invisible.pdf").write_bytes(invisible_pdf())

    return sorted(dest.glob("*.pdf"))


if __name__ == "__main__":
    for f in make_all(sys.argv[1] if len(sys.argv) > 1 else "pdfs_prueba"):
        print(f, os.path.getsize(f))
