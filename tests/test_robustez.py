"""Pruebas de las correcciones de robustez de la auditoría (3.8.2)."""
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from separador.pdf.lector import PDFError  # noqa: E402
from separador.servicio import parsear_paginas  # noqa: E402


class PaginasTest(unittest.TestCase):
    def test_rango_normal(self):
        avisos = []
        self.assertEqual(parsear_paginas("1-3,7", 10, avisos), {1, 2, 3, 7})
        self.assertEqual(avisos, [])

    def test_rango_enorme_se_recorta(self):
        avisos = []
        # Antes materializaba mil millones de enteros; ahora se corta a 6.
        self.assertEqual(parsear_paginas("1-999999999", 6, avisos), {1, 2, 3, 4, 5, 6})
        self.assertTrue(avisos)

    def test_rango_invertido(self):
        avisos = []
        self.assertEqual(parsear_paginas("5-2", 10, avisos), {2, 3, 4, 5})

    def test_fuera_de_rango(self):
        avisos = []
        with self.assertRaises(PDFError):
            parsear_paginas("99", 6, avisos)
        self.assertTrue(avisos)

    def test_sin_paginas(self):
        with self.assertRaises(PDFError):
            parsear_paginas("99-200", 6, [])

    def test_sintaxis_invalida(self):
        with self.assertRaises(PDFError):
            parsear_paginas("dos-tres", 6, [])


class PlataformaTest(unittest.TestCase):
    def test_abrir_carpeta_informa_del_fallo(self):
        from separador import plataforma

        original = plataforma.subprocess.Popen
        plataforma.subprocess.Popen = lambda *a, **k: (_ for _ in ()).throw(OSError("sin xdg-open"))
        try:
            if plataforma.ES_WINDOWS:
                self.skipTest("en Windows se usa os.startfile")
            self.assertFalse(plataforma.abrir_carpeta(RAIZ))
        finally:
            plataforma.subprocess.Popen = original

    def test_descargas_respeta_variable(self):
        from separador import plataforma

        anterior = os.environ.get("SPLITPDF_DESCARGAS")
        destino = RAIZ / ".tmp" / "descargas-test"
        os.environ["SPLITPDF_DESCARGAS"] = str(destino)
        try:
            self.assertEqual(plataforma.carpeta_descargas(), destino)
        finally:
            if anterior is None:
                os.environ.pop("SPLITPDF_DESCARGAS", None)
            else:
                os.environ["SPLITPDF_DESCARGAS"] = anterior


if __name__ == "__main__":
    unittest.main()
