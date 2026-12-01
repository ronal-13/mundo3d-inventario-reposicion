"""Pruebas de los métodos principales de Mundo 3D usando unittest."""

import unittest
from datetime import date

from main import Entrada, ErrorInventario, Inventario, Movimiento, Salida


class PruebasInventario(unittest.TestCase):
    def setUp(self):
        self.inventario = Inventario()
        self.inventario.registrar_producto(
            "PLA-NEG", "Filamento PLA Negro", "Filamentos", 12, 2
        )

    def test_registrar_producto(self):
        producto = self.inventario.obtener_producto("PLA-NEG")
        self.assertEqual(producto.stock_actual, 12)
        self.assertEqual(producto.nombre, "Filamento PLA Negro")

    def test_rechazar_codigo_duplicado(self):
        with self.assertRaises(ErrorInventario):
            self.inventario.registrar_producto("PLA-NEG", "Otro", "Filamentos", 5, 1)

    def test_rechazar_datos_obligatorios_vacios(self):
        with self.assertRaises(ErrorInventario):
            self.inventario.registrar_producto("", "Otro", "Filamentos", 5, 1)

    def test_buscar_por_nombre_y_categoria(self):
        self.assertEqual(len(self.inventario.buscar_productos("negro")), 1)
        self.assertEqual(len(self.inventario.buscar_productos("filamentos")), 1)

    def test_busqueda_sin_resultados(self):
        self.assertEqual(len(self.inventario.buscar_productos("resina")), 0)

    def test_entrada_incrementa_stock(self):
        nuevo_stock = self.inventario.registrar_movimiento(
            "PLA-NEG", "entrada", 5, "Compra"
        )
        self.assertEqual(nuevo_stock, 17)

    def test_salida_descuenta_stock(self):
        nuevo_stock = self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 4, "Venta"
        )
        self.assertEqual(nuevo_stock, 8)

    def test_strategy_selecciona_entrada_y_salida(self):
        self.inventario.registrar_movimiento("PLA-NEG", "entrada", 5, "Compra")
        self.inventario.registrar_movimiento("PLA-NEG", "salida", 2, "Venta")
        self.assertIsInstance(self.inventario.movimientos[0], Entrada)
        self.assertIsInstance(self.inventario.movimientos[1], Salida)
        self.assertEqual(self.inventario.obtener_producto("PLA-NEG").stock_actual, 15)

    def test_rechazar_tipo_de_movimiento_no_valido(self):
        with self.assertRaises(ErrorInventario):
            self.inventario.registrar_movimiento("PLA-NEG", "otro", 2, "Prueba")

    def test_rechazar_salida_mayor_al_stock(self):
        with self.assertRaises(ErrorInventario):
            self.inventario.registrar_movimiento("PLA-NEG", "salida", 13, "Venta")
        self.assertEqual(self.inventario.obtener_producto("PLA-NEG").stock_actual, 12)

    def test_rechazar_cantidad_cero(self):
        with self.assertRaises(ErrorInventario):
            self.inventario.registrar_movimiento("PLA-NEG", "entrada", 0, "Compra")

    def test_clase_movimiento_es_abstracta(self):
        with self.assertRaises(TypeError):
            Movimiento("PLA-NEG", 2, "Prueba")

    def test_stock_proyectado_incluye_pendientes(self):
        self.inventario.registrar_pedido_pendiente("PLA-NEG", 8)
        self.assertEqual(self.inventario.calcular_stock_proyectado("PLA-NEG"), 20)
        self.assertEqual(self.inventario.obtener_producto("PLA-NEG").stock_actual, 12)

    def test_recepcion_parcial_actualiza_stock_y_pendiente(self):
        pedido = self.inventario.registrar_pedido_pendiente("PLA-NEG", 8)
        self.inventario.recibir_pedido(pedido.numero, 3)
        self.assertEqual(self.inventario.obtener_producto("PLA-NEG").stock_actual, 15)
        self.assertEqual(pedido.cantidad_pendiente, 5)
        self.assertEqual(self.inventario.calcular_stock_proyectado("PLA-NEG"), 20)

    def test_recepcion_completa_deja_pendiente_en_cero(self):
        pedido = self.inventario.registrar_pedido_pendiente("PLA-NEG", 8)
        self.inventario.recibir_pedido(pedido.numero, 8)
        self.assertEqual(pedido.cantidad_pendiente, 0)
        self.assertEqual(self.inventario.obtener_producto("PLA-NEG").stock_actual, 20)

    def test_rechazar_recepcion_mayor_a_pendiente(self):
        pedido = self.inventario.registrar_pedido_pendiente("PLA-NEG", 8)
        with self.assertRaises(ErrorInventario):
            self.inventario.recibir_pedido(pedido.numero, 9)
        self.assertEqual(self.inventario.obtener_producto("PLA-NEG").stock_actual, 12)
        self.assertEqual(pedido.cantidad_pendiente, 8)

    def test_rechazar_pedido_inexistente(self):
        with self.assertRaises(ErrorInventario):
            self.inventario.recibir_pedido(99, 1)

    def test_promedio_usa_tres_meses_completos_y_solo_ventas(self):
        # Fecha de referencia: 1 de diciembre de 2026. Período: septiembre-noviembre.
        self.inventario.registrar_movimiento("PLA-NEG", "entrada", 75, "Compra")
        self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 30, "Venta", date(2026, 9, 10)
        )
        self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 15, "Venta", date(2026, 10, 10)
        )
        self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 15, "Merma", date(2026, 10, 12)
        )
        self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 15, "Venta", date(2026, 12, 2)
        )
        promedio = self.inventario.calcular_promedio_mensual_ventas(
            "PLA-NEG", date(2026, 12, 1)
        )
        self.assertEqual(promedio, 15)

    def test_merma_no_se_considera_venta(self):
        self.inventario.registrar_movimiento("PLA-NEG", "entrada", 5, "Compra")
        self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 5, "Merma", date(2026, 10, 10)
        )
        promedio = self.inventario.calcular_promedio_mensual_ventas(
            "PLA-NEG", date(2026, 12, 1)
        )
        self.assertEqual(promedio, 0)

    def test_calculo_de_reposicion_segun_regla_del_proyecto(self):
        self.inventario.registrar_pedido_pendiente("PLA-NEG", 8)
        self.inventario.registrar_movimiento("PLA-NEG", "entrada", 45, "Compra")
        self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 45, "Venta", date(2026, 9, 10)
        )
        resultado = self.inventario.calcular_reposicion("PLA-NEG", date(2026, 12, 1))
        # Promedio 15; objetivo 30; proyectado 20; reposición sugerida 10.
        self.assertEqual(resultado["promedio_mensual_ventas"], 15)
        self.assertEqual(resultado["stock_objetivo"], 30)
        self.assertEqual(resultado["stock_proyectado"], 20)
        self.assertEqual(resultado["reposicion_sugerida"], 10)

    def test_reposicion_nunca_es_negativa(self):
        resultado = self.inventario.calcular_reposicion("PLA-NEG", date(2026, 12, 1))
        self.assertEqual(resultado["reposicion_sugerida"], 0)

    def test_reporte_consolidado_y_lista_por_reponer(self):
        self.inventario.registrar_movimiento("PLA-NEG", "entrada", 45, "Compra")
        self.inventario.registrar_movimiento(
            "PLA-NEG", "salida", 45, "Venta", date(2026, 9, 10)
        )
        self.assertEqual(len(self.inventario.listar_productos_por_reponer(date(2026, 12, 1))), 1)
        self.assertEqual(len(self.inventario.reporte_consolidado(date(2026, 12, 1))), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
