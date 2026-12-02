# Arquitectura

Cómo está organizado el programa y por qué. Para el uso diario, consulta el
[manual](manual.md).

## 1. Principios

1. **Sin dependencias**: solo la biblioteca estándar de Python 3.8+.
2. **Un núcleo, tres interfaces**: la consola, la ventana propia y la API de
   biblioteca usan el mismo `separar_pdf()`.
3. **El dominio no hace E/S de interfaz**: no imprime, no abre ventanas, no
   parsea argumentos. El progreso se inyecta y los errores se propagan como
   excepciones.
4. **Verificación**: cada PDF generado se vuelve a leer y se compara (1 página,
   mismo texto). Si algo no cuadra, se avisa en lugar de fallar en silencio.
5. **Portabilidad**: nombres de archivo, límites y apertura de carpetas se
   resuelven por sistema en un único módulo (`plataforma.py`).

## 2. Capas y dependencias

```
pdf_split_certificates.py   ← punto de entrada para arrastrar y soltar
        │
      cli.py ──────────────► web/servidor.py ──► (HTML/CSS/JS)
        │                        │
        └──────► servicio.py ◄───┘
                     │
     ┌───────────────┼────────────────┬──────────────┬─────────────┐
 deteccion.py    nombres.py      plataforma.py   escritorio.py  dialogos.py
     │               │
     └──────► pdf/texto.py ◄── pdf/fuentes.py
                     │
              pdf/lector.py ──► pdf/lexico.py, pdf/filtros.py
                     │
              pdf/escritor.py
```

Las flechas indican «importa a». No hay ciclos: `cli` conoce a `servicio` y a
`web`; `web` conoce a `servicio`; `servicio` conoce a `deteccion`, `nombres`,
`plataforma` y `pdf`; `pdf/texto` conoce a `fuentes` y `lector`; `lector` conoce
a `lexico` y `filtros`. `escritorio` y `dialogos` solo los usa `cli`.

## 3. Módulos

| Módulo | Responsabilidad |
|---|---|
| `cli.py` | Argumentos, salida por consola, lanzamiento de la ventana/servidor, código de salida |
| `servicio.py` | `Opciones`, `Resultado`, `separar_pdf()`, `verificar_pdf()`: el flujo completo |
| `deteccion.py` | Decide el nombre del participante (frases clave, texto mayor, filtros) |
| `nombres.py` | Convierte texto en nombre de archivo seguro, portable y deduplicado |
| `texto_util.py` | Utilidades compartidas: tildes, palabras, partículas |
| `plataforma.py` | Límites por sistema, apertura de carpetas, UTF-8 en consola |
| `escritorio.py` | Lanza el motor web en modo aplicación (`--app`) con perfil propio |
| `dialogos.py` | Diálogos nativos de archivo/carpeta (PowerShell, AppleScript, zenity/kdialog/tk) |
| `web/servidor.py` | HTTP + SSE, trabajos, descargas, token, validación de `Host` |
| `web/index.html`, `app.css`, `app.js` | Interfaz de una sola pantalla, sin frameworks |

### Motor PDF (`separador/pdf/`)

| Módulo | Responsabilidad |
|---|---|
| `lexico.py` | Tokens, referencias indirectas, streams, diccionarios |
| `filtros.py` | Flate (zlib), LZW, RunLength y predictor PNG |
| `lector.py` | xref clásica y en stream, ObjStm, reconstrucción de archivos dañados |
| `escritor.py` | Serializa una página como PDF independiente con sus recursos |
| `fuentes.py` | Glifos, `ToUnicode`, anchos, fuentes simples y Type0 |
| `texto.py` | Operadores de contenido (`Tj`, `TJ`), reconstrucción de líneas, AcroForm |

## 4. Flujo de una ejecución

```
PDF de entrada
   │
   ├─ lector.abrir()            valida cabecera, xref, cifrado
   ├─ por cada página:
   │     ├─ texto.extraer()     glifos → líneas (incluye capas invisibles)
   │     ├─ deteccion.nombre()  frases clave → texto mayor → descarte
   │     ├─ nombres.limpiar()   seguro + portable + deduplicación
   │     ├─ escritor.escribir() una página como PDF independiente
   │     └─ verificar_pdf()     relee y compara texto (salvo --sin-verificar)
   └─ Resultado(registro, avisos)
```

La verificación es la razón por la que el programa es más lento que un simple
«cortar y pegar» de páginas: prefiere detectar un PDF mal formado antes que
entregar un certificado ilegible.

## 5. Interfaz web local

- `ThreadingHTTPServer` en `127.0.0.1` con puerto efímero (o `--puerto`).
- **Token de sesión** aleatorio en la URL; comparación en tiempo constante.
- Validación de `Host` contra *DNS rebinding*; no sirve rutas del cliente.
- Trabajos en memoria con carpeta temporal propia, borrada al cerrar.
- Progreso por **SSE** (`text/event-stream`): eventos de página y de fin.
- Descargas por índice interno; ZIP y CSV generados al vuelo.
- Límites: 50 PDF por lote y 300 MB por archivo.

El frontend es HTML semántico + CSS adaptable (tema claro/oscuro) + JavaScript
sin dependencias. La ventana propia es Chromium/Edge en modo `--app` con un
perfil aislado y persistente (recuerda tamaño y posición), de modo que no
comparte historial, sesiones ni extensiones con el navegador del usuario.

## 6. Decisiones y compromisos

| Decisión | Motivo | Coste asumido |
|---|---|---|
| Motor PDF propio | Cero dependencias, `.exe` pequeño, funciona sin red | Cobertura limitada a lo que necesitan los certificados |
| Una página por PDF de salida | Es el formato que esperan los destinatarios | No se conserva el documento completo |
| Nombres con `_` y sin espacios | Evita problemas en correo, ZIP y sistemas legados | No se puede pedir `Juan-Pérez.pdf` (solo `.` o `""`) |
| Guardar junto al original | El usuario no elige carpeta en el 90 % de los casos | Requiere permisos de escritura en esa carpeta |
| Ventana con motor del sistema | Tamaño y arranque mejores que empaquetar un motor | Depende de que exista Edge/Chrome/Chromium/Brave |
| Verificación de cada PDF | Evita entregar certificados corruptos | Más lento (`--sin-verificar` lo desactiva) |

## 7. Puntos de extensión

- **Otro formato de certificado**: añade una frase clave en
  `deteccion.FRASES_CLAVE` o usa `--patron`.
- **Otro criterio de nombre**: `nombres.limpiar_nombre_archivo` es el único
  punto que decide el texto final.
- **Otro filtro de PDF**: decodificador en `pdf/filtros.py` y enlace en
  `lector.decode_stream`.
- **Otra interfaz** (escritorio, web externa): usa `separar_pdf`; el patrón de
  la interfaz web es subir → opciones → SSE → descargar.

## 8. Errores

`PDFError` es la base; `PDFCifrado` indica PDF protegido. `ValueError` se usa
para opciones inválidas (por ejemplo, un separador no permitido). La consola
traduce cada caso a un mensaje y a un código de salida distinto de cero; la
interfaz web los muestra en el registro del trabajo.
