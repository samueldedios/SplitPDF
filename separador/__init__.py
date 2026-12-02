"""PDF Split Certificates: un PDF por participante, con el nombre en el archivo.

Uso como programa:

    python -m separador "certificados.pdf"

Uso como biblioteca:

    from separador import Opciones, separar_pdf
    resultado = separar_pdf("certificados.pdf", Opciones(sin_acentos=True))
    for fila in resultado.registro:
        print(fila)
"""

from .pdf.lector import PDF, PDFCifrado, PDFError
from .servicio import Opciones, Resultado, separar_pdf, verificar_pdf

__version__ = "3.8.2"

__all__ = [
    "PDF",
    "PDFCifrado",
    "PDFError",
    "Opciones",
    "Resultado",
    "separar_pdf",
    "verificar_pdf",
    "__version__",
]


