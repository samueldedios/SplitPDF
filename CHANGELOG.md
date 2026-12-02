# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y
versionado [SemVer](https://semver.org/lang/es/).

## [4.0.1] - 2026-12-02

### Corregido

- **No había forma clara de volver a empezar** después de una ejecución: el PDF
  y la tabla de resultados seguían ahí y «Separar certificados» volvía a procesar
  el mismo archivo. Ahora aparece **«Nuevo PDF»** bajo el botón principal, que
  limpia la lista, los resultados y la barra, y vuelve a la pantalla de inicio.
- Al **quitar el PDF** con la X se limpian también los resultados, la barra y el
  estado (antes quedaban 6 filas y «Listo» colgando detrás de la pantalla de
  inicio).

## [4.0] - 2026-12-02

### Añadido

- **Pantalla de inicio** (solo mientras no hay archivos): titular, subtítulo, zona
  de arrastre grande con botón **Elegir PDF…** y tres tarjetas que explican el
  flujo. Al añadir un PDF se pasa a la pantalla de trabajo de siempre.
- **Indicador de pasos** en la cabecera (`1 Elegir PDF · 2 Revisar nombres ·
  3 Listo`) que avanza al añadir el PDF, al revisar y al terminar.
- **Manual rápido** en el pie, dentro de la ventana y sin conexión.
- «3 · Progreso y resultados»: progreso y tabla comparten tarjeta.

### Cambiado

- El distintivo de la cabecera dice **«100 % local»** en lugar de
  «Navegador · local».
- `.inicio` (sección) y la clase de estado del `body` ya no colisionan: el estado
  ahora es `vista-inicio` (el `body` heredaba el `max-width` de la sección).
- El pie queda siempre abajo aunque el contenido sea corto.

## [3.12] - 2026-12-02

### Añadido

- **Panel «Revisar nombres»**: antes de crear los archivos se muestran las
  páginas con el nombre detectado y su método; se puede corregir cualquiera y
  los archivos se generan con los nombres revisados. Activado por defecto
  (casilla en la tarjeta «Nombres»); con más de un PDF se procesa directamente.
- `POST /api/vista-previa`: nombres detectados sin escribir archivos.
- `Opciones(nombres_pagina={página: nombre})` en la API de biblioteca y
  `nombres` en `/api/procesar`.

### Pruebas

- Vista previa (6 páginas) y procesado con nombres revisados, en web y en la API.

## [3.11] - 2026-12-02

### Cambiado

- **Nueva imagen visual** basada en la propuesta de interfaz: tipografía **Inter**
  incluida en el programa (licencia OFL, 48 KB), paleta cálida `#faf9f5`, tarjetas
  de 18 px, botón principal sólido y zona de arrastre más amplia.
- El distintivo de la cabecera dice **«100 % local»**.

### Corregido

- **El tema claro/oscuro no se recordaba entre arranques**: se guardaba solo en
  `localStorage`, que va por puerto y el servidor usa uno aleatorio. Ahora se
  guarda también en las preferencias y se aplica al iniciar.
- **Las casillas se veían como un cuadro negro** en tema claro: faltaba
  `color-scheme` explícito por tema.

## [3.10] - 2026-12-02

### Añadido

- **Carpeta de salida configurable**: los PDF de archivos arrastrados o subidos
  se guardan en **`Documentos/PDF Split Certificates`** (antes `Descargas`, que
  quedaba junto al `.exe` si este estaba en Descargas). Desde la ventana se puede
  **Cambiar** la carpeta; la elección se guarda en las preferencias.
- `SPLITPDF_SALIDA` (o `SPLITPDF_DESCARGAS`) permite fijar la carpeta sin tocar
  la interfaz.

### Corregido

- El endpoint de preferencias truncaba los valores a 80 caracteres, así que una
  ruta larga se guardaba cortada; ahora admite hasta 4096.

## [3.9] - 2026-12-02

### Corregido (auditoría 2026-12-02)

- **El nombre se fusionaba con el cargo de la línea siguiente**: «CARLA MENDOZA
  VEGA» + «INGENIERA DE SISTEMAS» acababa como
  `Carla_Mendoza_Vega_Ingeniera_De_Sistemas.pdf`. La fusión de líneas ya no
  ocurre si la segunda contiene una profesión o un cargo (`PALABRAS_CARGO`).
- **Los campos de formulario se usaban sin mirar su nombre**: ahora se lee `/T`
  (incluida la cadena `/Parent`) y se eligen los campos de
  nombre/participante/alumno/apellido; se descartan curso, taller, correo, DNI,
  empresa, fecha, etc.

### Pruebas

- Nuevo `tests/test_deteccion.py`: fusión de nombres, no-fusión con cargos e
  instituciones, prioridad y descarte de campos de formulario.

## [3.8.2] - 2026-12-02

### Corregido (auditoría 2026-12-02)

- **`--paginas` con un rango enorme** (`1-100000000`) reservaba cientos de
  millones de enteros antes de validar. Ahora el rango se recorta a `[1, total]`
  antes de materializarlo.
- **xref en stream con `/Size` mayor que los datos** (PDF truncado) recorría
  millones de entradas y colgaba el proceso. Ahora se corta a las entradas que
  caben en el stream.
- **Token no ASCII**: `secrets.compare_digest` lanzaba `TypeError` y la petición
  se quedaba sin respuesta. Ahora responde `401`.
- **«Abrir carpeta»** informa del fallo (`500`, código `permisos`) en vez de
  responder siempre `200`.
- **JSON que no es un objeto** (`[]`, `{"opciones": "x"}`) devuelve `400` en
  lugar de romper el manejador.
- **`DELETE` con cuerpo** consume el cuerpo para no desincronizar el keep-alive.

### Pruebas

- Nuevo `tests/test_robustez.py` (rangos de páginas, plataforma, descargas) y
  tres pruebas web (token no ASCII, JSON no-objeto, DELETE con cuerpo).

## [3.8.1] - 2026-12-02

### Corregido

- **Los PDF soltados se guardaban en la carpeta temporal** (y se borraban al
  cerrar), porque el navegador no entrega la ruta original. Ahora se guardan en
  **Descargas/PDF Split Certificates/`<nombre>_separados`**, una carpeta visible
  y permanente, y «Abrir carpeta» funciona también con archivos arrastrados.
- El aviso de destino ya no muestra «Se guardará junto a cada PDF (0 carpetas de
  origen)»: cuando el archivo viene por arrastre indica la carpeta de descargas.

## [3.8] - 2026-12-02

### Añadido

- **Arrastrar y soltar en la ventana**: antes se ignoraba con un aviso; ahora
  los PDF se añaden soltándolos sobre la zona (se suben al servidor local y el
  resultado se descarga en ZIP; para guardar junto al original sigue estando
  «Elegir PDF»).
- **Popup de éxito al terminar**: ventana con **check verde**, número de PDF y
  páginas, tiempo, tamaño y carpeta, con botón para **abrir la carpeta** (modo
  ventana con rutas locales) o **descargar el ZIP**.

### Cambios

- El popup reutiliza el mismo diálogo accesible (se cierra con Cerrar, `Esc` o
  pulsando fuera).
- Nuevas claves de traducción en español, inglés y portugués.

## [3.7.1] - 2026-12-02

### Corregido

- **Error 501 al pulsar «Separar certificados» justo después de elegir el
  PDF** (y funcionaba al segundo intento). `/api/elegir` no leía el cuerpo de la
  petición, así que el `{}` que envía la interfaz quedaba en el socket; al
  reutilizar la conexión (keep-alive), el servidor interpretaba esos bytes como
  la siguiente petición y respondía `501 Unsupported method`.
  Ahora se consume el cuerpo y, además, toda respuesta de error cierra la
  conexión para no reutilizar un socket desincronizado.
- Se añaden manejadores `HEAD` y `OPTIONS` (antes el servidor base respondía 501).
- Prueba de regresión: `/api/elegir` seguido de `/api/version` en la misma
  conexión.

## [3.7] - 2026-12-02

### Añadido

- **Portugués**: la interfaz está ahora en español, inglés y portugués, con
  detección del idioma del sistema y selector en la cabecera. Nuevo catálogo
  `separador/web/idiomas/pt.json`, textos de error y novedades en portugués.
- **README en tres idiomas** (`README.md`, `README.en.md`, `README.pt.md`) con
  selector de idioma en la cabecera de cada uno.

### Cambios

- El idioma se recuerda por origen y se puede cambiar en caliente; los mensajes
  técnicos del servidor siguen en español.

## [3.6] - 2026-12-02

### Añadido

- **«Acerca de»** en el pie, en lugar del texto «Ventana propia · sin
  conexión». Muestra la versión, la **licencia** (GPL-3.0-or-later), **con qué
  funciona** (Python 3.8+, motor PDF propio, interfaz sin frameworks,
  PyInstaller y el motor web del sistema) y los **datos del autor**, en español
  e inglés.
- El diálogo se puede abrir directamente con `.../#acerca`.

## [3.5.1] - 2026-12-02

### Corregido

- **La ventana de bienvenida reaparecía en cada arranque**: la marca se
  guardaba en `localStorage`, que el navegador separa por origen (incluye el
  puerto), y el servidor usa un puerto aleatorio cada vez. Ahora la preferencia
  se guarda en disco, en la carpeta de datos del usuario
  (`%LOCALAPPDATA%\PDFSplitCertificates\preferencias.json` en Windows), y se
  sirve por `/api/preferencias`.
- La ventana se puede cerrar con el botón, con `Esc` o pulsando fuera de la
  tarjeta.

## [3.5] - 2026-12-02

### Añadido

- **Ventana de bienvenida** con la versión y la lista de cambios de esa
  versión. Aparece una vez por versión (se recuerda en el navegador) y puede
  reabrirse con el botón **Novedades** del pie.
- **Ventanas de error explicadas**: cada fallo común (PDF cifrado, PDF dañado,
  falta de permisos, archivo no encontrado, puerto ocupado, límite de tamaño,
  PDF sin texto) muestra **qué pasó** y **qué hacer**, con el detalle técnico
  plegado. El servidor añade un `codigo` a sus errores para que la interfaz
  elija el mensaje correcto.
- **Resumen final en ventana**: al terminar desde el ejecutable, el resumen se
  muestra en una ventana nativa (`MessageBox` en Windows, `osascript` en macOS,
  `zenity`/`kdialog` en Linux) en vez de dejar la consola abierta.

### Cambios

- **Una sola ventana**: al abrir la interfaz, el ejecutable oculta su consola;
  ya no queda una ventana negra detrás de la aplicación.
- El ejecutable ya no espera «Presione Enter para cerrar».
- Nuevo módulo `ventanas.py` (avisos nativos) y `errores.py` (causa y solución
  por tipo de error); las novedades viven en `novedades.py` y se sirven en
  `/api/novedades`.

## [3.4] - 2026-12-01

### Añadido

- **Icono nuevo** (`assets/pdf_split_certificates.svg`): se usa en el
  ejecutable (`.ico` multijauris), en el icono de macOS (`.icns`), como
  favicon de la interfaz (`favicon.svg` + `favicon.png`) y en la cabecera de la
  ventana.

### Cambios

- **El programa pasa a llamarse «PDF Split Certificates»** y el ejecutable
  **`PDF-Split_Certificates.exe`**. Cambian también los lanzadores
  (`PDF Split Certificates.bat` / `.command`), el script de entrada
  (`pdf_split_certificates.py`) y el comando instalado
  (`pdf-split-certificates`; se mantienen los alias `split-certificates-pdf` y
  `separar-certificados`).
- **Versión portable en carpeta**: `python build.py --carpeta` genera
  `dist/PDF-Split_Certificates/` y `dist/PDF-Split_Certificates-portable.zip`.
  Al no autoextraerse en `%TEMP%`, los antivirus heurísticos la marcan mucho
  menos que el ejecutable de un solo archivo. El CI la compila en Windows.
- La portada y la imagen social se regeneran con el nombre y el icono nuevos.

## [3.3] - 2026-12-01

### Añadido

- **Interfaz en español e inglés**: selector de idioma en la cabecera,
  detección del idioma del sistema (`navigator.languages`), preferencia
  recordada en `localStorage`, atributo `<html lang>` y plurales con
  `Intl.PluralRules`.
- Catálogos de traducción en `separador/web/idiomas/{es,en}.json` y ruta
  `/idiomas/<código>.json` en el servidor local.
- Guía [docs/idiomas.md](docs/idiomas.md) para añadir un idioma.
- Guía [docs/ejecutables.md](docs/ejecutables.md): compilar y publicar en
  Windows, macOS y Linux, firma de código y falsos positivos de antivirus.

### Cambios

- El ejecutable de Windows se llama **`PDF-Split_Certificates.exe`** (guiones
  bajos en lugar de espacios), igual que los artefactos de macOS y Linux.
- `build.py` incluye la carpeta `idiomas/` en el ejecutable y
  `pyproject.toml` la empaqueta en el wheel.

## [3.2] - 2026-12-01

### Cambios

- **El programa pasa a llamarse «PDF Split Certificates»** (antes «Separar
  certificados»), para coincidir con el repositorio. Afecta al nombre de la
  ventana, al título de la interfaz, al ejecutable y a los lanzadores.
- Archivos renombrados: `PDF Split Certificates.exe`, `Split Certificates
  PDF.bat`, `PDF Split Certificates.command`, `pdf-split-certificates.sh`,
  `pdf_split_certificates.py` y `assets/pdf_split_certificates.ico`.
- El comando instalado pasa a ser **`pdf-split-certificates`**. Se mantiene
  `separar-certificados` como alias de compatibilidad para los scripts
  existentes.
- Carpetas de trabajo y del perfil de la ventana renombradas
  (`pdf-split-certificates`, `PDFSplitCertificates`).

### Añadido

- **Licencia GPL-3.0-or-later** (`LICENSE`) y metadatos de licencia y autoría
  en `pyproject.toml`.
- **Portada e imagen social** del repositorio (`assets/portada.png`,
  `assets/portada-social.png`).
- **Documentación**: [docs/manual.md](docs/manual.md),
  [docs/arquitectura.md](docs/arquitectura.md),
  [docs/desarrollo.md](docs/desarrollo.md) y
  [CONTRIBUTING.md](CONTRIBUTING.md).
- Enlaces del proyecto (repositorio, incidencias, changelog y releases) en los
  metadatos del paquete.

### Corregido

- El texto de `build.py` tenía un carácter mal codificado.
- El flujo de CI usaba imágenes de macOS retiradas (`macos-13`, `macos-14`);
  ahora usa `macos-latest` y una imagen Intel marcada como opcional.

## [3.1] - 2026-12-01

### Añadido
- **Ventana de aplicación propia** (sin pestañas ni barra de direcciones) para
  Windows, macOS y Linux usando el motor web instalado (Edge, Chrome, Chromium
  o Brave) con perfil aislado y persistente; si no hay motor, navegador normal.
- **Diálogo nativo** para elegir PDF (PowerShell/WinForms en Windows,
  AppleScript en macOS, zenity/kdialog/tk en Linux) con rutas reales.
- **Guardado junto al PDF original**: `<nombre>_separados` en la carpeta de
  entrada, con opción "Sin subcarpeta" y botón "Abrir carpeta".
- Diseño de **una sola pantalla**: archivos, opciones, progreso y resultados
  visibles a la vez, con áreas internas desplazables.
- Parámetros `--navegador`, `--tamano`; el servidor se detiene al cerrar la
  ventana.

### Cambios
- `separar_pdf(..., al_pagina=...)` informa el avance página a página.
- La API admite `rutas` (archivos locales) además de subidas, con lista blanca.
- La interfaz usa rutas relativas de recursos para poder cargarse desde la
  ventana y desde el servidor.

## [3.0] - 2026-12-01

### Añadido
- **Interfaz gráfica común** para Windows, macOS y Linux: servidor HTTP local
  (`separador/web/servidor.py`) que sirve una página HTML/CSS/JS estándar y se
  abre en el navegador del sistema. Sin frameworks, sin CDN, sin instalación.
- Arrastrar y soltar varios PDF, opciones visuales, progreso en vivo por
  Server-Sent Events, descarga individual, ZIP y CSV de registro.
- Parámetros `--web`, `--puerto` y `--sin-navegador`. Sin argumentos se abre la
  interfaz; con rutas de PDF se procesa por consola como siempre.
- API `separar_pdf(..., al_pagina=...)` para barras de progreso de cualquier
  interfaz.
- Pruebas HTTP/SSE de la interfaz (`tests/test_web.py`).

### Cambios
- Se eliminó **tkinter**: ya no hace falta `python3-tk` en Linux y el `.exe`
  baja de 11,5 MB a 8,8 MB.
- El `.exe` incorpora los recursos web (`--add-data`) y no requiere archivos
  externos.
- La ventana de consola ya no se cierra sola: muestra la URL y espera Ctrl+C.

### Seguridad
- El servidor escucha solo en `127.0.0.1`, exige un token aleatorio por sesión
  (comparación en tiempo constante), valida la cabecera `Host` frente a
  *DNS rebinding*, limita el tamaño de subida (300 MB) y borra la carpeta de
  trabajo al cerrar. Las descargas usan índices internos, nunca rutas del
  cliente.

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
- `pyproject.toml`: punto de entrada `pdf-split-certificates`, versión dinámica y
  dependencias de desarrollo opcionales.
- Mismo comportamiento y mismos nombres de archivo que 2.1 (verificado byte a byte).

### Corregido
- `abrir_carpeta` no lanza error si el sistema no tiene `xdg-open`.

## [2.1] - 2026-12-01

### Añadido
- Soporte de **macOS y Linux** además de Windows.
- Lanzadores `PDF Split Certificates.command` (macOS) y `pdf-split-certificates.sh`.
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
