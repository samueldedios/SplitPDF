# Separar certificados

Convierte un PDF con un certificado por página en **un PDF por participante**,
con el nombre de la persona en el archivo y sin espacios ni guiones.

- Funciona en **Windows, macOS y Linux**.
- **Sin dependencias**: solo la biblioteca estándar de Python (3.8+). El motor
  de lectura y escritura de PDF está implementado en el propio proyecto.
- Se puede usar como **programa** (consola, `.exe`, lanzadores) o como
  **biblioteca** desde otro programa Python.
- Cada PDF generado se **verifica** volviendo a leerlo (1 página, mismo texto).

```
Certificado - MARÍA DE LA CRUZ GÓMEZ.pdf   ->   María_de_la_Cruz_Gómez.pdf
```

## Instalación

| Forma | Comando / archivo | Requisitos |
|---|---|---|
| Windows portable | `Separar certificados.exe` | ninguno |
| macOS | `Separar certificados.command` | Python 3 |
| Linux | `separar_certificados.sh` | Python 3 y `python3-tk` (opcional) |
| Como comando | `pipx install .` → `separar-certificados` | Python 3.8+ |
| Desde el código | `python separar_certificados.py` o `python -m separador` | Python 3.8+ |

En Windows también existe `Separar certificados.bat` para arrastrar el PDF.

## Uso

```
separar-certificados certificados.pdf
separar-certificados certificados.pdf --vista-previa --debug
separar-certificados certificados.pdf --sin-acentos -o ./salida
separar-certificados a.pdf b.pdf --lista-envio lista.csv
```

Opciones principales: `--vista-previa`, `--debug`, `--paginas`, `--nombres`,
`--patron`, `--linea`, `--prefijo`, `--sufijo`, `--separador`, `--sin-acentos`,
`--mayusculas`, `--lista-envio`, `--sobrescribir`, `--sin-verificar`.
Ver `separar-certificados --help` y `LEEME.txt` (guía de usuario).

### Cómo elige el nombre

1. `--nombres lista.txt` (un nombre por página).
2. `--patron "regex"` (grupo 1).
3. `--linea N`.
4. Automático: frases clave («Otorgado a», «Certifica que», «A nombre de»…) y,
   si no hay frase, el texto más grande de la página; descarta cargos,
   instituciones, fechas y títulos (Rev., Pr., Ps., Dr., Ing.…), lee campos de
   formulario y capas de texto invisibles.

## API de biblioteca

```python
from separador import Opciones, Resultado, separar_pdf

resultado: Resultado = separar_pdf(
    "certificados.pdf",
    Opciones(salida="salida/", sin_acentos=True, mayusculas="titulo"),
    progreso=None,          # None = silencioso; o una función que reciba texto
)
print(resultado.paginas, resultado.sin_nombre)
for pagina, nombre, archivo, metodo in resultado.registro:
    print(pagina, archivo)
print(resultado.lista_envio)
```

`separar_pdf` no imprime si `progreso=None`, no abre ventanas y no depende de
argparse: se puede llamar desde una GUI o un servicio. Las opciones inválidas
lanzan `ValueError`; un PDF ilegible lanza `PDFError` (y `PDFCifrado` si está
protegido).

## Arquitectura

```
separar_certificados.py      punto de entrada compatible (arrastrar y soltar)
separador/
├── __init__.py              API pública y __version__
├── __main__.py              python -m separador
├── cli.py                   argumentos, mensajes, diálogos Tk, código de salida
├── servicio.py              núcleo: Opciones, Resultado, separar_pdf, verificación
├── deteccion.py             nombre del participante (frases, tamaños, filtros)
├── nombres.py               nombre de archivo seguro/portable y deduplicación
├── texto_util.py            utilidades compartidas (tildes, palabras, partículas)
├── plataforma.py            diferencias por sistema (límites, abrir carpeta)
└── pdf/                     motor PDF (solo biblioteca estándar)
    ├── lexico.py            tokens, referencias indirectas, streams
    ├── filtros.py           Flate, LZW, RunLength, predictor PNG
    ├── lector.py            xref, ObjStm, reconstrucción, errores
    ├── escritor.py          una página como PDF independiente
    ├── fuentes.py           glifos, ToUnicode, anchos
    └── texto.py             operadores de contenido, líneas, campos AcroForm
```

Dependencias en una sola dirección:

```
cli ─▶ servicio ─▶ deteccion, nombres, plataforma, pdf.{lector,escritor,texto}
texto ─▶ fuentes, lector ─▶ lexico, filtros
```

Ningún módulo de dominio imprime ni abre ventanas: la salida se inyecta
(`progreso`) y los errores se propagan como excepciones. Así el mismo núcleo
sirve para la consola, el `.exe` y una futura interfaz gráfica.

## Desarrollo

```bash
python -m pip install -e ".[dev]"     # ruff (lint) y pytest (opcional)
ruff check .                          # análisis estático
python -m unittest discover -s tests  # pruebas de la API pública
python tests/run_tests.py             # 727 comprobaciones (unitarias + e2e)
python tests/verificar_render.py      # opcional, Windows: compara el render
python build.py                       # compila el ejecutable del sistema actual
```

Estructura de pruebas:

| Archivo | Qué cubre |
|---|---|
| `tests/test_api.py` | API pública, errores, códigos de salida, silencio al importar |
| `tests/run_tests.py` | nombres, detección, portabilidad y flujo completo por consola |
| `tests/make_test_pdfs.py` | PDFs de prueba (Type0, ObjStm, AcroForm, capas invisibles) |
| `tests/validar_pdf.py` | validador independiente de la estructura de los PDF generados |

## Versionado y compatibilidad

- **SemVer** (`MAYOR.MENOR.PARCHE`): `2.2` agrega la API de biblioteca sin
  romper la consola; un cambio incompatible sube `MAYOR`.
- Se mantiene compatibilidad con **Python 3.8+** y con los tres sistemas.
- Los nombres de archivo generados son estables entre versiones (misma entrada
  → mismo nombre), salvo que se pida lo contrario con una opción.
- Política de obsolescencia: una opción se marca como obsoleta durante al menos
  una versión MENOR antes de eliminarse.

## Cómo extender

- **Otro formato de certificado**: añade una frase clave en
  `deteccion.FRASES_CLAVE` o usa `--patron`; no hace falta tocar el motor PDF.
- **Otro criterio de nombre**: `nombres.limpiar_nombre_archivo` es el único
  punto que decide el texto final del archivo.
- **Otro filtro de PDF**: agrega su decodificador en `pdf/filtros.py` y
  enlázalo en `lector.decode_stream`.
- **Otra interfaz** (GUI, web, servicio): usa `separar_pdf` y muestra el
  `Resultado`; no dupliques la lógica de detección.
