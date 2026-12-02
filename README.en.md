<p align="center">
  <img src="assets/portada.png" alt="PDF Split Certificates — one PDF per participant" width="100%">
</p>

<p align="center">
  <a href="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml"><img src="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/license-GPL--3.0-blue.svg" alt="GPL-3.0">
  <img src="https://img.shields.io/badge/python-3.8%2B-3776AB.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Windows, macOS and Linux">
</p>

<p align="center">
  <a href="README.md">Español</a> ·
  <b>English</b> ·
  <a href="README.pt.md">Português</a>
</p>

# PDF Split Certificates

Turns a PDF with one certificate per page into **one PDF per participant**,
with the person's name in the file and no spaces or hyphens.

```
Certificado - MARÍA DE LA CRUZ GÓMEZ.pdf   ->   María_de_la_Cruz_Gómez.pdf
```

- **Its own application window** on Windows, macOS and Linux: standard
  HTML/CSS/JS inside a window without tabs (the system web engine), all on one
  screen. If no compatible engine exists, it opens in the browser.
- **Saves next to the original PDF**: by default it creates `<name>_separados`
  in the same folder as the input file.
- **Interface in Spanish, English and Portuguese**, detected from the system
  and switchable from the header (the technical log stays in Spanish).
- **Welcome screen and explained errors**: each new version shows its changes,
  and common failures (encrypted PDF, permissions, damaged file…) explain the
  cause and what to do.
- **No dependencies**: only the Python standard library (3.8+). The PDF engine
  is implemented in the project itself.
- It also works as a **command-line tool** and as a **library**.
- Every generated PDF is **verified** by reading it back (1 page, same text).

## What is it for?

Certificates for a course or event are usually designed from a single template
in Word, InDesign or another design tool, filling in the name from a database
(mail merge or data merge). The result is **one long PDF**, with one certificate
per page. But every participant needs **their own file, with their name**.

Doing it by hand —extracting page by page and renaming each file— is slow and
error-prone when there are dozens or hundreds of certificates. **PDF Split
Certificates** automates it: it reads the name printed on each page and saves
that page as a separate PDF with that name. Everything happens on your computer,
offline, with no AI and without uploading the files to any service.

## Download

| Platform | File | Requirements |
|---|---|---|
| Windows (recommended) | [`PDF-Split_Certificates-portable.zip`](../../releases/latest) — portable folder; it does not self-extract, so it **rarely triggers antivirus warnings** | none |
| Windows (single file) | `PDF-Split_Certificates.exe` — more convenient, but SmartScreen and some heuristic antivirus may ask for confirmation | none |
| macOS | `PDF-Split_Certificates-macos-arm64.zip` / `-macos-x64.zip` from **Releases** | none |
| Linux | `PDF-Split_Certificates-linux-x64.tar.gz` from **Releases** | none |
| Any system with Python | `pipx install .` → `pdf-split-certificates` command | Python 3.8+ |

> Executables are published in **[Releases](../../releases)**, not in the Git
> tree. Every version includes a `SHA256SUMS.txt` to verify the download.
>
> **Why the ZIP instead of the bare `.exe`**: single-file PyInstaller executables
> unpack themselves into `%TEMP%` on start; that behaviour is what heuristic
> antivirus (Kaspersky PDM, for example) flags as suspicious. The folder version
> does not self-extract. More in [docs/ejecutables.md](docs/ejecutables.md).

## How to use it

1. **Generate the certificates** from your template with the data merge and
   export them to a single PDF (one page per person).
2. **Open PDF Split Certificates** and press **Choose PDFs…**
3. **Press Split certificates.** The program detects the name on each page
   (phrases such as “Awarded to” or “This certifies that”, the largest text, or
   form fields) and creates one PDF per person.
4. **Press Open folder.** The files are saved next to the original, inside
   `<name>_separados`; for example, `María_de_la_Cruz_Gómez.pdf`.

If automatic detection misses, you can provide the ordered list of names, a
pattern, or the line where the name is. With `--vista-previa` you check the
names before creating the files.

From the command line:

```bash
pdf-split-certificates certificados.pdf
pdf-split-certificates certificados.pdf --vista-previa --debug
pdf-split-certificates certificados.pdf --sin-acentos -o ./out
pdf-split-certificates a.pdf b.pdf --lista-envio lista.csv
```

## Documentation

| Document | Content |
|---|---|
| [docs/manual.md](docs/manual.md) | Full user manual: options, name detection, limits and troubleshooting (Spanish) |
| [docs/arquitectura.md](docs/arquitectura.md) | Modules, data flow, PDF engine and design decisions (Spanish) |
| [docs/idiomas.md](docs/idiomas.md) | How translations work and how to add a language (Spanish) |
| [docs/ejecutables.md](docs/ejecutables.md) | Building and publishing for Windows, macOS and Linux; signing and antivirus (Spanish) |
| [docs/desarrollo.md](docs/desarrollo.md) | Environment, tests, lint, build and CI (Spanish) |
| [CHANGELOG.md](CHANGELOG.md) | Version history |
| [historico/](historico/README.md) | Frozen source of versions 2.0 – 3.1 (original package in each version's release) |
| [LEEME.txt](LEEME.txt) | One-page guide shipped next to the executable (Spanish) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to propose changes and report bugs (Spanish) |

## Graphical interface (own window)

```bash
pdf-split-certificates                       # own window (or browser if no engine)
pdf-split-certificates --navegador           # force the browser
pdf-split-certificates --tamano 1280x800     # window size
pdf-split-certificates --sin-navegador       # server only, prints the address
```

- **Native dialog** to pick several PDFs (real paths, Windows/macOS/Linux).
- If you drag PDFs into the browser, they are uploaded and downloaded as ZIP.
- Options: separator, letter case, prefix/suffix, pages, no accents,
  verification and advanced detection (regex or line number).
- **Live progress** (Server-Sent Events) and a log of what happens.
- Individual download, **ZIP** (browser mode), **CSV** log and an
  **Open folder** button for the files already saved next to the original.

Security: it listens only on `127.0.0.1`, requires a **random token** per session
(carried in the URL that opens), validates the `Host` header against *DNS
rebinding*, never serves files outside the working folder and deletes it on
close. It does not go online or load external resources (it works offline).

### How the name is chosen

1. `--nombres lista.txt` (one name per page).
2. `--patron "regex"` (group 1).
3. `--linea N`.
4. Automatic: key phrases (“Awarded to”, “This certifies that”…), the largest
   text on the page, discarding roles/institutions/dates and honorifics
   (Rev., Pr., Ps., Dr., Ing.…); it reads form fields and invisible text layers.

## Library API

```python
from separador import Opciones, separar_pdf

result = separar_pdf(
    "certificados.pdf",
    Opciones(salida="salida/", sin_acentos=True, mayusculas="titulo"),
    progreso=None,                          # None = silent
    al_pagina=lambda n, total, archivo: print(n, total, archivo),
)
print(result.paginas, result.sin_nombre)
for pagina, nombre, archivo, metodo in result.registro:
    print(archivo)
```

`separar_pdf` prints nothing when `progreso=None`, opens no windows and does not
depend on argparse. Invalid options raise `ValueError`; an unreadable PDF raises
`PDFError` (and `PDFCifrado` if it is protected).

## Architecture (summary)

```
pdf_split_certificates.py      entry point (drag and drop)
separador/
├── cli.py                   arguments, console, web interface launcher
├── servicio.py              core: Opciones, Resultado, separar_pdf
├── deteccion.py             participant name
├── nombres.py               safe/portable file name and deduplication
├── escritorio.py            application window (system web engine)
├── dialogos.py              native dialogs to pick PDFs and folders
├── web/                     local graphical interface (no dependencies)
└── pdf/                     PDF engine (standard library only)
```

Dependencies flow one way: `cli → servicio → {deteccion, nombres, plataforma,
pdf.*}` and `cli → web → servicio`. No domain module prints, opens windows or
parses arguments. Details in [docs/arquitectura.md](docs/arquitectura.md).

## Development

```bash
python -m pip install -e ".[dev]"     # ruff (lint) and pytest (optional)
ruff check .                          # static analysis
python -m unittest discover -s tests  # API + web interface
python tests/run_tests.py             # 727 checks (unit + e2e)
python build.py                       # build the executable for this system
```

See [docs/desarrollo.md](docs/desarrollo.md) for the full flow and the CI matrix.

## License

This project is distributed under the **GNU General Public License v3.0 or
later** (GPL-3.0-or-later). You may use, study, modify and redistribute it as
long as derivative works are distributed under the same license and the
copyright notices are kept.

See the full text in [LICENSE](LICENSE).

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

## Credits

Developed by [@samueldedios](https://github.com/samueldedios). The PDF engine
is our own and uses no third-party libraries; the web interface uses no
frameworks or CDN.
