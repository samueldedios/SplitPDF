# Auditoría de código (2026-12-02)

Auditoría independiente del proyecto, hecha **en solo lectura** por tres
revisores con contexto limpio (servidor/web, motor PDF y dominio, integración y
empaquetado) y verificada después por el responsable del proyecto leyendo el
código y con pruebas puntuales.

- Alcance: todo el código de `separador/`, `tests/`, `build.py` y el flujo de CI.
- Método: lectura línea a línea + comprobaciones puntuales en memoria.
- Estado: **sin hallazgos críticos**. Lo grave son fallos de robustez y dos
  heurísticas de detección que pueden producir nombres incorrectos.

## Resumen

| Severidad | Hallazgos confirmados |
|---|---|
| Crítica | 0 |
| Alta | 6 |
| Media | 8 |
| Baja | 8 |

Lo que está bien y conviene no tocar: no hay *path traversal*, no hay XSS (todo
sale por `textContent`), el servidor exige token y valida `Host`, el CSV se
escapa con `csv.writer`, los nombres de archivo neutralizan reservados de
Windows y hay deduplicación NFC/casefold, y el escritor PDF conserva recursos,
`MediaBox`, `CropBox` y `Rotate`.

## Hallazgos de severidad alta

### A1 · La detección une el nombre con el cargo de la línea siguiente
`separador/deteccion.py:83-91`

`_unir_lineas_nombre` concatena dos líneas consecutivas si tienen tamaño
parecido, solo letras y separación vertical normal, sin comprobar si la primera
ya es un nombre completo ni si la segunda es un cargo. Ejemplo: «CARLA MENDOZA
VEGA» + «INGENIERA DE SISTEMAS» → `Carla_Mendoza_Vega_Ingeniera_De_Sistemas.pdf`.

**Arreglo**: no fusionar si la primera línea ya tiene ≥2 palabras y parece
nombre; rechazar la segunda si contiene cargos/profesiones.

### A2 · Los campos de formulario se usan sin mirar su nombre (`/T`)
`separador/deteccion.py:151-155`, `separador/pdf/texto.py:211-227`

Se toma el primer `/V` que «parezca nombre», sin saber qué campo es. Un campo
«Curso» puede ganar al campo «Nombre».

**Arreglo**: leer `/T` (y la cadena `/Parent`) y priorizar
nombre/participante/alumno/apellido; descartar curso, taller, DNI o correo.

### A3 · Un fallo al escribir una página deja el lote a medias
`separador/servicio.py:272-292`, `separador/pdf/escritor.py:115`

No hay `try/finally` por página y se escribe directamente en el nombre
definitivo: un disco lleno o un archivo bloqueado deja PDFs truncados, sin
`_registro.csv`, y al reintentar el programa cree que ya existen y genera
`Nombre(2).pdf`.

**Arreglo**: escribir a `.tmp` + `os.replace`, aislar cada página y registrar los
fallos.

### A4 · En macOS los avisos nativos no se muestran nunca
`separador/ventanas.py:43-51`

`display dialog ... with icon informational|warning|critical` no es AppleScript
válido (los valores son `stop`, `note`, `caution` o un archivo). `osascript`
falla, pero `check=False` y `stderr` a `DEVNULL` lo silencian y no se cae al
`print` de reserva.

**Arreglo**: usar `with icon stop|caution|note` o `display alert ... as
critical`, y comprobar el código de salida.

### A5 · La segunda instancia deja un servidor huérfano
`separador/escritorio.py:137-147`, `separador/cli.py:216-218`

Chromium reenvía la orden a la instancia ya abierta y sale con 0; la app
devuelve `(True, None)` y no arranca el vigilante que cierra el servidor. Se
acumulan procesos invisibles y la carpeta temporal no se borra.

**Arreglo**: vigilar también cuando `proceso is None` (por ejemplo, cerrar si no
hay consultas durante N segundos) y cerrar por `beforeunload`/`sendBeacon`.

### A6 · Se oculta la consola aunque no se haya abierto nada
`separador/cli.py:205-215`

`webbrowser.open` devuelve `False` sin lanzar cuando no hay navegador; el
mensaje se imprime igual y luego se oculta la consola aunque `modo` no sea
`ventana`. El usuario se queda sin ventana, sin mensaje y con un proceso vivo.

**Arreglo**: comprobar el retorno de `webbrowser.open` y `modo`; si no hay
ventana usable, no ocultar la consola y mostrar la URL o un error.

## Hallazgos de severidad media

| # | Hallazgo | Archivo | Arreglo |
|---|---|---|---|
| M1 ✅ | `--paginas 1-100000000` materializa el rango antes de filtrar (RAM/CPU) | `servicio.py:107-109` | **Corregido en 3.8.2**: se acota a `[1, total]` antes de `update` |
| M2 ✅ | Un xref stream con `/Size` enorme y datos cortos recorre millones de entradas | `pdf/lector.py:93-99` | **Corregido en 3.8.2**: se limita a `len(data)//rl` |
| M3 ✅ | `compare_digest` con token no ASCII lanza `TypeError` y la petición queda sin respuesta | `web/servidor.py:396` | **Corregido en 3.8.2**: token no ASCII → 401 |
| M4 ✅ | «Abrir carpeta» falla en silencio y la API responde 200 | `plataforma.py:27-35`, `web/servidor.py:602` | **Corregido en 3.8.2**: devuelve `bool` y la API responde 500 |
| M5 | El resumen y los avisos nativos son solo en español; `pt` no se detecta | `cli.py:104-114`, `ventanas.py:174` | Traducir plantillas y añadir `pt` a la detección |
| M6 | Cancelar en zenity encadena kdialog y tkinter | `dialogos.py:145-156` | Distinguir cancelación de fallo y devolver `None` |
| M7 | Type0 sin `/ToUnicode`: el texto sale vacío y todo queda `pagina_NNN` | `pdf/fuentes.py:127-130` | Respaldo por `cmap`/`CIDToGIDMap` o aviso explícito |
| M8 | El SSE puede cerrar antes de enviar `fin`/`error` (carrera) | `web/servidor.py:354-669` | Publicar el evento final antes del estado terminal |

## Hallazgos de severidad baja

- **B1** `preferencias.actualizar` no bloquea entre procesos: dos instancias
  pueden pisarse claves (`preferencias.py:61`).
- **B2** El token viaja en la URL, se imprime en consola y va en `--app=`
  (`servidor.py:179`); para un uso local es aceptable, pero conviene canjearlo
  por una cookie de sesión.
- **B3** En POSIX la carpeta temporal es compartida y las salas huérfanas no se
  limpian al arrancar (`servidor.py:50`). Usar `mkdtemp` (0700) y limpiar.
- **B4** Sin `timeout` de E/S: un cliente que anuncia `Content-Length` y no
  envía el cuerpo retiene un hilo (`servidor.py:437`).
- **B5** Claves huérfanas (`pie.*`, `aviso.arrastra_escritorio`, `tema.cambiar`)
  y códigos `error.puerto`/`error.idioma` sin texto en los catálogos.
- **B6** Sin pruebas de `cli.py`, `escritorio.py`, `ventanas.py` ni `dialogos.py`.
- **B7** Un JSON válido que no sea objeto (`[]`) rompe el manejador con
  `AttributeError` en vez de 400 (`servidor.py:591`). *Corregido en 3.8.2: responde 400.*
- **B8 ✅** `do_DELETE` no consume el cuerpo: un DELETE con cuerpo desincroniza el
  keep-alive (la 3.7.1 corrigió el caso de `/api/elegir`). *Corregido en 3.8.2.*

## Falsos positivos descartados

- **El ZIP de macOS pierde el permiso de ejecución**: no reproducido. Los ZIP de
  artefactos del CI conservan `0o755` (comprobado con `zipfile`), y los publicados
  en las releases son esos mismos ZIP.
- **Path traversal, XSS, CSRF, inyección de comandos**: revisados y sin
  hallazgos explotables.

## Plan propuesto

1. **3.8.2 (robustez)** ✅ *publicada*: M1, M2, M3, M4, B7, B8.
2. **3.9 (calidad de detección)**: A1, A2, M7, con PDFs de muestra y pruebas.
3. **3.9.1 (escritorio)**: A4, A5, A6, M5, M6.
4. **Continuo**: B1-B6.
