"""Filtros de compresión de PDF (Flate, LZW, RunLength) y predictor PNG."""
import zlib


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
