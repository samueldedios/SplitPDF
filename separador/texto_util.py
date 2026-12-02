"""Utilidades de texto compartidas por la detección y los nombres de archivo."""
import re
import unicodedata

# Partículas que van en minúscula dentro de un nombre ("María de la Cruz").
PARTICULAS = {"de", "del", "la", "las", "los", "el", "y", "e", "da", "das", "do", "dos",
              "du", "van", "von", "der", "den", "di", "le", "les", "und"}


def quitar_tildes(texto: str) -> str:
    """Devuelve el texto sin acentos (á -> a, ñ -> n)."""
    return "".join(c for c in unicodedata.normalize("NFD", texto)
                   if unicodedata.category(c) != "Mn")


def palabras(texto: str) -> list:
    """Separa por espacios, descartando vacíos."""
    return [p for p in re.split(r"\s+", texto.strip()) if p]


# Alias retrocompatible con el nombre privado de versiones anteriores.
_palabras = palabras
