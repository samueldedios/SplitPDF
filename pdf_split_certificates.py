#!/usr/bin/env python3
"""Punto de entrada compatible con la versión de archivo único.

Sirve para arrastrar el PDF sobre este archivo y para los lanzadores
(.bat, .command, .sh). Todo el programa vive en el paquete `separador/`.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from separador.cli import cli  # noqa: E402  (después de ajustar sys.path)

if __name__ == "__main__":
    cli()
