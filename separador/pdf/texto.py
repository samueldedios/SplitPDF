"""Extracción de texto: operadores de contenido, líneas y campos de formulario."""
import re

from .fuentes import Font
from .lector import PDFError, Stream, decode_stream
from .lexico import Keyword, Lexer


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


def _nombre_campo(pdf, anot, limite=8):
    """Nombre (`/T`) del widget o de su cadena de `/Parent`, si lo tiene."""
    partes = []
    actual = anot
    for _ in range(limite):
        if not isinstance(actual, dict):
            break
        t = pdf.r(actual.get("T"))
        if isinstance(t, bytes):
            t = t.decode("latin-1", "ignore")
        if isinstance(t, str) and t.strip():
            partes.append(t.strip())
        actual = pdf.r(actual.get("Parent"))
    return ".".join(reversed(partes))


def _texto_campos_formulario(pdf, page):
    """Campos de formulario (AcroForm) de la página: (nombre_campo, valor).

    Muchos certificados generados con Word/Adobe escriben el nombre ahí y no en
    el contenido de la página; el nombre del campo (`/T`) permite saber cuál es
    el del participante y descartar curso, correo o DNI.
    """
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
            salida.append((_nombre_campo(pdf, a), texto))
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


IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
