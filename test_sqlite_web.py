"""Regresiones para SQLite, las rutas web y las escrituras simultáneas."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import TestCase
from uuid import uuid4

from app import crear_app
from inventario import Inventario, ahora_local
from modelos import ErrorInventario
from repositorio import RepositorioSQLite


class PruebasSQLiteWeb(TestCase):
    def setUp(self):
        self.db = Path(__file__).with_name("datos") / f"prueba-{uuid4().hex}.sqlite3"
        self.addCleanup(self.db.unlink, missing_ok=True)
        self.app = crear_app(self.db)
        self.app.testing = True
        self.cliente = self.app.test_client()
        self.inventario = self.app.extensions["inventario"]

    def test_alta_movimiento_y_reapertura(self):
        producto = dict(codigo="SKU", nombre="Filamento", categoria="Filamentos",
                        stock_inicial=12, meses_cobertura=2)
        self.assertEqual(self.cliente.post("/api/productos", json=producto).status_code, 201)
        duplicado = self.cliente.post("/api/productos", json=producto)
        self.assertEqual((duplicado.status_code, duplicado.json["campo"]), (422, "codigo"))
        movimiento = dict(codigo_producto="SKU", tipo="salida", cantidad=15,
                          motivo="Venta", fecha=ahora_local().date().isoformat(), nota="Prueba")
        rechazo = self.cliente.post("/api/movimientos", json=movimiento)
        self.assertEqual((rechazo.status_code, rechazo.json["campo"]), (422, "cantidad"))
        self.assertEqual(self.inventario.obtener_producto("SKU").stock_actual, 12)
        movimiento["cantidad"] = 2
        guardado = self.cliente.post("/api/movimientos", json=movimiento)
        self.assertEqual((guardado.status_code, guardado.json["stock_fisico"]), (201, 10))
        restaurado = Inventario(RepositorioSQLite(self.db))
        self.assertEqual(restaurado.obtener_producto("SKU").stock_actual, 10)
        self.assertEqual([m.nota for m in restaurado.listar_movimientos()], ["Prueba"])
        for ruta in ("/", "/productos", "/productos/nuevo", "/movimientos"):
            self.assertEqual(self.cliente.get(ruta).status_code, 200)

    def test_recepcion_sqlite_conserva_la_proyeccion(self):
        self.inventario.registrar_producto("SKU", "Filamento", "Filamentos", 12, 2)
        pedido = self.inventario.registrar_pedido_pendiente("SKU", 8)
        self.assertEqual(self.inventario.recibir_pedido(pedido.numero, 3), 15)
        self.assertEqual(self.inventario.obtener_pedido(pedido.numero).cantidad_pendiente, 5)
        self.assertEqual(self.inventario.recibir_pedido(pedido.numero, 5), 20)
        with self.assertRaises(ErrorInventario):
            self.inventario.recibir_pedido(pedido.numero, 1)
        restaurado = Inventario(RepositorioSQLite(self.db))
        self.assertEqual(restaurado.calcular_stock_proyectado("SKU"), 20)
        self.assertEqual(restaurado.obtener_pedido(pedido.numero).cantidad_pendiente, 0)
        self.assertEqual([m.cantidad for m in restaurado.listar_movimientos()], [3, 5])

    def test_dos_salidas_no_pueden_descontar_el_mismo_stock(self):
        self.inventario.registrar_producto("SKU", "Filamento", "Filamentos", 12, 2)

        def retirar():
            try:
                self.inventario.registrar_movimiento("SKU", "salida", 8, "Venta")
                return True
            except ErrorInventario:
                return False

        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            tareas = [ejecutor.submit(retirar) for _ in range(2)]
            self.assertCountEqual([tarea.result() for tarea in tareas], [True, False])
        self.assertEqual(self.inventario.obtener_producto("SKU").stock_actual, 4)
        self.assertEqual(len(self.inventario.listar_movimientos()), 1)

    def test_demo_se_crea_una_vez_y_reproduce_el_caso_de_los_mockups(self):
        for _ in range(2):
            app_demo = crear_app(self.db, demo=True)
            inventario = app_demo.extensions["inventario"]
            self.assertEqual(len(inventario.listar_pedidos()), 4)
            datos = inventario.calcular_reposicion("FIL-014")
            self.assertEqual(
                [datos[k] for k in ("stock_fisico", "unidades_pendientes", "stock_proyectado", "reposicion_sugerida")],
                [12, 8, 20, 10],
            )
