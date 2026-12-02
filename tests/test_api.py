"""Pruebas de la API pública (uso como biblioteca), con unittest."""
import io
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import make_test_pdfs  # noqa: E402

from separador import Opciones, PDFCifrado, Resultado, separar_pdf, verificar_pdf  # noqa: E402

TMP = RAIZ / ".tmp" / "api"
PDFS = TMP / "pdfs"


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shutil.rmtree(TMP, ignore_errors=True)
        make_test_pdfs.make_all(PDFS)

    def setUp(self):
        self.salida = TMP / self._testMethodName
        shutil.rmtree(self.salida, ignore_errors=True)

    def test_resultado_y_archivos(self):
        lineas = []
        resultado = separar_pdf(PDFS / "basico.pdf", Opciones(salida=self.salida),
                                progreso=lineas.append)
        self.assertIsInstance(resultado, Resultado)
        self.assertEqual(resultado.paginas, 6)
        self.assertEqual(resultado.procesadas, 6)
        self.assertEqual(resultado.sin_nombre, 1)
        self.assertEqual(len(resultado.registro), 6)
        self.assertEqual(resultado.registro[0][2], "María_de_la_Cruz_Gómez.pdf")
        self.assertTrue((self.salida / "María_de_la_Cruz_Gómez.pdf").is_file())
        self.assertTrue((self.salida / "_registro.csv").is_file())
        self.assertTrue(any("OK  Página   1" in linea for linea in lineas))

    def test_sin_progreso_es_silencioso(self):
        salida = io.StringIO()
        with redirect_stdout(salida):
            separar_pdf(PDFS / "repetidos.pdf", Opciones(salida=self.salida), progreso=None)
        self.assertEqual(salida.getvalue(), "")

    def test_vista_previa_no_escribe(self):
        resultado = separar_pdf(PDFS / "basico.pdf",
                                Opciones(salida=self.salida, vista_previa=True), progreso=None)
        self.assertIsNone(resultado.carpeta)
        self.assertFalse(self.salida.exists())
        self.assertEqual(len(resultado.registro), 6)
        self.assertTrue(resultado.registro[0][2].endswith(".pdf"))

    def test_opciones_invalidas(self):
        for opciones in (Opciones(mayusculas="grito"), Opciones(separador="-"),
                         Opciones(linea=0)):
            with self.assertRaises(ValueError):
                separar_pdf(PDFS / "basico.pdf", opciones, progreso=None)

    def test_pdf_cifrado(self):
        with self.assertRaises(PDFCifrado):
            separar_pdf(PDFS / "cifrado.pdf", Opciones(salida=self.salida), progreso=None)

    def test_verificar_pdf(self):
        self.assertIsNone(verificar_pdf(PDFS / "sin_frase.pdf"))
        self.assertIn("páginas", verificar_pdf(PDFS / "basico.pdf"))

    def test_dedupe_entre_corridas(self):
        opciones = Opciones(salida=self.salida)
        primera = separar_pdf(PDFS / "repetidos.pdf", opciones, progreso=None)
        segunda = separar_pdf(PDFS / "repetidos.pdf", opciones, progreso=None)
        nombres1 = [fila[2] for fila in primera.registro]
        nombres2 = [fila[2] for fila in segunda.registro]
        self.assertEqual(nombres1, ["Juan_Pérez.pdf", "Juan_Pérez(2).pdf", "Juan_Pérez(3).pdf"])
        self.assertEqual(nombres2, ["Juan_Pérez(4).pdf", "Juan_Pérez(5).pdf", "Juan_Pérez(6).pdf"])

    def test_lista_envio(self):
        lista = TMP / "lista.csv"
        separar_pdf(PDFS / "repetidos.pdf",
                    Opciones(salida=self.salida, lista_envio=lista), progreso=None)
        texto = lista.read_text(encoding="utf-8-sig").splitlines()
        self.assertEqual(texto[0], "Correo;Nombre;Archivo")
        self.assertEqual(len(texto), 4)

    def test_importar_no_imprime_nada(self):
        codigo = ("import separador; print(separador.__version__)")
        proceso = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True,
                                 cwd=str(RAIZ))
        self.assertEqual(proceso.returncode, 0, proceso.stderr)
        self.assertEqual(len(proceso.stdout.strip().splitlines()), 1, proceso.stdout)

    def test_paginas_y_patron(self):
        resultado = separar_pdf(PDFS / "basico.pdf",
                                Opciones(salida=self.salida, paginas="2-3"), progreso=None)
        self.assertEqual(resultado.procesadas, 2)
        self.assertEqual(sorted(p.name for p in self.salida.glob("*.pdf")),
                         ["Ana_María_Pérez_León.pdf", "Juan_Pérez_Rodríguez.pdf"])


    def test_nombres_revisados_por_pagina(self):
        opciones = Opciones(salida=self.salida, nombres_pagina={1: "Ana Revisada",
                                                                3: "Tercera Persona"})
        resultado = separar_pdf(PDFS / "basico.pdf", opciones, progreso=None)
        archivos = [fila[2] for fila in resultado.registro]
        self.assertTrue(archivos[0].startswith("Ana_Revisada"), archivos)
        self.assertTrue(archivos[2].startswith("Tercera_Persona"), archivos)
        self.assertEqual(len(archivos), 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
