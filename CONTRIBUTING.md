# Contribuir a PDF Split Certificates

Gracias por querer mejorar el proyecto. Estas reglas son pocas y sencillas.

## 1. Antes de escribir código

- **Errores**: abre una incidencia con el sistema operativo, la versión del
  programa (`--version`), el PDF que falla (si puedes compartirlo) y lo que
  esperabas que ocurriera.
- **Funciones nuevas**: abre una incidencia explicando el caso de uso antes de
  implementarla. El proyecto prioriza no añadir dependencias y mantener un
  ejecutable pequeño.
- **Seguridad**: si el fallo expone datos o permite ejecutar código, no lo
  publiques en una incidencia; escribe en privado al autor.

## 2. Entorno y pruebas

```bash
python -m pip install -e ".[dev]"
ruff check .
python -m unittest discover -s tests -p "test_*.py"
python tests/run_tests.py
```

Un cambio no se acepta si `ruff` o las pruebas fallan. Si añades una función,
añade también su prueba.

## 3. Estilo

- Español para comentarios, mensajes y documentación; nombres de código en
  español salvo los términos del formato PDF.
- Compatibilidad con Python 3.8 (sin `match`, sin `X | Y` en anotaciones, sin
  `dict[...]` en tiempo de ejecución).
- Sin dependencias de terceros: solo biblioteca estándar.
- Línea de 100 caracteres; `ruff check .` manda.
- No reformatees archivos enteros: cambios pequeños y revisables.

## 4. Pull requests

1. Haz un *fork* y crea una rama descriptiva (`arreglo-deteccion-nombres`).
2. Un *commit* por cambio lógico, en imperativo y en español:
   `Corrige la detección de nombres partidos en dos líneas`.
3. Ejecuta las pruebas y `ruff` antes de abrir el PR.
4. Describe **qué** cambia y **por qué**, y enlaza la incidencia.
5. Si cambia el comportamiento visible, actualiza `README.md`,
   `docs/manual.md` y `CHANGELOG.md` en el mismo PR.

## 5. Licencia de las contribuciones

El proyecto se distribuye bajo **GPL-3.0-or-later**. Al enviar una
contribución aceptas que se publique bajo la misma licencia (*inbound =
outbound*). No se aceptan contribuciones con licencias incompatibles ni código
copiado de proyectos con licencias restrictivas.

## 6. Documentación

- `README.md`: presentación, descarga, uso rápido y licencia.
- `docs/manual.md`: manual de usuario completo.
- `docs/arquitectura.md`: módulos, flujo y decisiones de diseño.
- `docs/desarrollo.md`: entorno, pruebas, compilación y publicación.
- `CHANGELOG.md`: historial por versión (formato Keep a Changelog).
- `LEEME.txt`: guía de una página que se distribuye junto al ejecutable.

Mantén la documentación en el mismo cambio que el código que la modifica.
