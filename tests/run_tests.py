"""Batería de pruebas de "Split Certificates PDF" (unitarias + extremo a extremo)."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(errors="replace")   # consolas sin UTF-8 (cp850/cp1252)
    except Exception:
        pass

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "split_certificates_pdf.py"
TMP = RAIZ / ".tmp" / "pruebas"
PDFS = TMP / "pdfs"
SALIDAS = TMP / "salidas"

sys.path.insert(0, str(RAIZ))
from separador import deteccion, nombres, plataforma  # noqa: E402
from separador.pdf import lector  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validar_pdf  # noqa: E402

fallos = []
pruebas = [0]


def check(nombre, cond, detalle=""):
    pruebas[0] += 1
    if not cond:
        fallos.append("%s%s" % (nombre, (": " + detalle) if detalle else ""))
        print("FALLO  %s%s" % (nombre, (" -> " + detalle) if detalle else ""))
    else:
        print("ok     %s" % nombre)


def correr(*args, timeout=120):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    p = subprocess.run([sys.executable, str(SCRIPT)] + [str(a) for a in args],
                       capture_output=True, env=env, timeout=timeout)
    return p.returncode, p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")


def paginas_pdf(ruta):
    pdf = lector.PDF(Path(ruta).read_bytes())
    pags = []
    for _ref, page, inh in pdf.pages():
        p = dict(page)
        for k, v in inh.items():
            p.setdefault(k, v)
        cont = pdf.r(p.get("Contents"))
        partes = cont if isinstance(cont, list) else [cont]
        datos = b""
        for c in partes:
            if c is not None:
                datos += lector.decode_stream(pdf.r(c), pdf)
        pags.append((datos, tuple(pdf.r(p.get("MediaBox")) or ()), len(pdf.pages())))
    return pags, pdf


def nombre_valido(nombre):
    if " " in nombre or "-" in nombre:
        return False
    base = nombre[:-4] if nombre.endswith(".pdf") else nombre
    if nombre.startswith("_") or base.endswith("_"):
        return False
    return bool(re.fullmatch(r"[^\\/:*?\"<>|]+\.pdf", nombre))


def revisar_salida(carpeta, esperados, pdf_origen, paginas=None):
    """Comprueba los nombres esperados (en orden de página) y valida cada PDF."""
    carpeta = Path(carpeta)
    archivos = sorted(p.name for p in carpeta.glob("*.pdf"))
    check("  nombres esperados", archivos == sorted(esperados),
          "obtenido=%s esperado=%s" % (archivos, sorted(esperados)))
    orig_pags, _ = paginas_pdf(pdf_origen)
    if paginas is None:
        paginas = list(range(1, len(esperados) + 1))
        check("  cantidad de páginas", len(esperados) == len(orig_pags),
              "%d esperadas vs %d páginas" % (len(esperados), len(orig_pags)))
    for nombre, num in zip(esperados, paginas):
        idx = num - 1
        ruta = carpeta / nombre
        if not ruta.exists():
            check("  existe %s" % nombre, False)
            continue
        check("  existe %s" % nombre, True)
        check("  nombre limpio %s" % nombre, nombre_valido(nombre))
        try:
            validar_pdf.validar(ruta, None, 1)
            check("  válido %s" % nombre, True)
        except Exception as e:
            check("  válido %s" % nombre, False, str(e))
            continue
        sal_pags, _ = paginas_pdf(ruta)
        if idx < len(orig_pags):
            check("  contenido igual %s" % nombre, sal_pags[0][0] == orig_pags[idx][0],
                  "el stream de contenido cambió")
            check("  mediabox igual %s" % nombre, sal_pags[0][1] == orig_pags[idx][1],
                  "%r != %r" % (sal_pags[0][1], orig_pags[idx][1]))


def caso(nombre, args, esperados=None, pdf=None, rc=0, contiene=None, paginas=None):
    print("\n===== %s =====" % nombre)
    codigo, salida = correr(*args)
    check("código de salida", codigo == rc, "rc=%s salida=%s" % (codigo, salida[-400:]))
    if contiene:
        check("mensaje esperado", contiene in salida, salida[-400:])
    if esperados is not None:
        carpeta = Path(esperados[0])
        revisar_salida(carpeta, esperados[1], pdf or (PDFS / "basico.pdf"), paginas)


def limpiar():
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------
# 1) Pruebas unitarias
# --------------------------------------------------------------------------
def unitarias():
    print("\n===== unitarias: nombres de archivo =====")
    L = nombres.limpiar_nombre_archivo
    check("Juan Pérez", L("Juan Pérez") == "Juan_Pérez", L("Juan Pérez"))
    check("espacios y guiones", L("  ANA - MARÍA  PÉREZ ") == "ANA_MARÍA_PÉREZ",
          L("  ANA - MARÍA  PÉREZ "))
    check("apóstrofo", L("O'Brien") == "OBrien", L("O'Brien"))
    check("guiones bajos repetidos", L("Juan__Pérez") == "Juan_Pérez", L("Juan__Pérez"))
    check("separador .", L("Juan Pérez", separador=".") == "Juan.Pérez",
          L("Juan Pérez", separador="."))
    check("separador vacío", L("Juan Pérez", separador="") == "JuanPérez",
          L("Juan Pérez", separador=""))
    check("sin acentos", L("Pérez Muñoz", sin_acentos=True) == "Perez_Munoz",
          L("Pérez Muñoz", sin_acentos=True))
    check("reservado CON", L("CON") == "CON_1", L("CON"))
    check("solo signos", L("???") == "", repr(L("???")))
    check("ruta windows", L('A/B\\C:D*E?F"G') == "A_B_C_D_E_F_G", L('A/B\\C:D*E?F"G'))
    largo = L("María de los Ángeles Fernández de Córdova y Gutiérrez Rojas", max_len=20)
    check("recorte por palabras", len(largo) <= 20 and not largo.endswith("_"), largo)
    check("sin punto inicial", L("...Juan") == "Juan", L("...Juan"))
    check("números se conservan", L("Juan Pérez 2") == "Juan_Pérez_2", L("Juan Pérez 2"))

    print("\n===== unitarias: portabilidad (macOS/Linux) =====")
    import unicodedata as _ud
    # invariantes válidas en los tres sistemas
    muestra = ["María de los Ángeles Fernández de Córdova y Gutiérrez Rojas",
               "JEAN-PIERRE O'BRIEN", "¿Ñandú? * 2026 / test:a|b<c>d\"e",
               "  .CON. ", "emoji 😀 Juan Pérez"]
    for texto in muestra:
        nombre = L(texto, max_len=110)
        check("portable sin chars inválidos %r" % texto[:18],
              not re.search(r'[\\/:*?"<>|\x00-\x1f]', nombre), nombre)
        check("portable sin punto inicial %r" % texto[:18], not nombre.startswith("."), nombre)
        check("portable sin espacio final %r" % texto[:18],
              nombre == nombre.rstrip(" ."), nombre)

    # límite en BYTES (macOS/Linux: 255 bytes por componente)
    nombre = L("María de los Ángeles Fernández de Córdova y Gutiérrez Rojas",
               max_len=250, max_bytes=40)
    check("recorte por bytes", len(nombre.encode("utf-8")) <= 40, repr(nombre))
    check("recorte por bytes válido", nombre.encode("utf-8").decode("utf-8") == nombre)
    check("recorte por bytes sin '_' final", not nombre.endswith("_"), repr(nombre))
    # no debe partir un carácter multibyte (á = 2 bytes, 😀 = 4 bytes)
    nombre = L("ÁÁÁÁÁÁÁÁÁÁÁÁÁÁÁÁÁÁÁÁ", max_bytes=7)
    check("no parte multibyte", nombre.encode("utf-8").decode("utf-8") == nombre, repr(nombre))
    emoji = L("Juan 😀 Pérez", max_bytes=10)
    check("emoji no rompe",
          len(emoji.encode("utf-8")) <= 10 and emoji.encode("utf-8").decode("utf-8") == emoji,
          repr(emoji))

    # límites por sistema
    win_prev, mac_prev, lin_prev = plataforma.ES_WINDOWS, plataforma.ES_MACOS, plataforma.ES_LINUX
    try:
        plataforma.ES_WINDOWS = True
        chars, bytes_ = plataforma.limites_nombre(TMP)
        check("límites Windows", isinstance(chars, int) and bytes_ is None and 30 <= chars <= 110,
              (chars, bytes_))
        plataforma.ES_WINDOWS = False
        chars, bytes_ = plataforma.limites_nombre(TMP)
        check("límites POSIX", chars == bytes_ and chars >= 200, (chars, bytes_))
    finally:
        plataforma.ES_WINDOWS, plataforma.ES_MACOS, plataforma.ES_LINUX = win_prev, mac_prev, lin_prev

    # NFC/NFD y mayúsculas: misma clave para no duplicar en macOS/Linux
    nfc = "José Pérez"
    nfd = _ud.normalize("NFD", nfc)
    check("clave NFC==NFD", nombres.clave_nombre(nfc) == nombres.clave_nombre(nfd))
    check("clave sin mayúsculas", nombres.clave_nombre("JUAN") == nombres.clave_nombre("juan"))

    # dedupe sin distinguir mayúsculas (archivo existente "juan.pdf")
    carpeta = TMP / "dedupe_plataforma"
    shutil.rmtree(carpeta, ignore_errors=True)
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "juan.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
    existentes = {nombres.clave_nombre(p.stem) for p in carpeta.glob("*.pdf")}
    destino = nombres.nombre_unico(carpeta, "Juan", set(), False, existentes)
    check("dedupe insensible a mayúsculas", destino.name == "Juan(2).pdf", destino.name)
    # dos nombres iguales dentro de la misma corrida
    usados = set()
    d1 = nombres.nombre_unico(carpeta, "Ana", usados, True)
    d2 = nombres.nombre_unico(carpeta, "Ana", usados, True)
    check("dedupe dentro de la corrida", (d1.name, d2.name) == ("Ana.pdf", "Ana(2).pdf"),
          (d1.name, d2.name))

    # abrir_carpeta usa el comando correcto en cada sistema y nunca lanza error
    llamadas = []

    class PopenFalso:
        def __init__(self, orden, *a, **k):
            llamadas.append(orden)

    popen_previo = plataforma.subprocess.Popen
    try:
        plataforma.subprocess.Popen = PopenFalso
        plataforma.ES_WINDOWS, plataforma.ES_MACOS, plataforma.ES_LINUX = False, True, False
        plataforma.abrir_carpeta(TMP / "x")
        plataforma.ES_MACOS, plataforma.ES_LINUX = False, True
        plataforma.abrir_carpeta(TMP / "x")
        plataforma.subprocess.Popen = lambda *a, **k: (_ for _ in ()).throw(OSError("sin xdg-open"))
        plataforma.abrir_carpeta(TMP / "x")  # no debe lanzar
    finally:
        plataforma.subprocess.Popen = popen_previo
        plataforma.ES_WINDOWS, plataforma.ES_MACOS, plataforma.ES_LINUX = win_prev, mac_prev, lin_prev
    check("abrir carpeta macOS", llamadas and llamadas[0][0] == "open", str(llamadas[:1]))
    check("abrir carpeta Linux", len(llamadas) > 1 and llamadas[1][0] == "xdg-open",
          str(llamadas[:2]))

    print("\n===== unitarias: mayúsculas =====")
    A = nombres.aplicar_caso
    check("titulo_suave", A("MARÍA DE LA CRUZ", "titulo_suave") == "María de la Cruz",
          A("MARÍA DE LA CRUZ", "titulo_suave"))
    check("titulo", A("MARÍA DE LA CRUZ", "titulo") == "María De La Cruz",
          A("MARÍA DE LA CRUZ", "titulo"))
    check("auto mayúsculas", A("JUAN PÉREZ", "auto") == "Juan Pérez", A("JUAN PÉREZ", "auto"))
    check("auto respeta mixto", A("Juan Pérez", "auto") == "Juan Pérez", A("Juan Pérez", "auto"))
    check("mayus", A("Juan Pérez", "mayus") == "JUAN PÉREZ", A("Juan Pérez", "mayus"))
    check("compuesto", A("JEAN-PIERRE", "titulo") == "Jean-Pierre", A("JEAN-PIERRE", "titulo"))
    check("igual", A("juan pérez", "igual") == "juan pérez", A("juan pérez", "igual"))

    print("\n===== unitarias: normalizar y validar nombres =====")
    N = deteccion.normalizar_nombre
    check("quita DNI", N("JUAN PÉREZ, DNI 12345678") == "JUAN PÉREZ",
          N("JUAN PÉREZ, DNI 12345678"))
    check("quita tratamiento", N("DRA. ROSA MARÍA DE LA CRUZ") == "ROSA MARÍA DE LA CRUZ",
          N("DRA. ROSA MARÍA DE LA CRUZ"))
    check("quita cargo", N("JUAN PÉREZ - INGENIERO") == "JUAN PÉREZ",
          N("JUAN PÉREZ - INGENIERO"))
    check("quita paréntesis", N("ANA LUCÍA (DNI 456)") == "ANA LUCÍA",
          N("ANA LUCÍA (DNI 456)"))
    check("quita identificado", N('LUIS TORRES identificado con DNI 87654321') == "LUIS TORRES",
          N("LUIS TORRES identificado con DNI 87654321"))

    P = deteccion.parece_nombre
    check("nombre ok", P("MARÍA DE LA CRUZ GÓMEZ") is True)
    check("institución no", P("UNIVERSIDAD NACIONAL DE INGENIERÍA") is False)
    check("documento no", P("CERTIFICADO DE PARTICIPACIÓN") is False)
    check("fecha no", P("Lima, 25 de noviembre de 2026") is False)
    check("una palabra no", P("Juan") is False)
    check("una palabra con permiso", P("VALERIA", permitir_una=True) is True)
    check("frase no", P("ha completado el diplomado") is False)

    print("\n===== unitarias: detección sobre líneas =====")

    def lineas(pares):
        return [{"texto": t, "tam": s, "y": -i * 40, "x": 0} for i, (t, s) in enumerate(pares)]

    nombre, metodo = deteccion.detectar_nombre(lineas([("OTORGADO A", 16), ("JUAN PÉREZ", 28)]))
    check("frase + siguiente línea", nombre == "JUAN PÉREZ", str(nombre))
    nombre, _ = deteccion.detectar_nombre(lineas([("Se otorga el presente certificado a:", 14),
                                            ("ANA LUCÍA RÍOS", 26)]))
    check("frase con dos puntos", nombre == "ANA LUCÍA RÍOS", str(nombre))
    nombre, _ = deteccion.detectar_nombre(lineas([("UNIVERSIDAD NACIONAL", 36),
                                            ("PEDRO JOSÉ RAMOS", 26)]))
    check("descarta institución", nombre == "PEDRO JOSÉ RAMOS", str(nombre))
    nombre, _ = deteccion.detectar_nombre(lineas([("MARÍA", 30), ("FERNÁNDEZ SOTO", 30)]))
    check("nombre en dos renglones", nombre == "MARÍA FERNÁNDEZ SOTO", str(nombre))
    nombre, _ = deteccion.detectar_nombre(lineas([("CONSTANCIA", 30),
                                            ("No se otorga a ninguna persona", 12)]))
    check("sin nombre", nombre is None, str(nombre))
    nombre, _ = deteccion.detectar_nombre(lineas([("OTORGADO", 14), ("A", 14), ("LUZ MARINA PEÑA", 26)]))
    check("frase partida", nombre == "LUZ MARINA PEÑA", str(nombre))


# --------------------------------------------------------------------------
# 2) Pruebas de extremo a extremo
# --------------------------------------------------------------------------
def e2e():
    esperados = {
        "basico": ["María_de_la_Cruz_Gómez.pdf", "Juan_Pérez_Rodríguez.pdf",
                   "Ana_María_Pérez_León.pdf", "Luis_Alberto_Ñaupa_Quispe.pdf",
                   "Carla_Mendoza_Vega.pdf", "pagina_006.pdf"],
        "especial": ["Jean_Pierre_OBrien.pdf", "Rosa_María_de_la_Cruz.pdf",
                     "Ana_Lucía_del_Águila_Roca.pdf"],
        "institucion": ["Carlos_Alberto_Ruiz.pdf", "Valeria_Sofía_Castro.pdf"],
        "sin_frase": ["Valeria_Sofía_Castro.pdf"],
        "type0": ["Carmen_Rosa_Delgado.pdf", "José_Ángel_Muñoz.pdf"],
        "type0_char": ["José_Ángel_Muñoz.pdf"],
        "objstm": ["Sofía_Ramos_Díaz.pdf"],
        "xref_roto": ["José_Luis_Torres.pdf"],
        "formulario": ["Miguel_Ángel_Sosa.pdf", "Rosa_Elena_Pinto.pdf"],
        "repetidos": ["Juan_Pérez.pdf", "Juan_Pérez(2).pdf", "Juan_Pérez(3).pdf"],
        "sin_texto": ["pagina_001.pdf", "pagina_002.pdf"],
        "invisible": ["Tomas_Urbina_Arevalo.pdf"],
    }
    for clave, lista in esperados.items():
        destino = SALIDAS / clave
        caso("e2e %s" % clave, [PDFS / (clave + ".pdf"), "-o", destino], [destino, lista],
             pdf=PDFS / (clave + ".pdf"))

    caso("e2e cifrado", [PDFS / "cifrado.pdf", "-o", SALIDAS / "cifrado"], rc=1,
         contiene="cifrado")

    # --- opciones ---------------------------------------------------------
    destino = SALIDAS / "sin_acentos"
    caso("opción --sin-acentos",
         [PDFS / "basico.pdf", "-o", destino, "--sin-acentos"],
         [destino, ["Maria_de_la_Cruz_Gomez.pdf", "Juan_Perez_Rodriguez.pdf",
                    "Ana_Maria_Perez_Leon.pdf", "Luis_Alberto_Naupa_Quispe.pdf",
                    "Carla_Mendoza_Vega.pdf", "pagina_006.pdf"]])

    destino = SALIDAS / "punto"
    caso("opción --separador .",
         [PDFS / "basico.pdf", "-o", destino, "--separador", "."],
         [destino, ["María.de.la.Cruz.Gómez.pdf", "Juan.Pérez.Rodríguez.pdf",
                    "Ana.María.Pérez.León.pdf", "Luis.Alberto.Ñaupa.Quispe.pdf",
                    "Carla.Mendoza.Vega.pdf", "pagina_006.pdf"]])

    destino = SALIDAS / "pegado"
    caso("opción --separador vacío",
         [PDFS / "basico.pdf", "-o", destino, "--separador", ""],
         [destino, ["MaríadelaCruzGómez.pdf", "JuanPérezRodríguez.pdf",
                    "AnaMaríaPérezLeón.pdf", "LuisAlbertoÑaupaQuispe.pdf",
                    "CarlaMendozaVega.pdf", "pagina_006.pdf"]])

    destino = SALIDAS / "prefijo"
    caso("opción --prefijo",
         [PDFS / "basico.pdf", "-o", destino, "--prefijo", "Certificado - "],
         [destino, ["Certificado_María_de_la_Cruz_Gómez.pdf",
                    "Certificado_Juan_Pérez_Rodríguez.pdf",
                    "Certificado_Ana_María_Pérez_León.pdf",
                    "Certificado_Luis_Alberto_Ñaupa_Quispe.pdf",
                    "Certificado_Carla_Mendoza_Vega.pdf", "pagina_006.pdf"]])

    destino = SALIDAS / "mayus"
    caso("opción --mayusculas mayus",
         [PDFS / "basico.pdf", "-o", destino, "--mayusculas", "mayus"],
         [destino, ["MARÍA_DE_LA_CRUZ_GÓMEZ.pdf", "JUAN_PÉREZ_RODRÍGUEZ.pdf",
                    "ANA_MARÍA_PÉREZ_LEÓN.pdf", "LUIS_ALBERTO_ÑAUPA_QUISPE.pdf",
                    "CARLA_MENDOZA_VEGA.pdf", "pagina_006.pdf"]])

    destino = SALIDAS / "paginas"
    caso("opción --paginas 2-3",
         [PDFS / "basico.pdf", "-o", destino, "--paginas", "2-3"],
         [destino, ["Juan_Pérez_Rodríguez.pdf", "Ana_María_Pérez_León.pdf"]],
         paginas=[2, 3])

    # --- --nombres --------------------------------------------------------
    lista = TMP / "nombres.txt"
    lista.write_text("\n".join(["PERSONA UNO", "PERSONA DOS", "PERSONA TRES",
                                "PERSONA CUATRO", "PERSONA CINCO", "PERSONA SEIS"]),
                     encoding="utf-8")
    destino = SALIDAS / "nombres_txt"
    caso("opción --nombres .txt",
         [PDFS / "basico.pdf", "-o", destino, "--nombres", lista],
         [destino, ["Persona_Uno.pdf", "Persona_Dos.pdf", "Persona_Tres.pdf",
                    "Persona_Cuatro.pdf", "Persona_Cinco.pdf", "Persona_Seis.pdf"]])

    lista_csv = TMP / "nombres.csv"
    lista_csv.write_text("pagina;nombre\n3;PEDRO TEST UNO\n1;MARÍA TEST DOS\n",
                         encoding="utf-8-sig")
    destino = SALIDAS / "nombres_csv"
    caso("opción --nombres .csv por página",
         [PDFS / "basico.pdf", "-o", destino, "--nombres", lista_csv],
         [destino, ["María_Test_Dos.pdf", "pagina_002.pdf", "Pedro_Test_Uno.pdf",
                    "pagina_004.pdf", "pagina_005.pdf", "pagina_006.pdf"]])

    # --- --patron y --linea ----------------------------------------------
    destino = SALIDAS / "patron"
    caso("opción --patron",
         [PDFS / "basico.pdf", "-o", destino, "--patron", r"Otorgado a:?\s*(.+)"],
         [destino, ["pagina_001.pdf", "Juan_Pérez_Rodríguez.pdf", "pagina_003.pdf",
                    "pagina_004.pdf", "pagina_005.pdf", "pagina_006.pdf"]])

    destino = SALIDAS / "linea"
    caso("opción --linea 2",
         [PDFS / "basico.pdf", "-o", destino, "--linea", "2"],
         [destino, ["Se_otorga_el_presente_certificado_a.pdf", "Otorgado_a.pdf",
                    "Ana_María_Pérez_León.pdf", "Luis_Alberto_Ñaupa_Quispe.pdf",
                    "Mendoza_Vega.pdf",
                    "Este_documento_no_contiene_el_nombre_del_participante.pdf"]])

    # --- --lista-envio ----------------------------------------------------
    destino = SALIDAS / "envio"
    csv_envio = TMP / "lista_envio.csv"
    caso("opción --lista-envio",
         [PDFS / "basico.pdf", "-o", destino, "--lista-envio", csv_envio],
         [destino, ["María_de_la_Cruz_Gómez.pdf", "Juan_Pérez_Rodríguez.pdf",
                    "Ana_María_Pérez_León.pdf", "Luis_Alberto_Ñaupa_Quispe.pdf",
                    "Carla_Mendoza_Vega.pdf", "pagina_006.pdf"]])
    check("csv de envío existe", csv_envio.exists())
    if csv_envio.exists():
        lineas = csv_envio.read_text(encoding="utf-8-sig").splitlines()
        check("csv cabecera", lineas[0] == "Correo;Nombre;Archivo", lineas[0])
        check("csv 6 filas", len(lineas) == 7, str(len(lineas)))
        check("csv archivo", lineas[1].split(";")[2] == "María_de_la_Cruz_Gómez.pdf",
              lineas[1])

    # --- --vista-previa no crea nada -------------------------------------
    destino = SALIDAS / "no_debe_existir"
    codigo, salida = correr(PDFS / "basico.pdf", "-o", destino, "--vista-previa")
    check("vista previa rc", codigo == 0, salida[-300:])
    check("vista previa no crea carpeta", not destino.exists())
    check("vista previa lista nombres", "María_de_la_Cruz_Gómez.pdf" in salida, salida[-300:])

    # --- varios PDF a la vez ---------------------------------------------
    destino = SALIDAS / "multi"
    codigo, salida = correr(PDFS / "basico.pdf", PDFS / "repetidos.pdf", "-o", destino)
    check("multi rc", codigo == 0, salida[-500:])
    check("multi subcarpeta 1", (destino / "basico_separados").is_dir())
    check("multi subcarpeta 2", (destino / "repetidos_separados").is_dir())
    if (destino / "repetidos_separados").is_dir():
        revisar_salida(destino / "repetidos_separados",
                       ["Juan_Pérez.pdf", "Juan_Pérez(2).pdf", "Juan_Pérez(3).pdf"],
                       PDFS / "repetidos.pdf")

    # --- carpeta con espacios y tildes -----------------------------------
    carpeta = TMP / "carpeta con espacios" / "ñandú"
    carpeta.mkdir(parents=True, exist_ok=True)
    origen = carpeta / "certificados de prueba.pdf"
    shutil.copy(PDFS / "basico.pdf", origen)
    codigo, salida = correr(origen)
    check("ruta con espacios rc", codigo == 0, salida[-500:])
    salida_dir = carpeta / "certificados de prueba_separados"
    check("ruta con espacios carpeta", salida_dir.is_dir())
    if salida_dir.is_dir():
        revisar_salida(salida_dir, ["María_de_la_Cruz_Gómez.pdf", "Juan_Pérez_Rodríguez.pdf",
                                    "Ana_María_Pérez_León.pdf", "Luis_Alberto_Ñaupa_Quispe.pdf",
                                    "Carla_Mendoza_Vega.pdf", "pagina_006.pdf"], origen)

    # --- sobrescribir -----------------------------------------------------
    destino = SALIDAS / "sobrescribir"
    esperados_basico = ["María_de_la_Cruz_Gómez.pdf", "Juan_Pérez_Rodríguez.pdf",
                        "Ana_María_Pérez_León.pdf", "Luis_Alberto_Ñaupa_Quispe.pdf",
                        "Carla_Mendoza_Vega.pdf", "pagina_006.pdf"]
    caso("opción --sobrescribir (1ª vez)", [PDFS / "basico.pdf", "-o", destino],
         [destino, esperados_basico])
    codigo, salida = correr(PDFS / "basico.pdf", "-o", destino, "--sobrescribir")
    check("sobrescribir rc", codigo == 0, salida[-400:])
    revisar_salida(destino, esperados_basico, PDFS / "basico.pdf")
    codigo, salida = correr(PDFS / "repetidos.pdf", "-o", destino, "--sobrescribir")
    check("sobrescribir repetidos rc", codigo == 0, salida[-400:])

    destino = SALIDAS / "sin_sobrescribir"
    caso("re-ejecutar sin --sobrescribir (1ª vez)",
         [PDFS / "repetidos.pdf", "-o", destino],
         [destino, ["Juan_Pérez.pdf", "Juan_Pérez(2).pdf", "Juan_Pérez(3).pdf"]],
         pdf=PDFS / "repetidos.pdf")
    codigo, salida = correr(PDFS / "repetidos.pdf", "-o", destino)
    archivos = sorted(p.name for p in destino.glob("*.pdf"))
    check("re-ejecutar no pisa archivos", len(archivos) == 6, str(archivos))
    check("re-ejecutar agrega (4)", "Juan_Pérez(4).pdf" in archivos, str(archivos))
    check("re-ejecutar conserva dentro de la corrida",
          "Juan_Pérez(2).pdf" in archivos and "Juan_Pérez(3).pdf" in archivos, str(archivos))

    # --- PDF grande (rendimiento) ----------------------------------------
    grande = TMP / "grande.pdf"
    import make_test_pdfs as mk
    paginas = [mk.T(72, 700, 16, "Otorgado a") + mk.T(72, 620, 28, "PERSONA NUMERO %d" % i)
               for i in range(60)]
    grande.write_bytes(mk.simple_pdf(paginas))
    destino = SALIDAS / "grande"
    import time
    t0 = time.time()
    codigo, salida = correr(grande, "-o", destino, timeout=300)
    segundos = time.time() - t0
    check("60 páginas rc", codigo == 0, salida[-300:])
    check("60 páginas rápido (<90s)", segundos < 90, "%.1fs" % segundos)
    check("60 páginas completas", len(list(destino.glob("*.pdf"))) == 60,
          str(len(list(destino.glob("*.pdf")))))
    print("      tiempo: %.1f s" % segundos)

    # --- registro ---------------------------------------------------------
    reg = (SALIDAS / "basico" / "_registro.csv")
    check("registro existe", reg.exists())
    if reg.exists():
        filas = reg.read_text(encoding="utf-8-sig").splitlines()
        check("registro cabecera", filas[0] == "pagina;nombre_detectado;archivo;metodo", filas[0])
        check("registro 6 filas", len(filas) == 7, str(len(filas)))
        check("registro última fila", "pagina_006.pdf" in filas[-1], filas[-1])


def main():
    limpiar()
    print("Generando PDFs de prueba...")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import make_test_pdfs
    make_test_pdfs.make_all(PDFS)
    SALIDAS.mkdir(parents=True, exist_ok=True)
    unitarias()
    e2e()
    print("\n%d pruebas, %d fallos" % (pruebas[0], len(fallos)))
    for f in fallos:
        print("  - %s" % f)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
