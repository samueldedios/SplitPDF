"""Pruebas de la detección del nombre (3.9): cargos y campos de formulario."""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from separador.deteccion import (  # noqa: E402
    _campos_ordenados,
    _unir_lineas_nombre,
    detectar_nombre,
)


def linea(texto, y=0, tam=30, x=0):
    return {"texto": texto, "y": y, "tam": tam, "x": x}


class FusionTest(unittest.TestCase):
    def test_nombre_partido_se_une(self):
        lineas = [linea("CARLA", y=100), linea("MENDOZA VEGA", y=70)]
        unidas = _unir_lineas_nombre(lineas)
        self.assertEqual(len(unidas), 1)
        self.assertEqual(unidas[0]["texto"], "CARLA MENDOZA VEGA")

    def test_no_une_el_cargo_de_la_linea_siguiente(self):
        lineas = [linea("CARLA MENDOZA VEGA", y=100), linea("INGENIERA DE SISTEMAS", y=70)]
        unidas = _unir_lineas_nombre(lineas)
        self.assertEqual(len(unidas), 2)
        self.assertEqual(unidas[0]["texto"], "CARLA MENDOZA VEGA")

    def test_no_une_una_institucion(self):
        lineas = [linea("CARLA MENDOZA VEGA", y=100), linea("UNIVERSIDAD DE LIMA", y=70)]
        unidas = _unir_lineas_nombre(lineas)
        self.assertEqual(len(unidas), 2)

    def test_detectar_no_devuelve_cargo(self):
        lineas = [linea("CARLA MENDOZA VEGA", y=100), linea("INGENIERA DE SISTEMAS", y=70)]
        nombre, _ = detectar_nombre(lineas)
        self.assertEqual(nombre, "CARLA MENDOZA VEGA")


class CamposTest(unittest.TestCase):
    def test_campos_con_t_priorizan_el_nombre(self):
        campos = [("Curso", "Excel Avanzado"), ("Nombre completo", "Juan Pérez")]
        self.assertEqual(_campos_ordenados(campos), ["Juan Pérez"])
        nombre, metodo = detectar_nombre([], campos)
        self.assertEqual(nombre, "Juan Pérez")
        self.assertIn("campo", metodo)

    def test_campo_curso_no_gana(self):
        campos = [("Curso", "Excel Avanzado"), ("Nombre", "Juan Pérez")]
        nombre, _ = detectar_nombre([], campos)
        self.assertEqual(nombre, "Juan Pérez")

    def test_campos_de_correo_y_dni_se_ignoran(self):
        campos = [("Correo", "juan@example.com"), ("DNI", "12345678"),
                  ("Participante", "María Lima Rojas")]
        self.assertEqual(_campos_ordenados(campos), ["María Lima Rojas"])

    def test_valores_sueltos_siguen_funcionando(self):
        nombre, _ = detectar_nombre([], ["Ana Torres"])
        self.assertEqual(nombre, "Ana Torres")


if __name__ == "__main__":
    unittest.main()
