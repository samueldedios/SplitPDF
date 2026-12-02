# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y
versionado [SemVer](https://semver.org/lang/es/).

## [2.2] - 2026-12-01

### Añadido
- **API de biblioteca**: `separar_pdf()`, `Opciones`, `Resultado`, `verificar_pdf()`.
  El núcleo ya no imprime ni depende de argparse ni de la interfaz.
- `PDFCifrado` y jerarquía de errores para distinguir PDF protegido de PDF dañado.
- Estructura de paquete (`separador/`) con módulos por responsabilidad:
  `cli`, `servicio`, `deteccion`, `nombres`, `plataforma`, `pdf/*`.
- `README.md` con arquitectura, API, guía de desarrollo y política de versiones.
- Pruebas con `unittest` (`tests/test_api.py`), ruff como linter y `.github/workflows`
  con matriz de sistemas y versiones de Python.

### Cambios
- `tests/` reúne la batería completa (727 comprobaciones) y el validador independiente.
- `pyproject.toml`: punto de entrada `separar-certificados`, versión dinámica y
  dependencias de desarrollo opcionales.
- Mismo comportamiento y mismos nombres de archivo que 2.1 (verificado byte a byte).

### Corregido
- `abrir_carpeta` no lanza error si el sistema no tiene `xdg-open`.

## [2.1] - 2026-12-01

### Añadido
- Soporte de **macOS y Linux** además de Windows.
- Lanzadores `Separar certificados.command` (macOS) y `separar_certificados.sh`.
- `build.py` para compilar en el sistema actual y flujo de GitHub Actions para
  compilar en Windows, macOS (Intel/ARM) y Linux.
- `pyproject.toml` para instalar con `pipx`/`pip`.

### Cambios
- Largo del nombre: 255 **bytes** por componente en macOS/Linux y 260 caracteres
  de ruta en Windows.
- Deduplicación insensible a mayúsculas y a la forma Unicode (NFC/NFD), para que
  el resultado sea idéntico en los tres sistemas.
- La carpeta se abre con Explorador, Finder o `xdg-open` según el sistema.
- Consola en UTF-8 cuando el entorno usa locale C/POSIX.

## [2.0] - 2026-11-26

### Añadido
- Versión portable `.exe` (sin Python), icono y datos de versión.
- Verificación de cada PDF generado y avisos cuando algo no cuadra.
- Opciones `--paginas`, `--lista-envio` (CSV para el envío por correo),
  `--sobrescribir`, `--separador`, `--sin-acentos`, `--version`.

### Cambios
- Nombres de archivo sin espacios ni guiones (palabras unidas con `_`).
- Detección del nombre muy mejorada: más frases clave, texto más grande,
  descarte de instituciones/cargos/fechas, nombres partidos en dos renglones,
  campos de formulario y capas de texto invisibles.
- `.bat` robusto con UTF-8 y varios archivos arrastrados.

## [1.0] - 2026-11-25

### Añadido
- Primera versión: separa un PDF de certificados en un PDF por página,
  detectando el nombre con frases clave y permitiendo `--nombres`, `--patron`,
  `--linea`, `--vista-previa` y `--prefijo`.
