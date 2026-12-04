"""Pruebas web y SQLite para el módulo de pedidos pendientes."""

from datetime import timedelta
from pathlib import Path
from unittest import TestCase
from uuid import uuid4

from app import crear_app
from inventario import Inventario, ahora_local
from repositorio import RepositorioSQLite


class PruebasPendientesWeb(TestCase):
    def setUp(self):
        self.db = Path(__file__).with_name("datos") / f"prueba-pendientes-{uuid4().hex}.sqlite3"
        self.addCleanup(self.db.unlink, missing_ok=True)
        self.app = crear_app(self.db)
        self.app.testing = True
        self.cliente = self.app.test_client()
        self.inventario = self.app.extensions["inventario"]

    def test_demo_conserva_proyectado_al_recibir_parcial_y_completo(self):
        app_demo = crear_app(self.db, demo=True)
        app_demo.testing = True
        cliente = app_demo.test_client()
        inventario = app_demo.extensions["inventario"]

        pedidos_iniciales = [p for p in inventario.listar_pedidos() if p.cantidad_pendiente > 0]
        self.assertEqual(len(pedidos_iniciales), 4)
        self.assertEqual(sum(p.cantidad_pendiente for p in pedidos_iniciales), 342)

        pedido_fil = next(p for p in pedidos_iniciales if p.codigo_producto == "FIL-014")
        self.assertEqual((pedido_fil.cantidad_total, pedido_fil.cantidad_pendiente), (20, 8))
        self.assertEqual(inventario.obtener_producto("FIL-014").stock_actual, 12)
        self.assertEqual(inventario.calcular_stock_proyectado("FIL-014"), 20)
        movimientos_antes = len(inventario.listar_movimientos())

        parcial = cliente.post(
            f"/api/pedidos/{pedido_fil.numero}/recepciones",
            json={"cantidad_recibida": 3},
        )
        self.assertEqual(parcial.status_code, 200)
        self.assertEqual(parcial.json["stock_fisico"], 15)
        self.assertEqual(parcial.json["pedido"]["cantidad_pendiente"], 5)
        self.assertEqual(parcial.json["pedido"]["cantidad_recibida"], 15)
        self.assertEqual(inventario.calcular_stock_proyectado("FIL-014"), 20)

        completa = cliente.post(
            f"/api/pedidos/{pedido_fil.numero}/recepciones",
            json={"cantidad_recibida": 5},
        )
        self.assertEqual(completa.status_code, 200)
        self.assertEqual(completa.json["stock_fisico"], 20)
        self.assertEqual(completa.json["pedido"]["cantidad_pendiente"], 0)
        self.assertEqual(completa.json["pedido"]["estado"], "Recibido")
        self.assertEqual(inventario.calcular_stock_proyectado("FIL-014"), 20)

        abiertos = [p for p in inventario.listar_pedidos() if p.cantidad_pendiente > 0]
        self.assertEqual(len(abiertos), 3)

        restaurado = Inventario(RepositorioSQLite(self.db))
        self.assertEqual(restaurado.obtener_producto("FIL-014").stock_actual, 20)
        self.assertEqual(restaurado.obtener_pedido(pedido_fil.numero).cantidad_pendiente, 0)
        self.assertEqual(restaurado.calcular_stock_proyectado("FIL-014"), 20)
        self.assertEqual(len(restaurado.listar_movimientos()), movimientos_antes + 2)

    def test_anotar_pedido_y_rechazar_recepciones_invalidas(self):
        self.inventario.registrar_producto("PLA-01", "Filamento PLA", "Filamentos", 12, 2)

        alta = self.cliente.post(
            "/api/pedidos",
            json={
                "codigo_producto": "PLA-01",
                "cantidad": 8,
                "proveedor": "Proveedor Andino",
                "llegada": "2026-12-18",
            },
        )
        self.assertEqual(alta.status_code, 201)
        numero = alta.json["numero"]
        self.assertEqual(alta.json["cantidad_pendiente"], 8)
        self.assertEqual(self.inventario.calcular_stock_proyectado("PLA-01"), 20)

        primera = self.cliente.post(
            f"/api/pedidos/{numero}/recepciones",
            json={"cantidad_recibida": 3},
        )
        self.assertEqual((primera.status_code, primera.json["stock_fisico"]), (200, 15))

        for invalida in (0, -2, 2.5, 6, True, "3"):
            rechazo = self.cliente.post(
                f"/api/pedidos/{numero}/recepciones",
                json={"cantidad_recibida": invalida},
            )
            self.assertEqual(rechazo.status_code, 422)

        self.assertEqual(self.inventario.obtener_producto("PLA-01").stock_actual, 15)
        self.assertEqual(self.inventario.obtener_pedido(numero).cantidad_pendiente, 5)
        self.assertEqual(len(self.inventario.listar_movimientos()), 1)

        cierre = self.cliente.post(
            f"/api/pedidos/{numero}/recepciones",
            json={"cantidad_recibida": 5},
        )
        self.assertEqual((cierre.status_code, cierre.json["stock_fisico"]), (200, 20))

        cerrado = self.cliente.post(
            f"/api/pedidos/{numero}/recepciones",
            json={"cantidad_recibida": 1},
        )
        self.assertEqual(cerrado.status_code, 422)
        self.assertEqual(self.inventario.obtener_producto("PLA-01").stock_actual, 20)
        self.assertEqual(len(self.inventario.listar_movimientos()), 2)

        respuesta_vista = self.cliente.get("/pendientes")
        self.assertEqual(respuesta_vista.status_code, 200)
        html = respuesta_vista.get_data(as_text=True)
        self.assertIn("Pedidos pendientes de recepción", html)
        self.assertIn('id="abrir-anotar-pedido"', html)
        self.assertIn('id="form-anotar-pedido"', html)
        self.assertIn('id="modal-recepcion"', html)
        self.assertIn("/static/js/modulos/pendientes.js", html)
        with self.cliente.get("/static/css/pendientes.css") as estilos:
            self.assertEqual(estilos.status_code, 200)

        csv_resp = self.cliente.get("/pendientes/exportar")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp.content_type)

    def test_listado_filtra_abiertos_retrasados_y_recibidos(self):
        hoy = ahora_local().date()
        self.inventario.registrar_producto("SKU", "Pieza de prueba", "Repuestos", 0, 2)
        tarde = self.inventario.registrar_pedido_pendiente(
            "SKU", 5, proveedor="Proveedor de prueba", llegada=hoy - timedelta(days=1),
        )
        en_camino = self.inventario.registrar_pedido_pendiente("SKU", 8, llegada=hoy)
        completo = self.inventario.registrar_pedido_pendiente("SKU", 2)
        self.inventario.recibir_pedido(tarde.numero, 3)
        self.inventario.recibir_pedido(completo.numero, 2)

        def vista(filtro=""):
            return self.cliente.get("/pendientes" + filtro).get_data(as_text=True)

        def fila(pedido):
            return f'data-pedido="{pedido.numero}"'

        abiertos = vista()
        self.assertIn(fila(tarde), abiertos)
        self.assertIn(fila(en_camino), abiertos)
        self.assertNotIn(fila(completo), abiertos)
        self.assertIn("2 pedidos abiertos · 10 unidades en camino", abiertos)
        self.assertIn("Proveedor de prueba", abiertos)
        self.assertIn('max="5" value="3"', abiertos)

        retrasados = vista("?estado=retrasados")
        self.assertIn(fila(tarde), retrasados)
        self.assertNotIn(fila(en_camino), retrasados)
        self.assertNotIn(fila(completo), retrasados)

        recibidos = vista("?estado=recibidos")
        self.assertIn(fila(completo), recibidos)
        self.assertNotIn(fila(tarde), recibidos)
        self.assertNotIn(fila(en_camino), recibidos)
        self.assertNotIn("data-recibir=", recibidos)
