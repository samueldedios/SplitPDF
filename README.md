# Separar certificados

Convierte un PDF con un certificado por página en **un PDF por participante**,
con el nombre de la persona en el archivo y sin espacios ni guiones.

- **Ventana de aplicación propia en Windows, macOS y Linux**: HTML/CSS/JS
  estándar dentro de una ventana sin pestañas (motor web del sistema), todo en
  una sola pantalla. Si no hay motor compatible, se abre en el navegador.
- **Guarda junto al PDF original**: por defecto crea `<nombre>_separados` en la
  misma carpeta del archivo de entrada.
- **Sin dependencias**: solo la biblioteca estándar de Python (3.8+). El motor
  de lectura y escritura de PDF está implementado en el propio proyecto.
- También funciona como **programa de consola** y como **biblioteca**.
- Cada PDF generado se **verifica** volviendo a leerlo (1 página, mismo texto).

```
Certificado - MARÍA DE LA CRUZ GÓMEZ.pdf   ->   María_de_la_Cruz_Gómez.pdf
```

## Instalación

| Forma | Comando / archivo | Requisitos |
|---|---|---|
| Windows portable | `Separar certificados.exe` (doble clic) | ninguno |
| macOS | `Separar certificados.command` | Python 3 |
| Linux | `separar_certificados.sh` | Python 3 |
| Como comando | `pipx install .` → `separar-certificados` | Python 3.8+ |
| Desde el código | `python separar_certificados.py` o `python -m separador` | Python 3.8+ |

Sin argumentos se abre la **interfaz web**; con un PDF como argumento se procesa
por consola. En Windows también existe `Separar certificados.bat`.

## Interfaz gráfica (ventana propia)

```bash
separar-certificados                       # ventana propia (o navegador si no hay motor)
separar-certificados --navegador           # forzar navegador
separar-certificados --tamano 1280x800     # tamaño de la ventana
separar-certificados --sin-navegador       # solo servidor, muestra la dirección
```

- **Diálogo nativo** para elegir varios PDF (rutas reales, Windows/macOS/Linux).
- Si arrastras PDF en el navegador, se suben y se descargan en ZIP.
- Opciones: separador, mayúsculas, prefijo/sufijo, páginas, sin acentos,
  verificación y detección avanzada (regex o número de línea).
- **Progreso en vivo** (Server-Sent Events) y registro de lo que ocurre.
- Descarga individual, **ZIP** (modo navegador), **CSV** de registro y botón
  **Abrir carpeta** con los archivos ya guardados junto al original.

Seguridad: escucha solo en `127.0.0.1`, exige un **token aleatorio** por sesión
(va en la URL que se abre), valida el `Host` para evitar *DNS rebinding*, no
sirve archivos fuera de la carpeta del trabajo y borra la carpeta al cerrar. No
sale a internet ni carga recursos externos (funciona sin conexión).

## Uso por consola

```
separar-certificados certificados.pdf
separar-certificados certificados.pdf --vista-previa --debug
separar-certificados certificados.pdf --sin-acentos -o ./salida
separar-certificados a.pdf b.pdf --lista-envio lista.csv
```

Opciones: `--vista-previa`, `--debug`, `--paginas`, `--nombres`, `--patron`,
`--linea`, `--prefijo`, `--sufijo`, `--separador`, `--sin-acentos`,
`--mayusculas`, `--lista-envio`, `--sobrescribir`, `--sin-verificar`, `--web`,
`--puerto`, `--sin-navegador`. Ver `separar-certificados --help` y `LEEME.txt`.

### Cómo elige el nombre

1. `--nombres lista.txt` (un nombre por página).
2. `--patron "regex"` (grupo 1).
3. `--linea N`.
4. Automático: frases clave («Otorgado a», «Certifica que»…), el texto más
   grande de la página, descarte de cargos/instituciones/fechas y de
   tratamientos (Rev., Pr., Ps., Dr., Ing.…); lee campos de formulario y capas
   de texto invisibles.

## API de biblioteca

```python
from separador import Opciones, separar_pdf

resultado = separar_pdf(
    "certificados.pdf",
    Opciones(salida="salida/", sin_acentos=True, mayusculas="titulo"),
    progreso=None,                          # None = silencioso
    al_pagina=lambda n, total, archivo: print(n, total, archivo),
)
print(resultado.paginas, resultado.sin_nombre)
for pagina, nombre, archivo, metodo in resultado.registro:
    print(archivo)
```

`separar_pdf` no imprime si `progreso=None`, no abre ventanas y no depende de
argparse. Opciones inválidas lanzan `ValueError`; un PDF ilegible lanza
`PDFError` (y `PDFCifrado` si está protegido).

## Arquitectura

```
separar_certificados.py      punto de entrada (arrastrar y soltar)
separador/
├── __init__.py              API pública y __version__
├── __main__.py              python -m separador
├── cli.py                   argumentos, consola, lanzador de la interfaz web
├── servicio.py              núcleo: Opciones, Resultado, separar_pdf
├── deteccion.py             nombre del participante
├── nombres.py               nombre de archivo seguro/portable y deduplicación
├── texto_util.py            utilidades compartidas (tildes, palabras, partículas)
├── plataforma.py            diferencias por sistema (límites, abrir carpeta)
├── escritorio.py            ventana de aplicación (motor web del sistema)
├── dialogos.py              diálogos nativos para elegir PDF y carpetas
├── web/                     interfaz gráfica local (sin dependencias)
│   ├── servidor.py          HTTP + SSE, trabajos, descargas, token y validaciones
│   ├── index.html           estructura semántica y accesible
│   ├── app.css              diseño adaptable con tema claro/oscuro
│   ├── app.js               estado, arrastrar y soltar, progreso, descargas
│   └── favicon.svg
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
cli ─▶ web ─▶ servicio
web (HTML/CSS/JS) ─▶ HTTP/JSON/SSE ─▶ web.servidor
pdf.texto ─▶ fuentes, lector ─▶ lexico, filtros
```

Ningún módulo de dominio imprime, abre ventanas ni parsea argumentos: la salida
se inyecta (`progreso`, `al_pagina`) y los errores se propagan como excepciones.
Así el mismo núcleo sirve para la consola, el `.exe` y la interfaz web.

## Desarrollo

```bash
python -m pip install -e ".[dev]"     # ruff (lint) y pytest (opcional)
ruff check .                          # análisis estático
python -m unittest discover -s tests  # API + interfaz web
python tests/run_tests.py             # 727 comprobaciones (unitarias + e2e)
python tests/verificar_render.py      # opcional, Windows: compara el render
python -m separador --web --sin-navegador --puerto 8765   # servidor de desarrollo
python build.py                       # compila el ejecutable del sistema actual
```

| Archivo | Qué cubre |
|---|---|
| `tests/test_api.py` | API pública, errores, silencio al importar |
| `tests/test_web.py` | token, subida, rutas locales, SSE, descargas, Host |
| `tests/run_tests.py` | nombres, detección, portabilidad y flujo por consola |
| `tests/make_test_pdfs.py` | PDFs de prueba (Type0, ObjStm, AcroForm, capas invisibles) |
| `tests/validar_pdf.py` | validador independiente de la estructura de los PDF |

## Versionado y compatibilidad

- **SemVer**: `3.1` añade la ventana propia y el guardado junto al PDF. Un cambio
  incompatible sube `MAYOR`.
- Se mantiene compatibilidad con **Python 3.8+** y con los tres sistemas.
- Los nombres de archivo generados son estables entre versiones.
- Política de obsolescencia: una opción se marca como obsoleta durante al menos
  una versión MENOR antes de eliminarse.

## Cómo extender

- **Otro formato de certificado**: añade una frase clave en
  `deteccion.FRASES_CLAVE` o usa `--patron`.
- **Otro criterio de nombre**: `nombres.limpiar_nombre_archivo` es el único
  punto que decide el texto final.
- **Otro filtro de PDF**: decodificador en `pdf/filtros.py` y enlace en
  `lector.decode_stream`.
- **Otra interfaz** (escritorio, web externa): usa `separar_pdf`; la interfaz
  web muestra el patrón (subir → opciones → SSE → descargar).
