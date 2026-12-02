"""Fuentes: glifos, CMap ToUnicode, anchos y decodificación de cadenas."""
import re
import unicodedata

from .lector import Stream, decode_stream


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


class Font:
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
