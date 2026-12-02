<p align="center">
  <img src="assets/portada.png" alt="Split Certificates PDF — un PDF por participante" width="100%">
</p>

<p align="center">
  <a href="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml"><img src="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/licencia-GPL--3.0-blue.svg" alt="GPL-3.0">
  <img src="https://img.shields.io/badge/python-3.8%2B-3776AB.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/plataforma-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Windows, macOS y Linux">
</p>

# Split Certificates PDF

Convierte un PDF con un certificado por página en **un PDF por participante**,
con el nombre de la persona en el archivo y sin espacios ni guiones.

```
Certificado - MARÍA DE LA CRUZ GÓMEZ.pdf   ->   María_de_la_Cruz_Gómez.pdf
```

- **Ventana de aplicación propia** en Windows, macOS y Linux: HTML/CSS/JS
  estándar dentro de una ventana sin pestañas (motor web del sistema), todo en
  una sola pantalla. Si no hay motor compatible, se abre en el navegador.
- **Guarda junto al PDF original**: por defecto crea `<nombre>_separados` en la
  misma carpeta del archivo de entrada.
- **Interfaz en español e inglés**, con detección del idioma del sistema y
  selector en la cabecera (el registro técnico se mantiene en español).
- **Sin dependencias**: solo la biblioteca estándar de Python (3.8+). El motor
  de lectura y escritura de PDF está implementado en el propio proyecto.
- También funciona como **programa de consola** y como **biblioteca**.
- Cada PDF generado se **verifica** volviéndolo a leer (1 página, mismo texto).

## Descargar

| Plataforma | Archivo | Requisitos |
|---|---|---|
| Windows (recomendado) | [`Split_Certificates_PDF.exe`](../../releases/latest) — portable, sin instalación | ninguno |
| macOS | `Split_Certificates_PDF-macos-arm64.zip` desde **Releases** | ninguno |
| Linux | `Split_Certificates_PDF-linux-x64.tar.gz` desde **Releases** | ninguno |
| Cualquiera con Python | `pipx install .` → comando `split-certificates-pdf` | Python 3.8+ |

> Los ejecutables se publican en **[Releases](../../releases)**, no dentro del
> árbol de Git, para que el repositorio se mantenga ligero y cada versión tenga
> su binario y sus notas asociados. Cada versión incluye un `SHA256SUMS.txt`
> para verificar la descarga.

## Inicio rápido

1. Descarga el ejecutable de la última versión y ábrelo (doble clic).
2. Pulsa **Elegir PDF…** y selecciona uno o varios PDF de certificados.
3. Pulsa **Separar certificados**. Al terminar, usa **Abrir carpeta**.

Por consola:

```bash
split-certificates-pdf certificados.pdf
split-certificates-pdf certificados.pdf --vista-previa --debug
split-certificates-pdf certificados.pdf --sin-acentos -o ./salida
split-certificates-pdf a.pdf b.pdf --lista-envio lista.csv
```

## Documentación

| Documento | Contenido |
|---|---|
| [docs/manual.md](docs/manual.md) | Manual de usuario completo: opciones, detección de nombres, límites y solución de problemas |
| [docs/arquitectura.md](docs/arquitectura.md) | Módulos, flujo de datos, motor PDF y decisiones de diseño |
| [docs/idiomas.md](docs/idiomas.md) | Cómo funciona la traducción y cómo añadir un idioma |
| [docs/ejecutables.md](docs/ejecutables.md) | Compilar y publicar en Windows, macOS y Linux; firma y antivirus |
| [docs/desarrollo.md](docs/desarrollo.md) | Entorno, pruebas, análisis estático, compilación y CI |
| [CHANGELOG.md](CHANGELOG.md) | Historial de versiones |
| [LEEME.txt](LEEME.txt) | Guía rápida que se distribuye junto al ejecutable |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Cómo proponer cambios y reportar fallos |

## Interfaz gráfica (ventana propia)

```bash
split-certificates-pdf                       # ventana propia (o navegador si no hay motor)
split-certificates-pdf --navegador           # forzar navegador
split-certificates-pdf --tamano 1280x800     # tamaño de la ventana
split-certificates-pdf --sin-navegador       # solo servidor, muestra la dirección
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

## Arquitectura (resumen)

```
split_certificates_pdf.py      punto de entrada (arrastrar y soltar)
separador/
├── cli.py                   argumentos, consola, lanzador de la interfaz web
├── servicio.py              núcleo: Opciones, Resultado, separar_pdf
├── deteccion.py             nombre del participante
├── nombres.py               nombre de archivo seguro/portable y deduplicación
├── escritorio.py            ventana de aplicación (motor web del sistema)
├── dialogos.py              diálogos nativos para elegir PDF y carpetas
├── web/                     interfaz gráfica local (sin dependencias)
└── pdf/                     motor PDF (solo biblioteca estándar)
```

Las dependencias van en una sola dirección: `cli → servicio → {deteccion,
nombres, plataforma, pdf.*}` y `cli → web → servicio`. Ningún módulo de dominio
imprime, abre ventanas ni parsea argumentos. El detalle está en
[docs/arquitectura.md](docs/arquitectura.md).

## Desarrollo

```bash
python -m pip install -e ".[dev]"     # ruff (lint) y pytest (opcional)
ruff check .                          # análisis estático
python -m unittest discover -s tests  # API + interfaz web
python tests/run_tests.py             # 727 comprobaciones (unitarias + e2e)
python build.py                       # compila el ejecutable del sistema actual
```

Ver [docs/desarrollo.md](docs/desarrollo.md) para el flujo completo y la matriz
de CI.

## Licencia

Este proyecto se distribuye bajo la **GNU General Public License v3.0 o
posterior** (GPL-3.0-or-later). Puedes usarlo, estudiarlo, modificarlo y
redistribuirlo siempre que las obras derivadas se distribuyan bajo la misma
licencia y se conserven los avisos de copyright.

Consulta el texto completo en [LICENSE](LICENSE).

```
Split Certificates PDF
Copyright (C) 2026 samueldedios

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.
```

## Créditos

Desarrollado por [@samueldedios](https://github.com/samueldedios). El motor PDF
es propio y no usa bibliotecas de terceros; la interfaz web no usa frameworks
ni CDN.
