"""Detección del nombre del participante en el texto de una página."""
import re
import unicodedata

from .texto_util import PARTICULAS, quitar_tildes  # noqa: F401
from .texto_util import palabras as _palabras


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
                    and 0 < prev["y"] - ln["y"] <= 2.2 * tam
                    and not _es_cargo(t2)):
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
    for valor in _campos_ordenados(campos):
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
    "nombre", "nombres", "apellido", "apellidos", "nacionalidad",
    "este", "esta", "presente", "dicho", "mencionado", "mencionada", "acreditacion",
    "acreditación", "excelencia", "excelente", "desempeño", "desempeno", "logro",
    "nota", "calificacion", "calificación", "nivel", "basico", "básico", "intermedio",
    "avanzado", "cronologicas", "cronológicas", "otorgado", "otorgada",
    "otorga", "otorgamos", "confiere", "concede", "entrega", "entregado",
    "promocion", "promoción", "primera", "primero", "segunda", "segundo", "tercera",
    "tercero", "cuarta", "cuarto", "quinta", "quinto", "edicion", "edición",
    "generacion", "generación", "aniversario", "invitacion", "invitación", "invitado", "invitada", "invitamos",
    "federacion", "federación", "iglesia", "iglesias", "congregacion", "congregación",
    "concilio", "asamblea", "comite", "comité", "directiva", "junta", "consejo",
    "mision", "misión", "movimiento", "sociedad", "colegio", "gremio", "sindicato",
    "senado", "republica", "república", "nacion", "nación", "estado",
    "vicepresidente", "vocal", "tesorero", "tesorera", "prosecretario", "fiscal", "consejero", "consejera", "delegado", "delegada",
    "representante", "fundador", "fundadora", "miembro", "miembros", "vocero", "vocera",
    "canciller", "embajador", "embajadora", "congresista", "parlamentario", "legislador",
    "diputado", "senador", "alcalde", "alcaldesa", "gobernador", "gobernadora",
    "ministro", "ministra", "subdirector", "subdirectora", "jefe", "jefa", "asesor",
    "asesora", "consultor", "consultora", "encargado", "encargada", "portavoz",
    "award", "awarded", "certifies", "certified", "completed", "successfully",
    "presented", "this", "that", "with", "has", "have", "the", "and", "for",
    "reconocido", "reconocida", "resolucion", "resolución", "resolutiva",
}

# Cargos y profesiones: no deben fusionarse con el nombre ni elegirse como tal.
PALABRAS_CARGO = {
    "ingeniero", "ingeniera", "licenciado", "licenciada", "doctor", "doctora",
    "magister", "maestro", "maestra", "docente", "profesor", "profesora",
    "abogado", "abogada", "contador", "contadora", "administrador",
    "administradora", "arquitecto", "arquitecta", "economista", "enfermero",
    "enfermera", "obstetra", "obstetriz", "tecnico", "tecnica", "tecnologo",
    "bachiller", "especialista", "consultor", "consultora", "auditor",
    "auditora", "gerente", "jefe", "jefa", "coordinador", "coordinadora",
    "director", "directora", "supervisor", "supervisora", "analista",
    "desarrollador", "desarrolladora", "programador", "programadora",
    "investigador", "investigadora", "estudiante", "egresado", "egresada",
    "sistemas", "gestion", "liderazgo", "proyectos", "marketing",
}

# Campos de formulario: cuáles son el nombre y cuáles hay que ignorar.
CAMPOS_NOMBRE = {
    "nombre", "nombres", "participante", "alumno", "alumna", "estudiante",
    "apellido", "apellidos", "name", "fullname", "student", "participant",
    "nome", "sobrenome", "apellido1", "apellido2", "nombrecompleto",
}
CAMPOS_IGNORAR = {
    "curso", "taller", "programa", "evento", "seminario", "diplomado",
    "correo", "email", "mail", "dni", "documento", "ruc", "pasaporte",
    "empresa", "institucion", "cargo", "fecha", "sede", "area", "nota",
    "codigo", "certificado", "tipo", "modalidad", "horas", "pais", "ciudad",
}


def _es_cargo(texto):
    """True si el texto contiene una profesión o un cargo."""
    claves = {quitar_tildes(p.lower()).strip(".,'-") for p in _palabras(texto)}
    return bool(claves & PALABRAS_CARGO)


def _campos_ordenados(campos):
    """Ordena los campos por probabilidad de ser el nombre del participante.

    Acepta tanto `(nombre_campo, valor)` como valores sueltos. Los campos de
    curso/correo/DNI se descartan y los de nombre/apellido van primero.
    """
    lista = []
    for indice, campo in enumerate(campos):
        if isinstance(campo, (tuple, list)) and len(campo) == 2:
            nombre, valor = str(campo[0]), str(campo[1])
        else:
            nombre, valor = "", str(campo)
        clave = quitar_tildes(nombre.lower())
        partes = {p for p in re.split(r"[.\s_/-]+", clave) if p}
        if partes & CAMPOS_IGNORAR:
            continue
        if partes & CAMPOS_NOMBRE or any(k in clave for k in ("nombre", "apellido",
                                                              "participante", "alumno",
                                                              "estudiante", "name", "nome")):
            lista.append((0, indice, valor))
        else:
            lista.append((1, indice, valor))
    lista.sort(key=lambda fila: (fila[0], fila[1]))
    return [valor for _, _, valor in lista]


TRATAMIENTOS = (r"^(?:(?:sr\.?|sra\.?|srta\.?|dr\.?|dra\.?|ing\.?|lic\.?|mg\.?|abg\.?|"
                r"arq\.?|c\.p\.c\.?|don|doña|prof\.?|profesora?|señor|señora|"
                r"pastora?|reverend[oa]|rev\.?|rdo\.?|rvdo\.?|padre|herman[oa]|hnos?\.?|"
                r"hna\.?|apóstol|apostol|obispo|diácono|diacono|presb[íi]tero|"
                r"monseñor|monsenor|maestr[oa]|pr\.?|ps\.?|"
                r"excelent[íi]sim[oa]|distinguid[oa])\s+)+")

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "setiembre", "octubre", "noviembre", "diciembre")


RE_SOLO_LETRAS = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñÀ-ÖØ-öø-ÿÇç'’ .\-]+$")
