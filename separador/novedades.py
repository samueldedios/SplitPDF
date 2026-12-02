"""Novedades que muestra la ventana de bienvenida.

Un solo sitio para el texto: lo usa la interfaz web (`/api/novedades`) y la
ventana nativa del ejecutable. Al publicar una versión se añade una entrada
nueva al principio.
"""

NOVEDADES = [
    {
        "version": "3.6",
        "fecha": "2026-12-02",
        "es": [
            "Nuevo «Acerca de» en el pie: licencia, con qué funciona y datos del autor.",
            "Se abre también con .../#acerca.",
        ],
        "en": [
            "New “About” in the footer: license, what it works with, and author details.",
            "It also opens with .../#acerca.",
        ],
    },
    {
        "version": "3.5.1",
        "fecha": "2026-12-02",
        "es": [
            "La ventana de bienvenida ya no reaparece en cada arranque.",
            "La preferencia se guarda en el equipo, no en el navegador.",
            "Se puede cerrar con el botón, con Esc o pulsando fuera.",
        ],
        "en": [
            "The welcome window no longer reappears on every launch.",
            "The preference is stored on the computer, not in the browser.",
            "It can be closed with the button, Esc, or by clicking outside.",
        ],
    },
    {
        "version": "3.5",
        "fecha": "2026-12-02",
        "es": [
            "Ventana de bienvenida con la versión y estos cambios.",
            "Avisos de error que explican la causa y cómo resolverla.",
            "Una sola ventana: la consola ya no aparece al abrir el programa.",
            "El resumen final también se muestra en una ventana.",
        ],
        "en": [
            "Welcome window with the version and these changes.",
            "Error dialogs that explain the cause and how to fix it.",
            "A single window: the console no longer appears when opening the app.",
            "The final summary is also shown in a window.",
        ],
    },
    {
        "version": "3.4",
        "fecha": "2026-12-01",
        "es": [
            "Nombre nuevo: PDF Split Certificates.",
            "Icono propio en la ventana, el ejecutable y la interfaz.",
            "Versión portable en carpeta, sin autoextracción.",
        ],
        "en": [
            "New name: PDF Split Certificates.",
            "Custom icon in the window, the executable and the interface.",
            "Portable folder version, without self-extraction.",
        ],
    },
]

_IDIOMAS = ("es", "en")


def novedades(idioma: str = "es", version: str = "") -> dict:
    """Devuelve la entrada de novedades de `version` (o la más reciente)."""
    if idioma not in _IDIOMAS:
        idioma = "es"
    entrada = None
    for item in NOVEDADES:
        if not version or item["version"] == version:
            entrada = item
            break
    if entrada is None:
        entrada = NOVEDADES[0]
    return {
        "version": entrada["version"],
        "fecha": entrada["fecha"],
        "idioma": idioma,
        "cambios": entry_texto(entrada, idioma),
    }


def entry_texto(entrada: dict, idioma: str) -> list:
    """Lista de cambios de una entrada en el idioma pedido."""
    return list(entrada.get(idioma) or entrada.get("es") or [])
