# Archivo histórico (2.0 – 3.1)

Copias **congeladas** de las versiones anteriores a la 3.2, guardadas para
consulta. No se mantienen ni se les aplican correcciones: el código vivo está en
la raíz del repositorio.

- Aquí se conserva **solo el código fuente** (sin `.exe` ni cachés), para que el
  repositorio siga siendo ligero y revisable.
- Cada versión tiene además **su propia release** con el paquete completo
  original (y su ejecutable), en
  [Releases → `v2.0` … `v3.1`](https://github.com/samueldedios/SplitPDF/releases):
  son paquetes congelados, con el SHA-256 en las notas de cada versión.

## Índice

| Versión | Fecha | Qué aportó | Código aquí | Paquete original | SHA-256 del ZIP |
|---|---|---|---|---|---|
| [**2.0**](https://github.com/samueldedios/SplitPDF/releases/tag/v2.0) | 2026-11-26 | Primer `.exe` portable, verificación de cada PDF, opciones `--paginas`, `--lista-envio`, `--sobrescribir`, `--separador`, `--sin-acentos`; nombres sin espacios ni guiones y detección muy mejorada | 3 archivos (monolítico) | 10,79 MB | `f2370429d577b3eb5b7cbe83f103b9595d4442096dd0d91441890925e92bd3de` |
| [**2.1**](https://github.com/samueldedios/SplitPDF/releases/tag/v2.1) | 2026-12-01 | macOS y Linux, lanzadores `.command`/`.sh`, `build.py`, CI en tres sistemas, `pyproject.toml`; límites por sistema y deduplicación NFC | 11 archivos | 10,82 MB | `10cfe5452d4e163d5652c79b8612e2469502f8f7ab2e595e28a9dcdabdac77a1` |
| [**2.2**](https://github.com/samueldedios/SplitPDF/releases/tag/v2.2) | 2026-12-01 | Paquete `separador/` por responsabilidades, API de biblioteca (`separar_pdf`), `PDFCifrado`, README/CHANGELOG, pruebas `unittest` y ruff | 35 archivos | 10,87 MB | `f986471cb4a0fad76c67c73bac9e849e0a613675d4cdacef6476c9f1deb9841a` |
| [**3.0**](https://github.com/samueldedios/SplitPDF/releases/tag/v3.0) | 2026-12-01 | Interfaz web local (HTTP + SSE) sin frameworks; se elimina tkinter y el `.exe` baja a ~8,4 MB; `--web`, `--puerto`, `--sin-navegador` | 42 archivos | 8,36 MB | `15035279c940661ad7dc7bb89fb670af3d1d6ace2f6ca88417923266cd56575c` |
| [**3.1**](https://github.com/samueldedios/SplitPDF/releases/tag/v3.1) | 2026-12-01 | Ventana de aplicación propia (motor web del sistema), diálogos nativos, guardado junto al PDF original y diseño de una sola pantalla | 44 archivos | 11,26 MB | `e0e06975f2a346f9bed5986fd687d34fd45d4ec5433c5c5cc2b3415bc9ac9513` |

La **1.0** (2026-11-25) solo consta en el [CHANGELOG](../CHANGELOG.md): no se
conservó un paquete completo de esa versión.

## Línea de tiempo

```
1.0  2026-11-25  primera versión (solo consola)
2.0  2026-11-26  .exe portable y verificación
2.1  2026-12-01  macOS/Linux, CI y pipx
2.2  2026-12-01  paquete separador/ y API de biblioteca
3.0  2026-12-01  interfaz web local
3.1  2026-12-01  ventana propia
--- archivo histórico hasta aquí ---
3.2  2026-12-01  «Split Certificates PDF», GPL-3.0 y documentación
3.3  2026-12-01  interfaz en español e inglés
3.4  2026-12-01  «PDF Split Certificates», icono nuevo y versión portable
3.5  2026-12-02  bienvenida, errores explicados y una sola ventana
3.6  2026-12-02  «Acerca de» con licencia, tecnología y autor
```

## Diferencias con el código actual

| Aspecto | 2.0 – 3.1 | Actual (3.6) |
|---|---|---|
| Nombre | «Separar certificados» | «PDF Split Certificates» |
| Ejecutable | `Separar certificados.exe` | `PDF-Split_Certificates.exe` |
| Comando | `separar-certificados` | `pdf-split-certificates` (alias antiguos) |
| Licencia | sin licencia | GPL-3.0-or-later |
| Idiomas | español | español e inglés |
| Distribución | `.exe` suelto | `.7z`/`.zip` portable + binarios por sistema |

## Cómo se preparó

1. Se verificó cada ZIP (contenido, `LEEME.txt` y `pyproject.toml`) y se calculó
   su SHA-256.
2. Se extrajo el contenido y se copió a `historico/vX.Y/` **sin** el ejecutable,
   `__pycache__` ni archivos temporales.
3. Los ZIP originales se adjuntaron a la versión `historico` sin modificarlos.

Para comprobar un paquete descargado:

```bash
sha256sum -c SHA256SUMS.txt
```
