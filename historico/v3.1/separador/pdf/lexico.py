"""Léxico PDF: tokens, referencias indirectas y streams (solo biblioteca estándar)."""
import re


class Name(str):
    pass


class Keyword(str):
    pass


class PdfStr(bytes):
    pass


class Ref:
    __slots__ = ("num", "gen")

    def __init__(self, num, gen=0):
        self.num, self.gen = num, gen

    def __eq__(self, o):
        return isinstance(o, Ref) and o.num == self.num and o.gen == self.gen

    def __hash__(self):
        return hash((self.num, self.gen))


class Stream:
    def __init__(self, dct, raw):
        self.dict, self.raw = dct, raw


class Lexer:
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


WS = b"\x00\t\n\x0c\r "
DELIM = b"()<>[]{}/%"
RE_INT = re.compile(rb"[+-]?\d+$")
RE_REAL = re.compile(rb"[+-]?(\d+\.\d*|\.\d+)$")
RE_REF = re.compile(rb"\s+(\d+)\s+R(?=[\s/\[\]<>()%]|$)")
RE_OBJ = re.compile(rb"\s*(\d+)\s+(\d+)\s+obj")
