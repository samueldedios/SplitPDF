"""Pruebas de las explicaciones de error y de las novedades."""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from separador.errores import TEXTOS, codigo_de, explicar  # noqa: E402
from separador.novedades import novedades  # noqa: E402
from separador.pdf.lector import PDFCifrado, PDFError  # noqa: E402


class ErroresTest(unittest.TestCase):
    def test_codigos_conocidos(self):
        self.assertEqual(codigo_de(PDFCifrado("protegido")), "pdf_cifrado")
        self.assertEqual(codigo_de(PDFError("dañado")), "pdf_invalido")
        self.assertEqual(codigo_de(PermissionError("denegado")), "permisos")
        self.assertEqual(codigo_de(FileNotFoundError("x.pdf")), "no_encontrado")
        self.assertEqual(codigo_de(RuntimeError("No se pudo abrir el puerto 8765")), "puerto")
        self.assertEqual(codigo_de(ValueError("otra cosa")), "generico")

    def test_explicacion_tiene_causa_y_solucion(self):
        explicacion = explicar(PDFCifrado("protegido"))
        self.assertEqual(explicacion.codigo, "pdf_cifrado")
        self.assertTrue(explicacion.titulo)
        self.assertTrue(explicacion.causa)
        self.assertTrue(explicacion.solucion)
        self.assertIn("protegido", explicacion.detalle)
        self.assertIn(explicacion.solucion, explicacion.texto())

    def test_idiomas(self):
        es = explicar(PDFCifrado("x"), "es")
        en = explicar(PDFCifrado("x"), "en")
        pt = explicar(PDFCifrado("x"), "pt")
        self.assertNotEqual(es.causa, en.causa)
        self.assertNotEqual(es.causa, pt.causa)
        self.assertNotEqual(en.causa, pt.causa)
        # un idioma desconocido cae en español
        otro = explicar(PDFCifrado("x"), "fr")
        self.assertEqual(otro.causa, es.causa)

    def test_todos_los_codigos_traducidos(self):
        for codigo, textos in TEXTOS.items():
            self.assertIn("es", textos, codigo)
            self.assertIn("en", textos, codigo)
            self.assertIn("pt", textos, codigo)
            for idioma in ("es", "en", "pt"):
                self.assertEqual(len(textos[idioma]), 3, "%s/%s" % (codigo, idioma))


class NovedadesTest(unittest.TestCase):
    def test_version_actual(self):
        from separador import __version__

        info = novedades("es", __version__)
        self.assertEqual(info["version"], __version__)
        self.assertTrue(info["cambios"])

    def test_idiomas(self):
        es = novedades("es")["cambios"]
        en = novedades("en")["cambios"]
        self.assertEqual(len(es), len(en))
        self.assertNotEqual(es, en)

    def test_version_desconocida(self):
        info = novedades("es", "0.0")
        self.assertTrue(info["cambios"])


class PreferenciasTest(unittest.TestCase):
    def test_guardar_leer_y_actualizar(self):
        import os
        import shutil

        from separador import preferencias

        anterior = os.environ.get("SPLITPDF_ESTADO")
        carpeta = RAIZ / ".tmp" / "estado-test"
        shutil.rmtree(carpeta, ignore_errors=True)
        os.environ["SPLITPDF_ESTADO"] = str(carpeta)
        try:
            self.assertEqual(preferencias.leer(), {})
            preferencias.actualizar(bienvenida="3.5")
            self.assertEqual(preferencias.leer()["bienvenida"], "3.5")
            self.assertTrue(preferencias.archivo().is_file())
            datos = preferencias.actualizar(idioma="en")
            self.assertEqual(datos["idioma"], "en")
            self.assertEqual(datos["bienvenida"], "3.5")
        finally:
            if anterior is None:
                os.environ.pop("SPLITPDF_ESTADO", None)
            else:
                os.environ["SPLITPDF_ESTADO"] = anterior
            shutil.rmtree(carpeta, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
