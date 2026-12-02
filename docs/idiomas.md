# Idiomas

La interfaz gráfica está disponible en **español**, **inglés** y **portugués**.
El idioma se elige solo (según el idioma del sistema) y puede cambiarse en
cualquier momento desde el selector de la cabecera.

## 1. Cómo funciona

```
separador/web/idiomas/
├── es.json    catálogo completo en español (idioma de referencia)
├── en.json    catálogo completo en inglés
└── pt.json    catálogo completo en portugués
```

- `app.js` carga `idiomas/<código>.json` al arrancar (petición `GET` a
  `/idiomas/<código>.json`, servida por `web/servidor.py`).
- El HTML no lleva texto traducible incrustado: cada elemento declara
  `data-i18n="clave"`, y `aplicarIdioma()` escribe el texto del catálogo.
- Los textos dinámicos (progreso, resultados, avisos) se generan con
  `t("clave", {parametros})`.
- Los plurales usan `Intl.PluralRules` (`estado.listo_uno` /
  `estado.listo_otros`), no concatenaciones del tipo «PDF(s)».
- El idioma elegido se guarda en `localStorage` (`idioma`) y se refleja en
  `<html lang="…">` (lectores de pantalla y corrector ortográfico).

## 2. Orden de selección

1. `localStorage.idioma`, si es un idioma soportado.
2. `navigator.languages` (preferencias del sistema), tomando el código base
   (`en-US` → `en`).
3. Español.

Si el catálogo no se puede cargar (por ejemplo, un servidor antiguo), la
interfaz mantiene el texto original del HTML y sigue funcionando.

## 3. Añadir un idioma

1. Copia `separador/web/idiomas/es.json` a `<código>.json` (por ejemplo
   `fr.json`) y traduce los valores. **No cambies las claves.**
2. Añade el código a `IDIOMAS` en `separador/web/servidor.py` y en
   `separador/web/app.js`.
3. Añade la opción al selector de `separador/web/index.html`:

   ```html
   <option value="pt">Português</option>
   ```

4. Añade el archivo a la lista de recursos del ejecutable en `build.py`
   (`idiomas` ya se copia como carpeta completa, no hace falta tocarlo) y
   comprueba que `pyproject.toml` incluye `idiomas/*.json` en
   `[tool.setuptools.package-data]`.
5. Ejecuta las pruebas: `test_catalogos_completos` falla si las claves de dos
   catálogos no coinciden.

## 4. Reglas de traducción

- No traduzcas el nombre del programa: **PDF Split Certificates**.
- Mantén las mayúsculas de los nombres de archivo generados y los valores
  técnicos (`_`, `.`, `auto`, `titulo`, `regex`).
- Conserva los marcadores `{nombre}`, `{n}`, `{carpeta}`… exactamente igual.
- Usa frases cortas: los botones y etiquetas se miden en una sola línea.
- En inglés, evita el «PDFs» en contextos donde quepa «documents».

## 5. Qué queda fuera (por ahora)

- Los mensajes del **registro técnico** (progreso página a página, avisos de
  `servicio.py`) se generan en el servidor y se muestran en español.
- La ayuda de la **línea de comandos** está en español.

Ampliarlo requiere enviar el idioma en cada petición (`Accept-Language` o un
campo `idioma`) y traducir los mensajes en `servidor.py` y `servicio.py`.
