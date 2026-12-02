# Guía de desarrollo

Cómo preparar el entorno, probar, compilar y publicar **PDF Split Certificates**.

## 1. Requisitos

- Python **3.8+** (probado en 3.8 y 3.12; el código evita sintaxis posterior a
  3.8).
- `ruff` para el análisis estático.
- `pyinstaller` solo para compilar el ejecutable.
- Opcional: `build` para generar el wheel.

No hay dependencias de ejecución: el programa usa únicamente la biblioteca
estándar.

## 2. Entorno

```bash
git clone https://github.com/samueldedios/SplitPDF.git
cd SplitPDF
python -m pip install -e ".[dev]"      # ruff y pytest
```

Comprobaciones rápidas:

```bash
python pdf_split_certificates.py --version
python -m separador --help
```

## 3. Pruebas

| Comando | Qué cubre |
|---|---|
| `python -m unittest discover -s tests -p "test_*.py"` | API pública y servidor web (23 pruebas) |
| `python tests/run_tests.py` | Batería completa: nombres, detección, portabilidad y flujo de consola (727 comprobaciones) |
| `python tests/verificar_render.py` | Opcional en Windows: compara el render del PDF con WinRT |

Antes de abrir un *pull request*, las dos primeras deben pasar en verde.

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python tests/run_tests.py
```

## 4. Análisis estático

```bash
ruff check .
ruff check . --fix        # aplica las correcciones seguras
```

Configuración en `pyproject.toml`: objetivo Python 3.8, longitud de línea 100 y
reglas `E`, `F`, `W`, `I`, `B`, `UP`, con las excepciones documentadas (formato
`%`, variables de una letra en el motor PDF y `Optional[...]` por 3.8).

## 5. Estructura

```
pdf_split_certificates.py   punto de entrada para arrastrar y soltar
separador/
├── cli.py                  argumentos y consola
├── servicio.py             núcleo: separar_pdf()
├── deteccion.py            nombre del participante
├── nombres.py              nombre de archivo seguro y deduplicación
├── plataforma.py           diferencias por sistema
├── escritorio.py           ventana de aplicación
├── dialogos.py             diálogos nativos
├── web/                    interfaz local (HTTP + SSE) e idiomas/{es,en}.json
└── pdf/                    motor PDF propio
tests/                      pruebas y PDFs de ejemplo
docs/                       manual, arquitectura y esta guía
assets/                     icono, portada y datos de versión
```

Detalle en [arquitectura.md](arquitectura.md).

## 6. Compilar el ejecutable

```bash
python build.py
```

Genera en `dist/`:

| Sistema | Artefacto |
|---|---|
| Windows | `PDF-Split_Certificates.exe` (un archivo, sin Python) |
| macOS | binario `PDF Split Certificates` |
| Linux | binario `PDF Split Certificates` y `.tar.gz` |

PyInstaller **no compila para otros sistemas**: hay que ejecutarlo en cada uno
(o usar el flujo de GitHub Actions). El ejecutable incluye la interfaz web
(`--add-data`) y no necesita archivos externos.

La versión del binario sale de `separador/__version__`; los metadatos de Windows
salen de `assets/version_info.txt`.

## 7. Integración continua

`.github/workflows/build.yml` tiene tres trabajos:

| Trabajo | Cuándo | Qué hace |
|---|---|---|
| `calidad` | push a `main`, PR y manual | ruff + pruebas en Ubuntu (3.8, 3.12), Windows (3.8, 3.12) y macOS (3.12) |
| `compilar` | etiquetas `v*` y manual | PyInstaller en Windows, Linux y macOS (ARM64; la imagen Intel es opcional) |
| `paquete` | etiquetas `v*` y manual | `python -m build` del wheel y sdist |

## 8. Publicar una versión

1. Actualiza `__version__` en `separador/__init__.py` y `assets/version_info.txt`
   (los cuatro valores `filevers`/`prodvers`/`FileVersion`/`ProductVersion`).
2. Añade la entrada en `CHANGELOG.md`.
3. Ejecuta las pruebas y `ruff check .`.
4. Compila el ejecutable y compruébalo:

   ```powershell
   (Get-Item "dist\PDF-Split_Certificates.exe").VersionInfo.ProductVersion
   ```

5. Crea la etiqueta y súbela:

   ```bash
   git tag -a v3.2 -m "PDF Split Certificates 3.2"
   git push origin main --tags
   ```

6. Crea el *release* en GitHub con `v3.2`, adjunta
   `dist/PDF-Split_Certificates.exe` y pega las notas del changelog.

La etiqueta dispara `compilar` y `paquete`, que dejan los artefactos de cada
sistema como *artifacts* del workflow.

## 9. Versionado

SemVer (`MAYOR.MENOR.PARCHE`):

- **PARCHE**: correcciones compatibles.
- **MENOR**: funciones nuevas compatibles (y renombrados que conservan alias).
- **MAYOR**: cambios incompatibles en la API, la CLI o el formato de salida.

Los nombres de archivo generados son estables entre versiones. Una opción se
marca obsoleta durante al menos una versión MENOR antes de eliminarse.

## 10. Convenciones de código

- Comentarios y mensajes de usuario **en español**; identificadores en español,
  salvo los términos técnicos del formato PDF.
- Sin dependencias nuevas sin discutirlo antes en una incidencia.
- Errores como excepciones tipadas (`PDFError`, `PDFCifrado`, `ValueError`).
- El dominio no imprime ni abre ventanas: recibe `progreso` y `al_pagina`.
- Pruebas nuevas junto al cambio, en `tests/`.
