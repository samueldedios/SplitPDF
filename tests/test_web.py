"""Pruebas de la interfaz web local (HTTP + SSE), con unittest."""
# ruff: noqa: E402  (los imports van después de ajustar sys.path)
import http.client
import json
import os
import shutil
import sys
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import make_test_pdfs

from separador import Opciones, plataforma
from separador.web.servidor import ServidorWeb

TMP = RAIZ / ".tmp" / "web"


class WebTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shutil.rmtree(TMP, ignore_errors=True)
        (TMP / "pdfs").mkdir(parents=True, exist_ok=True)
        make_test_pdfs.make_all(TMP / "pdfs")
        os.environ["SEPARADOR_TMP"] = str(TMP / "trabajo")
        os.environ["SPLITPDF_ESTADO"] = str(TMP / "estado")
        os.environ["SPLITPDF_DESCARGAS"] = str(TMP / "descargas")
        shutil.rmtree(TMP / "estado", ignore_errors=True)
        shutil.rmtree(TMP / "descargas", ignore_errors=True)
        cls.servidor = ServidorWeb(puerto=0, abrir_navegador=False,
                                   registro=lambda *_: None)
        cls.servidor.iniciar()
        cls.base = "http://127.0.0.1:%d" % cls.servidor.puerto
        cls.token = cls.servidor.token

    @classmethod
    def tearDownClass(cls):
        cls.servidor.detener()
        os.environ.pop("SEPARADOR_TMP", None)
        os.environ.pop("SPLITPDF_ESTADO", None)
        os.environ.pop("SPLITPDF_DESCARGAS", None)

    # --- utilidades ------------------------------------------------------
    def pedir(self, ruta, metodo="GET", datos=None, cabeceras=None, token=True):
        peticion = urllib.request.Request(self.base + ruta, data=datos, method=metodo)
        if token:
            peticion.add_header("X-Token", self.token)
        for clave, valor in (cabeceras or {}).items():
            peticion.add_header(clave, valor)
        try:
            with urllib.request.urlopen(peticion, timeout=30) as respuesta:
                return respuesta.status, dict(respuesta.headers), respuesta.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def subir(self, nombre):
        datos = (TMP / "pdfs" / nombre).read_bytes()
        estado, _, cuerpo = self.pedir(
            "/api/subir", "POST", datos,
            {"X-Nombre": urllib.parse.quote(nombre), "Content-Type": "application/pdf"})
        self.assertEqual(estado, 200, cuerpo)
        return json.loads(cuerpo)

    def procesar(self, ids=None, rutas=None, misma_carpeta=False, **opciones):
        cuerpo = json.dumps({"ids": ids or [], "rutas": rutas or [],
                             "misma_carpeta": misma_carpeta,
                             "opciones": opciones}).encode()
        estado, _, respuesta = self.pedir("/api/procesar", "POST", cuerpo,
                                          {"Content-Type": "application/json"})
        self.assertEqual(estado, 200, respuesta)
        return json.loads(respuesta)

    def esperar_trabajo(self, trabajo, limite=90):
        fin = time.time() + limite
        while time.time() < fin and trabajo.estado not in ("listo", "error"):
            time.sleep(0.05)
        self.assertIn(trabajo.estado, ("listo", "error"), trabajo.error)

    def esperar(self, trabajo, limite=90):
        fin = time.time() + limite
        while time.time() < fin:
            _, _, cuerpo = self.pedir("/api/estado/" + trabajo)
            resumen = json.loads(cuerpo)
            if resumen["estado"] in ("listo", "error"):
                return resumen
            time.sleep(0.05)
        self.fail("el trabajo no terminó a tiempo")

    # --- pruebas ---------------------------------------------------------
    def test_pagina_principal(self):
        estado, cabeceras, cuerpo = self.pedir("/?t=" + self.token)
        self.assertEqual(estado, 200)
        self.assertIn("text/html", cabeceras["Content-Type"])
        self.assertIn("PDF Split Certificates", cuerpo.decode("utf-8"))
        self.assertIn(b"app.js", cuerpo)
        # Reinicio del proceso tras una ejecución.
        self.assertIn(b'id="reiniciar"', cuerpo)
        self.assertIn(b'id="zona-inicio"', cuerpo)
        estado, _, cuerpo = self.pedir("/escritorio?t=" + self.token)
        self.assertEqual(estado, 200)
        self.assertIn(b"PDF Split Certificates", cuerpo)
        # sin token no se sirve la interfaz
        estado, _, _ = self.pedir("/", token=False)
        self.assertEqual(estado, 401)

    def test_recursos_estaticos(self):
        for ruta, tipo in (("/app.css", "text/css"), ("/app.js", "text/javascript")):
            estado, cabeceras, cuerpo = self.pedir(ruta)
            self.assertEqual(estado, 200, ruta)
            self.assertIn(tipo, cabeceras["Content-Type"])
            self.assertTrue(cuerpo)

    def test_idiomas(self):
        for codigo in ("es", "en", "pt"):
            estado, cabeceras, cuerpo = self.pedir("/idiomas/%s.json" % codigo)
            self.assertEqual(estado, 200, codigo)
            self.assertIn("application/json", cabeceras["Content-Type"])
            datos = json.loads(cuerpo)
            self.assertIn("app.subtitulo", datos)
            self.assertIn("estado.pagina", datos)
        estado, _, _ = self.pedir("/idiomas/fr.json")
        self.assertEqual(estado, 404)

    def test_catalogos_completos(self):
        carpeta = RAIZ / "separador" / "web" / "idiomas"
        catalogos = {codigo: json.loads((carpeta / (codigo + ".json")).read_text(encoding="utf-8"))
                     for codigo in ("es", "en", "pt")}
        claves = {codigo: sorted(datos) for codigo, datos in catalogos.items()}
        self.assertEqual(claves["es"], claves["en"])
        self.assertEqual(claves["es"], claves["pt"])
        self.assertGreater(len(claves["es"]), 50)
        self.assertTrue(all(catalogos[codigo] for codigo in catalogos))

    def test_version(self):
        estado, _, cuerpo = self.pedir("/api/version", token=False)
        self.assertEqual(estado, 200)
        self.assertIn("version", json.loads(cuerpo))

    def test_novedades(self):
        estado, _, cuerpo = self.pedir("/api/novedades?idioma=es", token=False)
        self.assertEqual(estado, 200)
        datos = json.loads(cuerpo)
        self.assertIn("version", datos)
        self.assertTrue(datos["cambios"])
        estado, _, cuerpo = self.pedir("/api/novedades?idioma=en", token=False)
        self.assertEqual(estado, 200)
        self.assertNotEqual(datos["cambios"], json.loads(cuerpo)["cambios"])

    def test_token_no_ascii_da_401(self):
        estado, _, cuerpo = self.pedir("/?t=%C3%B1", token=False)
        self.assertEqual(estado, 401, cuerpo)

    def test_json_que_no_es_objeto(self):
        estado, _, cuerpo = self.pedir("/api/preferencias", "POST", b"[]",
                                       {"Content-Type": "application/json"})
        self.assertEqual(estado, 400, cuerpo)
        estado, _, cuerpo = self.pedir("/api/procesar", "POST", b'{"opciones": "x"}',
                                       {"Content-Type": "application/json"})
        self.assertEqual(estado, 400, cuerpo)

    def test_delete_con_cuerpo_no_desincroniza(self):
        conexion = http.client.HTTPConnection("127.0.0.1", self.servidor.puerto, timeout=10)
        conexion.request("DELETE", "/api/entrada/inexistente", body=b'{"x": 1}',
                         headers={"X-Token": self.token, "Content-Type": "application/json"})
        primera = conexion.getresponse()
        primera.read()
        self.assertEqual(primera.status, 200)
        conexion.request("GET", "/api/version", headers={"X-Token": self.token})
        segunda = conexion.getresponse()
        self.assertEqual(segunda.status, 200)
        segunda.read()
        conexion.close()

    def test_carpeta_de_salida_configurada(self):
        destino_cfg = TMP / "salida_cfg"
        destino_cfg.mkdir(parents=True, exist_ok=True)
        datos = json.dumps({"salida": str(destino_cfg)}).encode("utf-8")
        estado, _, _ = self.pedir("/api/preferencias", "POST", datos,
                                  {"Content-Type": "application/json"})
        self.assertEqual(estado, 200)
        try:
            entrada = self.subir("sin_frase.pdf")
            trabajo = self.procesar([entrada["id"]])
            resumen = self.esperar(trabajo["id"])
            self.assertEqual(resumen["estado"], "listo", resumen)
            self.assertTrue(resumen["carpeta"].startswith(str(destino_cfg)),
                            resumen["carpeta"])
        finally:
            from separador import preferencias

            preferencias.guardar({})

    def test_vista_previa_y_nombres_revisados(self):
        entrada = self.subir("basico.pdf")
        cuerpo = json.dumps({"ids": [entrada["id"]], "rutas": [],
                             "opciones": {"separador": "_", "mayusculas": "auto"}}).encode()
        estado, _, datos = self.pedir("/api/vista-previa", "POST", cuerpo,
                                      {"Content-Type": "application/json"})
        self.assertEqual(estado, 200, datos)
        paginas = json.loads(datos)["paginas"]
        self.assertEqual(len(paginas), 6)
        self.assertTrue(all(p["propuesta"].endswith(".pdf") for p in paginas))
        self.assertIn("Cruz", paginas[0]["propuesta"])

        cuerpo = json.dumps({"ids": [entrada["id"]], "rutas": [], "misma_carpeta": False,
                             "opciones": {"separador": "_", "mayusculas": "auto"},
                             "nombres": [{"pagina": 1, "nombre": "Ana Revisada"}]}).encode()
        estado, _, datos = self.pedir("/api/procesar", "POST", cuerpo,
                                      {"Content-Type": "application/json"})
        self.assertEqual(estado, 200, datos)
        resumen = self.esperar(json.loads(datos)["id"])
        self.assertEqual(resumen["estado"], "listo", resumen)
        archivos = [a["archivo"] for a in resumen["archivos"]]
        self.assertTrue(any(a.startswith("Ana_Revisada") for a in archivos), archivos)

    def test_elegir_no_desincroniza_la_conexion(self):
        """Regresión: /api/elegir debe consumir el cuerpo y no romper el keep-alive."""
        from separador import dialogos

        original = dialogos.elegir_pdfs
        dialogos.elegir_pdfs = lambda: []
        try:
            conn = http.client.HTTPConnection("127.0.0.1", self.servidor.puerto, timeout=10)
            conn.request("POST", "/api/elegir", body=b"{}",
                         headers={"X-Token": self.token, "Content-Type": "application/json"})
            primera = conn.getresponse()
            primera.read()
            self.assertEqual(primera.status, 200)
            conn.request("GET", "/api/version", headers={"X-Token": self.token})
            segunda = conn.getresponse()
            cuerpo = segunda.read()
            self.assertEqual(segunda.status, 200)
            self.assertIn("version", json.loads(cuerpo))
            conn.close()
        finally:
            dialogos.elegir_pdfs = original

    def test_preferencias(self):
        estado, _, cuerpo = self.pedir("/api/preferencias")
        self.assertEqual(estado, 200)
        self.assertEqual(json.loads(cuerpo), {})
        datos = json.dumps({"bienvenida": "3.5"}).encode("utf-8")
        estado, _, cuerpo = self.pedir("/api/preferencias", metodo="POST", datos=datos,
                                       cabeceras={"Content-Type": "application/json"})
        self.assertEqual(estado, 200)
        self.assertEqual(json.loads(cuerpo)["bienvenida"], "3.5")
        # se conserva para el siguiente arranque (otro puerto, mismo archivo)
        estado, _, cuerpo = self.pedir("/api/preferencias")
        self.assertEqual(json.loads(cuerpo)["bienvenida"], "3.5")

    def test_error_con_codigo(self):
        estado, _, cuerpo = self.pedir("/api/estado/inexistente")
        self.assertEqual(estado, 404)
        datos = json.loads(cuerpo)
        self.assertIn("error", datos)
        self.assertEqual(datos.get("codigo"), "trabajo")
        estado, _, cuerpo = self.pedir("/api/version", token=False)
        self.assertEqual(estado, 200)

    def test_subida_valida_y_errores(self):
        entrada = self.subir("sin_frase.pdf")
        self.assertEqual(entrada["paginas"], 1)
        self.assertGreater(entrada["tamano"], 0)
        # sin token
        pdf = (TMP / "pdfs" / "sin_frase.pdf").read_bytes()
        estado, _, _ = self.pedir("/api/subir", "POST", pdf, token=False)
        self.assertEqual(estado, 401)
        # no es un PDF
        estado, _, cuerpo = self.pedir("/api/subir", "POST", b"hola",
                                       {"X-Nombre": "x.pdf"})
        self.assertEqual(estado, 400)
        self.assertIn("PDF", cuerpo.decode())
        # quitar
        estado, _, cuerpo = self.pedir("/api/entrada/" + entrada["id"], "DELETE")
        self.assertEqual(estado, 200)
        self.assertTrue(json.loads(cuerpo)["quitado"])

    def test_flujo_completo(self):
        entrada = self.subir("basico.pdf")
        trabajo = self.procesar([entrada["id"]], sin_acentos=True)
        self.assertEqual(trabajo["paginas"], 6)
        resumen = self.esperar(trabajo["id"])
        self.assertEqual(resumen["estado"], "listo", resumen)
        self.assertEqual(resumen["procesadas"], 6)
        archivos = [a["archivo"] for a in resumen["archivos"]]
        self.assertIn("Maria_de_la_Cruz_Gomez.pdf", archivos)
        self.assertEqual(len(archivos), 6)

        _, tipo, datos = self.pedir("/api/archivo/%s/0" % trabajo["id"])
        self.assertIn("application/pdf", tipo["Content-Type"])
        self.assertTrue(datos.startswith(b"%PDF"))

        _, _, zip_bytes = self.pedir("/api/zip/%s" % trabajo["id"])
        with zipfile.ZipFile(BytesIO(zip_bytes)) as z:
            nombres = z.namelist()
        self.assertEqual(len(nombres), 6)

        # Un PDF subido (arrastrado) se guarda en la carpeta de descargas del
        # programa, no en el temporal de trabajo.
        self.assertIn("PDF Split Certificates", resumen["carpeta"])
        self.assertTrue(Path(resumen["carpeta"]).is_dir())
        self.assertEqual(len(list(Path(resumen["carpeta"]).glob("*.pdf"))), 6)
        self.assertNotIn(str(TMP / "trabajo"), resumen["carpeta"])
        self.assertIn("Maria_de_la_Cruz_Gomez.pdf", nombres)

        _, _, registro = self.pedir("/api/registro/%s" % trabajo["id"])
        texto = registro.decode("utf-8-sig")
        self.assertTrue(texto.startswith("pagina;nombre_detectado;archivo;metodo"))
        self.assertIn("Maria_de_la_Cruz_Gomez.pdf", texto)

    def test_sse_envia_eventos(self):
        entrada = self.subir("repetidos.pdf")
        trabajo = self.procesar([entrada["id"]])
        self.esperar(trabajo["id"])
        peticion = urllib.request.Request(
            "%s/api/progreso/%s?t=%s" % (self.base, trabajo["id"],
                                         urllib.parse.quote(self.token)))
        with urllib.request.urlopen(peticion, timeout=20) as respuesta:
            datos = respuesta.read().decode("utf-8")
        self.assertIn("data:", datos)
        self.assertIn('"tipo": "pagina"', datos)
        self.assertIn('"tipo": "fin"', datos)

    def test_opciones_invalidas(self):
        entrada = self.subir("sin_frase.pdf")
        estado, _, cuerpo = self.pedir(
            "/api/procesar", "POST",
            json.dumps({"ids": [entrada["id"]], "opciones": {"mayusculas": "grito"}}).encode(),
            {"Content-Type": "application/json"})
        self.assertEqual(estado, 400)
        self.assertIn("mayusculas", cuerpo.decode())

    def test_host_no_permitido(self):
        conexion = http.client.HTTPConnection("127.0.0.1", self.servidor.puerto, timeout=10)
        conexion.putrequest("GET", "/", skip_host=True)
        conexion.putheader("Host", "sitio-malicioso.example")
        conexion.endheaders()
        respuesta = conexion.getresponse()
        self.assertEqual(respuesta.status, 403)
        conexion.close()

    def test_rutas_desconocidas(self):
        entrada = self.subir("sin_frase.pdf")
        trabajo = self.procesar([entrada["id"]])
        self.esperar(trabajo["id"])
        for ruta in ("/api/archivo/%s/../../x" % trabajo["id"],
                     "/api/archivo/%s/99" % trabajo["id"],
                     "/api/zip/inexistente",
                     "/otra-cosa"):
            estado, _, _ = self.pedir(ruta)
            self.assertIn(estado, (400, 404), ruta)

    def test_guardar_junto_al_pdf(self):
        carpeta = TMP / "origen_local"
        carpeta.mkdir(parents=True, exist_ok=True)
        pdf = carpeta / "certificados marzo.pdf"
        shutil.copy(TMP / "pdfs" / "basico.pdf", pdf)
        entradas = self.servidor.registrar_rutas([pdf])
        self.assertEqual(len(entradas), 1)
        trabajo = self.servidor.crear_trabajo([], Opciones(), rutas=[str(pdf.resolve())])
        self.esperar_trabajo(trabajo)
        self.assertEqual(trabajo.estado, "listo", trabajo.error)
        salida = carpeta / "certificados marzo_separados"
        self.assertTrue(salida.is_dir())
        self.assertTrue((salida / "María_de_la_Cruz_Gómez.pdf").is_file())
        resumen = trabajo.resumen()
        self.assertGreater(resumen["peso_total"], 0)
        self.assertGreater(resumen["generados"], 0)
        self.assertTrue(all(fila["peso"] > 0 for fila in resumen["archivos"]))
        self.assertTrue(resumen["zip"])
        self.assertGreaterEqual(resumen["segundos"], 0)

    def test_misma_carpeta_sin_subcarpeta(self):
        carpeta = TMP / "origen_plano"
        carpeta.mkdir(parents=True, exist_ok=True)
        pdf = carpeta / "plano.pdf"
        shutil.copy(TMP / "pdfs" / "sin_frase.pdf", pdf)
        self.servidor.registrar_rutas([pdf])
        trabajo = self.servidor.crear_trabajo([], Opciones(), rutas=[str(pdf.resolve())],
                                              misma_carpeta=True)
        self.esperar_trabajo(trabajo)
        self.assertEqual(trabajo.estado, "listo", trabajo.error)
        self.assertTrue((carpeta / "Valeria_Sofía_Castro.pdf").is_file())
        self.assertFalse((carpeta / "plano_separados").exists())

    def test_abrir_carpeta_permisos(self):
        carpeta = TMP / "origen_abrir"
        carpeta.mkdir(parents=True, exist_ok=True)
        pdf = carpeta / "abrir.pdf"
        shutil.copy(TMP / "pdfs" / "sin_frase.pdf", pdf)
        self.servidor.registrar_rutas([pdf])
        original = plataforma.abrir_carpeta
        plataforma.abrir_carpeta = lambda ruta: True   # no abrir el explorador en pruebas
        try:
            estado, _, cuerpo = self.pedir(
                "/api/abrir-carpeta", "POST",
                json.dumps({"carpeta": str(carpeta)}).encode(),
                {"Content-Type": "application/json"})
        finally:
            plataforma.abrir_carpeta = original
        self.assertEqual(estado, 200, cuerpo)
        estado, _, _ = self.pedir(
            "/api/abrir-carpeta", "POST",
            json.dumps({"carpeta": "C:/Windows"}).encode(),
            {"Content-Type": "application/json"})
        self.assertEqual(estado, 400)

    def test_dos_pdf_a_la_vez(self):
        uno = self.subir("sin_frase.pdf")
        dos = self.subir("repetidos.pdf")
        trabajo = self.procesar([uno["id"], dos["id"]])
        resumen = self.esperar(trabajo["id"])
        self.assertEqual(resumen["estado"], "listo", resumen)
        self.assertEqual(len(resumen["archivos"]), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)

