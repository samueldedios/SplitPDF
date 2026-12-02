# Evaluación de la propuesta de interfaz

Documento de análisis de `PDF Split Certificates — propuesta de interfaz.html`
(528 KB, creada el 2026-12-02 sobre la versión 3.8.2). No se ha implementado.

## 1. Qué es la propuesta

![Prototipo: paso 1 del asistente](capturas/propuesta-interfaz.png)

Un **prototipo estático autocontenido**: React 18 + framer-motion compilados y la
fuente Inter embebida (woff2), sin CDN en tiempo de ejecución. No llama a la API
del programa; es una maqueta navegable.

Diseño propuesto:

- **Asistente de 3 pasos** en la cabecera: `1 Elegir PDF → 2 Revisar nombres → 3 Listo`.
- Cabecera: logotipo, nombre, indicador de pasos, sello **«100 % local»**,
  selector de idioma y botón de tema.
- Pie: `Versión 3.8.2 · Novedades` a la izquierda y `Manual · Acerca de` a la derecha.
- **Paso 1**: titular grande («Un PDF por participante, en segundos»), subtítulo,
  zona de arrastre amplia con botón **Elegir PDF…**, y tres tarjetas explicativas
  del flujo (Elige el PDF · Revisa los nombres · Crea los archivos).
- **Paso 2 (nuevo)**: revisar y **corregir los nombres detectados** antes de crear
  los archivos.
- **Paso 3**: estado final («Listo»).
- Estilo: fondo claro `#faf9f5`, tarjetas blancas, primario índigo, tipografía
  Inter, esquinas muy redondeadas y bastante aire.

## 2. ¿Es factible con el código actual?

**Sí, salvo una pieza: el paso 2.** El resto es capa visual.

| Pieza | ¿Cabe en el código actual? | Trabajo |
|---|---|---|
| Cabecera con pasos, sello local, idioma y tema | Sí | HTML/CSS + estado en JS |
| Paso 1 (héroe, zona de arrastre, tarjetas) | Sí | HTML/CSS; el arrastre ya funciona |
| Pie (versión, novedades, manual, acerca de) | Sí | ya existen esos diálogos |
| **Paso 2 (revisar y editar nombres)** | **No tal cual: falta API** | endpoint de vista previa + generar con nombres |
| Estética (Inter, tarjetas, índigo) | Sí | fuente local (~48 KB) y CSS |
| React/framer-motion | **No recomendable** | rompe «sin dependencias» y el empaquetado |

El servidor ya sabe detectar sin escribir: `Opciones(vista_previa=True)` devuelve
las páginas y los nombres. Lo que falta es exponerlo y aceptar nombres
corregidos por el cliente.

### Cambios mínimos para el paso 2 (aditivos, sin romper nada)

1. `servicio.Opciones.nombres_lista: Optional[List[str]]`: nombres por página que
   tienen prioridad sobre la detección (hoy solo hay `nombres: Path` con un
   archivo). Afecta a `deteccion` en un punto.
2. `POST /api/vista-previa` → `[{pagina, nombre, metodo}]` sin escribir archivos ni
   registrar trabajo (o reutilizando `Trabajo` con estado `vista`).
3. `POST /api/procesar` acepta `nombres` (lista) y lo pasa a `Opciones`.

Nada de esto cambia la CLI, la API de biblioteca, la seguridad ni el formato de
salida. Los endpoints actuales siguen igual.

## 3. Qué cambia si se implementa

| Archivo | Cambio | Riesgo |
|---|---|---|
| `separador/web/index.html` | Reescritura (~170 → ~350 líneas): cabecera con pasos, héroe, tarjetas, paso 2 | Medio |
| `separador/web/app.css` | Reescritura del sistema visual (tokens, tarjetas, tipografía) | Medio |
| `separador/web/app.js` | Máquina de estados de 3 pasos; se conserva SSE, diálogos, preferencias, i18n | Medio-alto |
| `separador/web/idiomas/{es,en,pt}.json` | +40–50 claves nuevas (pasos, tarjetas, revisión) | Bajo |
| `separador/web/servidor.py` | `/api/vista-previa`, `nombres` en `/api/procesar` | Bajo |
| `separador/servicio.py`, `deteccion.py` | `nombres_lista` | Bajo |
| `assets/inter.woff2` + `build.py` | Fuente local en el `.exe` (si se adopta Inter) | Bajo |
| `tests/` | Pruebas de vista previa y de nombres editados; ajustar aserciones de HTML | Bajo |
| `docs/manual.md`, `README` | Nuevo flujo en 3 pasos | Bajo |

Lo que **no** se toca: token y validación de `Host`, límites de subida, SSE,
ZIP/CSV, preferencias, CLI, API `separar_pdf`, empaquetado y CI.

## 4. Riesgos y cosas a corregir del prototipo

- **React + framer-motion**: 130–200 KB extra y un paso de compilación JSX. El
  programa presume de «sin dependencias, sin frameworks, sin CDN». Adoptarlo
  obligaría a vendorizar React y a mantener un build de JS. **No se recomienda.**
- **Textos**: el prototipo está solo en español y con tipografía de 11–12 px en
  varios sitios; hay que traducir al inglés y portugués y revisar contraste y
  tamaño (accesibilidad).
- **Paso 2 sin definir del todo**: falta decidir qué se edita (nombre por página),
  qué pasa con páginas sin nombre y si se puede volver atrás sin perder cambios.
- **Ventana**: el diseño pide ~1200 px de ancho; hoy la ventana es 1160×800 y
  debe seguir funcionando a 900 px.
- **Tests**: los e2e de CLI no se ven afectados; los de web sí (marcado y textos).

## 5. Esfuerzo estimado (en la pila actual)

| Fase | Contenido | Estimación |
|---|---|---|
| A | Sistema visual (tokens, tipografía, tarjetas) + paso 1 | 2 sesiones |
| B | API de vista previa + nombres editados + pruebas | 2 sesiones |
| C | Paso 2 (tabla editable, validación, volver/continuar) | 2–3 sesiones |
| D | Paso 3, pulido, i18n (3 idiomas), docs y capturas | 2 sesiones |

## 6. Estado (2026-12-02)

- **3.11**: sistema visual (Inter, paleta, tarjetas) y correcciones de tema.
- **3.12**: panel «Revisar nombres» con vista previa y nombres editables.
- **4.0**: paridad visual A–F (pasos en la cabecera, pantalla de inicio, zona de
  arrastre grande con botón, tarjetas de pasos, progreso y resultados unidos y
  Manual en el pie).

Queda pendiente, si se quiere, el asistente de tres **pantallas** con navegación
(la versión actual resuelve los pasos en la misma ventana).

## 6. Recomendación

Adoptar el **diseño** (asistente de 3 pasos) pero **reimplementado en la pila
actual** (HTML/CSS/JS sin frameworks), en entregas pequeñas:

1. **3.11** — sistema visual y paso 1 (sin cambio de comportamiento).
2. **3.12** — vista previa y paso 2 con nombres editables (backend aditivo).
3. **4.0** — paso 3, textos en los tres idiomas y documentación.

Así se gana la mejora de experiencia sin tocar la seguridad, el empaquetado ni la
CLI, y cada entrega se puede probar y revertir por separado.
