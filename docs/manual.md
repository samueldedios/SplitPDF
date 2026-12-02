# Manual de usuario

Guía completa de **PDF Split Certificates 3.6**. Para la versión de una página,
consulta [LEEME.txt](../LEEME.txt).

## 1. Qué hace

Para emitir los certificados de un curso o evento se diseña una plantilla y se
rellena el nombre desde una base de datos (combinación de correspondencia); el
resultado es **un solo PDF largo, con un certificado por página**. Cada
participante necesita **su propio archivo, con su nombre**, y hacerlo a mano es
lento y propenso a errores.

El programa lo automatiza: toma ese PDF y genera **un PDF por persona**,
nombrando cada archivo con el nombre del participante. Por defecto los guarda
**en la misma carpeta del PDF original**. Todo ocurre en tu computadora, sin
conexión, sin IA y sin subir los archivos a ningún servicio.

```
Certificado - MARÍA DE LA CRUZ GÓMEZ.pdf   ->   María_de_la_Cruz_Gómez.pdf
```

## 2. Requisitos

| Forma de uso | Requisito |
|---|---|
| Ejecutable de Windows | Nada (no instala, no requiere administrador) |
| `PDF Split Certificates.command` (macOS) | Python 3 |
| `pdf-split-certificates.sh` (Linux) | Python 3 |
| `python -m separador` | Python 3.8 o superior |
| Ventana propia | Edge, Chrome, Chromium o Brave (en Windows, Edge ya viene) |

Si no hay motor web compatible, la aplicación abre el navegador normal y
funciona igual.

## 3. Formas de uso

1. **Ventana propia (recomendada).** Doble clic en el ejecutable o lanzador.
2. **Arrastrar y soltar.** Arrastra el PDF sobre el `.exe`, `.bat`, `.command`
   o `.sh` y se procesa en la consola.
3. **Consola.** `PDF-Split_Certificates.exe certificados.pdf`
   (o `python -m separador certificados.pdf`).
4. **Instalado.** `pipx install .` y luego el comando `pdf-split-certificates`.

> **Versión en carpeta (recomendada en Windows).** Si el antivirus se queja del
> archivo único, descarga `PDF-Split_Certificates-portable.zip`, descomprímelo y
> ejecuta el `.exe` que hay dentro. No se autoextrae en `%TEMP%`, que es lo que
> dispara los avisos heurísticos.

## 4. La ventana (inicio y pantalla de trabajo)

1. Abre el programa **sin argumentos**. Verás la pantalla de inicio con los tres
   pasos (`1 Elegir PDF · 2 Revisar nombres · 3 Listo`) y, en el pie, **Manual**.
2. Arrastra el PDF sobre la zona o pulsa **Elegir PDF…**: se abre el diálogo del
   sistema y puedes seleccionar
   uno o varios archivos. Cada uno muestra su carpeta de origen.
   - Por defecto se guarda en `<nombre_del_pdf>_separados`, junto al original.
   - Marca **Sin subcarpeta** para dejar los PDF sueltos al lado del original.
   - Ajusta separador, mayúsculas, prefijo, sufijo, páginas, sin tildes y
     verificación. En **Detección avanzada** puedes indicar una expresión
     regular o el número de línea del nombre.
3. Con **Revisar nombres** marcado (por defecto, solo con un PDF), al pulsar
   **Separar certificados** se abre el panel de revisión: una fila por página con
   el nombre detectado y el método. Corrige lo que quieras y pulsa **Crear
   archivos**; si algo está bien, no toques nada. Desmarca la casilla para
   procesar directamente (con varios PDF se procesa siempre directo).

   ![Panel de revisión](capturas/revision-nombres.png)

4. Durante el proceso ves el progreso página por página, la tabla de resultados
   con **Descargar** por archivo, el botón **Abrir carpeta** y **CSV** con el
   registro.

Al cerrar la ventana se cierra también el programa (el servidor se detiene).

### Parámetros de la ventana

```bash
pdf-split-certificates                       # ventana propia
pdf-split-certificates --navegador           # abrir en el navegador
pdf-split-certificates --tamano 1280x800     # tamaño de la ventana
pdf-split-certificates --sin-navegador       # solo servidor; muestra la dirección
pdf-split-certificates --puerto 8765         # puerto fijo
```

## 5. Uso por consola

```bash
pdf-split-certificates certificados.pdf                  # separa todo
pdf-split-certificates certificados.pdf --vista-previa   # solo muestra los nombres
pdf-split-certificates certificados.pdf --debug --vista-previa
pdf-split-certificates certificados.pdf -o "D:\Certificados"
pdf-split-certificates certificados.pdf --paginas 1-10,15
pdf-split-certificates certificados.pdf --nombres lista.txt
pdf-split-certificates certificados.pdf --patron "otorga a:?\s*(.+)"
pdf-split-certificates certificados.pdf --linea 3
pdf-split-certificates certificados.pdf --lista-envio lista.csv
pdf-split-certificates certificados.pdf --sobrescribir
pdf-split-certificates certificados.pdf --sin-verificar
pdf-split-certificates a.pdf b.pdf c.pdf
```

| Opción | Efecto |
|---|---|
| `--vista-previa` | Muestra los nombres detectados sin escribir archivos |
| `--debug` | Muestra el texto leído de cada página |
| `--paginas` | Solo esas páginas (rangos y listas: `1-10,15`) |
| `--nombres` | Un nombre por página desde un `.txt` o `.csv` |
| `--patron` | Expresión regular; se usa el grupo 1 |
| `--linea` | Usa la línea N del texto de la página |
| `--prefijo` / `--sufijo` | Texto añadido al nombre del archivo |
| `--separador` | Carácter entre palabras (`_` por defecto; `.` o `""`) |
| `--sin-acentos` | Quita tildes y ñ |
| `--mayusculas` | `auto` (por defecto), `titulo`, `igual`, `mayus` |
| `--lista-envio` | CSV `Correo;Nombre;Archivo` para el envío por correo |
| `--sobrescribir` | Reemplaza archivos existentes |
| `--sin-verificar` | Más rápido: no vuelve a leer cada PDF generado |
| `--web` / `--puerto` / `--sin-navegador` | Interfaz gráfica |

## 6. Nombres de archivo

- Sin espacios ni guiones: las palabras se unen con `_`.
- Nunca quedan dos `_` seguidos ni al inicio o al final.
- Espacios, guiones, puntos, comas y `/ \ : * ? " < > |` se convierten en `_`.
- Los apóstrofos se eliminan: `O'Brien` → `OBrien`.
- Si el nombre viene en MAYÚSCULAS se pasa a Tipo Título
  (`María`, no `MARÍA`). Para conservarlas: `--mayusculas igual`.
- Repetidos: `Juan_Pérez.pdf`, `Juan_Pérez(2).pdf`, …
- Página sin nombre detectado: `pagina_001.pdf`, `pagina_002.pdf`, …
- Nombres muy largos se recortan por palabras completas (255 bytes en
  macOS/Linux; 260 caracteres de ruta en Windows).

Ejemplos:

```bash
--separador .        ->  María.Pérez.pdf
--separador ""       ->  MaríaPérez.pdf
--sin-acentos        ->  Maria_Perez.pdf
--prefijo "Certificado - "  ->  Certificado_María_Pérez.pdf
--sufijo " - Taller 2026"   ->  María_Pérez_Taller_2026.pdf
```

## 7. Cómo detecta el nombre (en orden)

1. `--nombres archivo.txt` / `.csv`: un nombre por página, en orden. También
   acepta un CSV con columnas `pagina` y `nombre`.
2. `--patron "regex"`: el grupo 1 de la expresión.
3. `--linea N`: la línea N del texto de la página (mírala con `--debug`).
4. Automático:
   - Busca frases típicas: «Otorgado a», «Se otorga a», «Se otorga el presente
     certificado a», «Certifica que», «Certificamos que», «Hace constar que»,
     «A favor de», «Nombre:», «Participante:», «Awarded to», «Certifies that»…
     El nombre puede estar en la misma línea, en la siguiente o en la anterior,
     y se unen nombres partidos en dos renglones.
   - Si no hay frase clave, elige el texto **más grande** de la página que
     parezca un nombre de persona.
   - Descarta títulos, instituciones, fechas, cursos y cargos.
   - Quita tratamientos: Dr., Dra., Ing., Lic., Rev., Pr., Ps., Pastor, Padre,
     Hermano, Obispo, Monseñor, Sr., Sra., Don, Doña…
   - Usa primero los campos de formulario (AcroForm) si existen.
   - Entiende las capas de texto invisibles de Canva/Illustrator.

Para ver exactamente qué lee cada página:

```bash
pdf-split-certificates certificados.pdf --debug --vista-previa
```

## 8. Integración con «Enviar certificados»

Con `--lista-envio lista.csv` se crea un CSV con las columnas
`Correo;Nombre;Archivo`, listo para el script de envío por Outlook:

```bash
pdf-split-certificates certificados.pdf --lista-envio lista.csv
```

## 9. Límites conocidos

- **PDF escaneado** (solo imagen): no hay texto que leer. Usa `--nombres`.
- **PDF con contraseña**: quítala antes (abrir > Imprimir > «Microsoft Print to
  PDF»).
- **Nombre dibujado como imagen o contornos**: usa `--nombres`, `--patron` o
  `--linea`.
- La interfaz web admite hasta 50 PDF y 300 MB por archivo.

## 10. Problemas y soluciones

| Síntoma | Solución |
|---|---|
| «No se encontró Python 3» | Instala Python desde python.org marcando «Add Python to PATH» y reinicia |
| No se abre el navegador | Copia la dirección que muestra la consola (incluye `?t=…`) |
| «No se pudo abrir el puerto» | Usa `--puerto 0` o cierra la otra instancia |
| Casi todo sale como `pagina_001.pdf` | Mira el texto real con `--debug --vista-previa`; usa `--nombres`, `--patron` o `--linea` |
| El sistema de destino no acepta tildes | Usa `--sin-acentos` |
| Quiero guiones en el nombre | No se generan guiones; usa `--separador .` o `""` |
| La consola se cierra muy rápido | No la cierres: al final espera una tecla y muestra el resumen |
| Windows SmartScreen avisa al abrir el `.exe` | «Más información» > «Ejecutar de todas formas» (es normal en PyInstaller; no se conecta a internet) |

## 11. macOS y Linux

```bash
chmod +x "PDF Split Certificates.command"     # una sola vez
./PDF Split Certificates.command              # macOS
./pdf-split-certificates.sh certificados.pdf  # Linux
./pdf-split-certificates.sh --web             # Linux, interfaz gráfica
```

Si macOS bloquea el lanzador: clic derecho > Abrir, o
`xattr -d com.apple.quarantine "PDF Split Certificates.command"`.

## 12. Privacidad

El programa no se conecta a internet, no envía datos y no recopila estadísticas.
El servidor de la interfaz escucha solo en `127.0.0.1`, exige un token aleatorio
por sesión y borra su carpeta de trabajo al cerrar.

## 13. Idiomas

La interfaz está en **español** e **inglés**. Al abrir el programa se usa el
idioma del sistema (si es uno de los disponibles) o español; el selector de la
cabecera permite cambiarlo en cualquier momento y la elección se recuerda para
las próximas veces.

El registro técnico (progreso página a página y avisos del motor) se muestra en
español. Para añadir otro idioma, consulta [idiomas.md](idiomas.md).

## 14. Bienvenida, avisos y resumen

- La primera vez que abres una versión aparece una **ventana de bienvenida** con
  el número de versión y la lista de cambios. Se muestra una vez por versión y
  puedes reabrirla con el botón **Novedades** del pie.
- Si algo falla, no verás solo un mensaje: la ventana explica **qué pasó** y
  **qué hacer** (por ejemplo, que el PDF está protegido y cómo quitarle la
  contraseña). El detalle técnico queda al final, para copiarlo en una
  incidencia.
- Al procesar con el ejecutable, el **resumen final** (y los errores) aparecen
  en una ventana, no en la consola. La consola del programa se oculta al abrir
  la interfaz: todo ocurre en la misma ventana.
- El botón **Acerca de** del pie muestra la versión, la **licencia**
  (GPL-3.0-or-later), con qué funciona el programa y los datos del autor.
