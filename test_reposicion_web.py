"""Pruebas de integración web y de lote para el módulo de Reposición."""

import json
import re
import unittest
from pathlib import Path
from uuid import uuid4

from app import crear_app
from inventario import ahora_local


class TestReposicionWeb(unittest.TestCase):
    def setUp(self):
        self.ruta_db = Path(__file__).with_name("datos") / f"prueba-reposicion-{uuid4().hex}.sqlite3"
        self.addCleanup(self.ruta_db.unlink, missing_ok=True)
        self.app = crear_app(self.ruta_db, demo=True)
        self.app.testing = True
        self.client = self.app.test_client()

    def test_vista_reposicion_muestra_sugerencias_demo(self):
        resp = self.client.get("/reposicion")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn('id="titulo-reposicion">Reposición', html)
        self.assertIn('id="crear-pedido-bottom"', html)
        self.assertIn('data-paso-cobertura="-1"', html)
        self.assertIn('data-paso-cobertura="1"', html)
        self.assertRegex(html, r'(?s)Datos actualizados.*Hoy · \d{2}:\d{2}')
        self.assertNotIn("en preparación", html.lower())
        bloque = re.search(r'<script id="datos-vista" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(bloque)
        catalogo = json.loads(bloque[1])["productos"]
        sugeridos = [f for f in catalogo if f["reposicion_sugerida"] > 0]
        self.assertEqual(len(sugeridos), 7)
        self.assertEqual(sum(f["unidades_para_pedir"] for f in sugeridos), 75)
        self.assertEqual(sum(f["unidades_pendientes"] == 0 for f in sugeridos), 5)
        self.assertIn("IMP-001", {f["codigo"] for f in catalogo if f["reposicion_sugerida"] == 0})
        self.assertIn(b"en preparaci", self.client.get("/reporte").data.lower())

    def test_lote_valido_crea_pedidos_y_actualiza_proyectado(self):
        inv = self.app.extensions["inventario"]
        movimientos_antes = len(inv.listar_movimientos())
        datos = {"items": [
            {"codigo_producto": "FIL-014", "cantidad": 10},
            {"codigo_producto": "ACC-031", "cantidad": 18},
        ]}
        resp = self.client.post("/api/reposicion/pedidos", json=datos)
        self.assertEqual(resp.status_code, 201)
        pedidos = resp.json["pedidos"]
        self.assertEqual(len(pedidos), 2)
        self.assertEqual(self.client.post("/api/reposicion/pedidos", json=datos).status_code, 422)

        fila = inv.calcular_reposicion("FIL-014")
        self.assertEqual(fila["stock_fisico"], 12)
        self.assertEqual(fila["unidades_pendientes"], 18)
        self.assertEqual(fila["stock_proyectado"], 30)
        self.assertEqual(fila["reposicion_sugerida"], 0)
        self.assertEqual(len(inv.listar_movimientos()), movimientos_antes)

        with crear_app(self.ruta_db).test_client() as restaurado:
            visibles = {p["numero"] for p in restaurado.get("/api/pedidos").json["pedidos"]}
            self.assertTrue({p["numero"] for p in pedidos} <= visibles)
            numero = next(p["numero"] for p in pedidos if p["codigo_producto"] == "FIL-014")
            recibido = restaurado.post(f"/api/pedidos/{numero}/recepciones", json={"cantidad_recibida": 3})
            self.assertEqual(recibido.status_code, 200)
            self.assertEqual(recibido.json["stock_fisico"], 15)
        self.assertEqual(inv.calcular_stock_proyectado("FIL-014"), 30)
        self.assertEqual(len(inv.listar_movimientos()), movimientos_antes + 1)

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
        )
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(len(inv.listar_pedidos()), pedidos_antes)

    def test_lote_respeta_codigo_de_producto_en_minusculas(self):
        inv = self.app.extensions["inventario"]
        inv.registrar_producto("pla-mate", "PLA mate", "Filamentos", 6, 2)
        fecha_venta = inv.primer_dia_hace_tres_meses(ahora_local().date())
        inv.registrar_movimiento("pla-mate", "salida", 6, "Venta", fecha_venta)
        self.assertEqual(inv.calcular_reposicion("pla-mate")["unidades_para_pedir"], 4)
        resp = self.client.post(
            "/api/reposicion/pedidos",
            json={"items": [{"codigo_producto": "pla-mate", "cantidad": 4}]},
        )
        self.assertEqual(resp.status_code, 201)
        pedido = resp.json["pedidos"][0]
        self.assertEqual(pedido["codigo_producto"], "pla-mate")
        self.assertEqual(inv.obtener_pedido(pedido["numero"]).cantidad_pendiente, 4)


if __name__ == "__main__":
    unittest.main()
