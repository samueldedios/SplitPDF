<p align="center">
  <img src="assets/portada.png" alt="PDF Split Certificates — un PDF por participante" width="100%">
</p>

<p align="center">
  <a href="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml"><img src="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/licencia-GPL--3.0-blue.svg" alt="GPL-3.0">
  <img src="https://img.shields.io/badge/python-3.8%2B-3776AB.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/plataforma-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Windows, macOS y Linux">
</p>

<p align="center">
  <b>Español</b> ·
  <a href="README.en.md">English</a> ·
  <a href="README.pt.md">Português</a>
</p>

# PDF Split Certificates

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
- **Interfaz en español, inglés y portugués**, con detección del idioma del
  sistema y selector en la cabecera (el registro técnico se mantiene en español).
- **Bienvenida y errores explicados**: al estrenar versión aparece una ventana
  con las novedades, y los fallos comunes (PDF cifrado, sin permisos, archivo
  dañado…) muestran la causa y qué hacer.
- **Sin dependencias**: solo la biblioteca estándar de Python (3.8+). El motor
  de lectura y escritura de PDF está implementado en el propio proyecto.
- También funciona como **programa de consola** y como **biblioteca**.
- Cada PDF generado se **verifica** volviéndolo a leer (1 página, mismo texto).

## ¿Para qué sirve?

Para emitir los certificados de un curso o evento se suele diseñar una sola
plantilla en Word, InDesign u otro programa de diseño, y llenar el nombre desde
una base de datos (combinación de correspondencia o combinación de datos). El
resultado es **un solo PDF largo**, con un certificado por página. Pero cada
participante necesita **su propio archivo, con su nombre**.

Hacerlo a mano —extraer página por página y renombrar cada archivo— es lento y
propenso a errores cuando hay decenas o cientos de certificados.
**PDF Split Certificates** lo automatiza: lee el nombre impreso en cada página y
guarda esa página como un PDF independiente con ese nombre. Todo ocurre en tu
computadora, sin conexión, sin IA y sin subir los archivos a ningún servicio.

## Descargar

| Plataforma | Archivo | Requisitos |
|---|---|---|
| Windows (recomendado) | [`PDF-Split_Certificates-portable.zip`](../../releases/latest) — carpeta portable; no se autoextrae, así que **casi no dispara avisos de antivirus** | ninguno |
| Windows (un solo archivo) | `PDF-Split_Certificates.exe` — más cómodo, pero SmartScreen y algunos antivirus heurísticos pueden pedir confirmación | ninguno |
| macOS | `PDF-Split_Certificates-macos-arm64.zip` / `-macos-x64.zip` desde **Releases** | ninguno |
| Linux | `PDF-Split_Certificates-linux-x64.tar.gz` desde **Releases** | ninguno |
| Cualquiera con Python | `pipx install .` → comando `pdf-split-certificates` | Python 3.8+ |

> Los ejecutables se publican en **[Releases](../../releases)**, no dentro del
> árbol de Git. Cada versión incluye un `SHA256SUMS.txt` para verificar la
> descarga.
>
> **Por qué el ZIP y no el `.exe` suelto**: los ejecutables de un solo archivo de
> PyInstaller se descomprimen en `%TEMP%` al arrancar; ese comportamiento es el
> que los antivirus heurísticos (Kaspersky PDM, por ejemplo) marcan como
> sospechoso. La versión en carpeta no se autoextrae. Más detalles en
> [docs/ejecutables.md](docs/ejecutables.md).

## Cómo se usa

1. **Genera los certificados** desde tu plantilla con la combinación de datos y
   expórtalos a un solo PDF (una página por persona).
2. **Abre PDF Split Certificates** y pulsa **Elegir PDF…**
3. **Pulsa Separar certificados.** El programa detecta el nombre en cada página
   (frases como «Otorgado a» o «Certifica que», el texto más destacado o los
   campos de formulario) y crea un PDF por persona.
4. **Pulsa Abrir carpeta.** Los archivos quedan junto al original, en
   `<nombre>_separados`; por ejemplo, `María_de_la_Cruz_Gómez.pdf`.

Si la detección automática no acierta, puedes indicar la lista de nombres en
orden, un patrón o la línea donde está el nombre. Con `--vista-previa` revisas
los nombres antes de crear los archivos.

Por consola:

```bash
pdf-split-certificates certificados.pdf
pdf-split-certificates certificados.pdf --vista-previa --debug
pdf-split-certificates certificados.pdf --sin-acentos -o ./salida
pdf-split-certificates a.pdf b.pdf --lista-envio lista.csv
```

## Documentación

| Documento | Contenido |
|---|---|
| [docs/manual.md](docs/manual.md) | Manual de usuario completo: opciones, detección de nombres, límites y solución de problemas |
| [docs/arquitectura.md](docs/arquitectura.md) | Módulos, flujo de datos, motor PDF y decisiones de diseño |
| [docs/idiomas.md](docs/idiomas.md) | Cómo funciona la traducción y cómo añadir un idioma |
| [docs/ejecutables.md](docs/ejecutables.md) | Compilar y publicar en Windows, macOS y Linux; firma y antivirus |
| [docs/desarrollo.md](docs/desarrollo.md) | Entorno, pruebas, análisis estático, compilación y CI |
| [docs/auditoria.md](docs/auditoria.md) | Auditoría independiente del código: hallazgos, severidad y plan (español) |
| [docs/propuesta-interfaz.md](docs/propuesta-interfaz.md) | Evaluación del prototipo de interfaz en 3 pasos: viabilidad, cambios y esfuerzo (español) |
| [historico/](historico/README.md) | Código congelado de las versiones 2.0 – 3.1 (paquete original en la release de cada versión) |
| [LEEME.txt](LEEME.txt) | Guía rápida que se distribuye junto al ejecutable |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Cómo proponer cambios y reportar fallos |

## Interfaz gráfica (ventana propia)

```bash
pdf-split-certificates                       # ventana propia (o navegador si no hay motor)
pdf-split-certificates --navegador           # forzar navegador
pdf-split-certificates --tamano 1280x800     # tamaño de la ventana
pdf-split-certificates --sin-navegador       # solo servidor, muestra la dirección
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
pdf_split_certificates.py      punto de entrada (arrastrar y soltar)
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
PDF Split Certificates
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
ni CDN. La tipografía **Inter** se incluye con licencia SIL OFL 1.1
([texto de la licencia](separador/web/inter-OFL.txt)).
