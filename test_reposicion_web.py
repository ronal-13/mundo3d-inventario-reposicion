"""Pruebas de integración web y de lote para el módulo de Reposición."""

import tempfile
import unittest
from pathlib import Path

from app import crear_app
from modulos.reposicion.rutas import bp as reposicion_bp

def _app_con_reposicion(ruta_db):
    app = crear_app(ruta_db, demo=True)
    if "reposicion" not in app.blueprints:
        app.register_blueprint(reposicion_bp)
        app.view_functions["modulo_en_preparacion"] = app.view_functions["reposicion.reposicion"]
    return app

#def _app_con_reposicion(ruta_db):
 #   app = crear_app(ruta_db, demo=True)
  #  if "reposicion" not in app.blueprints:
   #     app.view_functions.pop("modulo_en_preparacion", None)
    #    app.register_blueprint(reposicion_bp)
    #return app


class TestReposicionWeb(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ruta_db = str(Path(self.tmp.name) / "test_reposicion.sqlite3")
        self.app = _app_con_reposicion(self.ruta_db)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_vista_reposicion_muestra_sugerencias_demo(self):
        resp = self.client.get("/reposicion", base_url="http://127.0.0.1:8000")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("Reposición", html)
        self.assertIn("FIL-014", html)

    def test_lote_valido_crea_pedidos_y_actualiza_proyectado(self):
        resp = self.client.post(
            "/api/reposicion/pedidos",
            json={"items": [{"codigo_producto": "FIL-014", "cantidad": 10}]},
            base_url="http://127.0.0.1:8000",
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.get_json()
        self.assertEqual(len(data["pedidos"]), 1)

        inv = self.app.extensions["inventario"]
        fila = inv.calcular_reposicion("FIL-014")
        self.assertEqual(fila["stock_fisico"], 12)
        self.assertEqual(fila["unidades_pendientes"], 18)
        self.assertEqual(fila["stock_proyectado"], 30)
        self.assertEqual(fila["reposicion_sugerida"], 0)

    def test_lote_invalido_rechaza_todo_sin_guardar_primera_fila(self):
        inv = self.app.extensions["inventario"]
        pedidos_antes = len(inv.listar_pedidos())

        resp = self.client.post(
            "/api/reposicion/pedidos",
            json={
                "items": [
                    {"codigo_producto": "FIL-014", "cantidad": 10},
                    {"codigo_producto": "NO-EXISTE", "cantidad": 5},
                ]
            },
            base_url="http://127.0.0.1:8000",
        )
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(len(inv.listar_pedidos()), pedidos_antes)


if __name__ == "__main__":
    unittest.main()