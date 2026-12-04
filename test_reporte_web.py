"""Pruebas de la vista, filtros y exportación del Reporte (HU08)."""

import csv
import io
import json
import re
import unittest
from pathlib import Path
from uuid import uuid4

from app import crear_app


class TestReporteWeb(unittest.TestCase):
    def setUp(self):
        self.ruta_db = Path(__file__).with_name("datos") / f"prueba-reporte-{uuid4().hex}.sqlite3"
        self.addCleanup(self.ruta_db.unlink, missing_ok=True)
        self.app = crear_app(self.ruta_db, demo=True)
        self.app.testing = True
        self.client = self.app.test_client()

    def datos_vista(self):
        respuesta = self.client.get("/reporte")
        self.assertEqual(respuesta.status_code, 200)
        html = respuesta.get_data(as_text=True)
        bloque = re.search(r'<script id="datos-vista" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(bloque)
        return html, json.loads(bloque.group(1))

    def test_vista_reporte_muestra_tarjetas_y_columnas(self):
        html, datos = self.datos_vista()
        self.assertIn('id="titulo-reporte">Reporte de inventario', html)
        for elemento in ("total-fisico", "total-pendiente", "total-proyectado", "total-pedir"):
            self.assertIn(f'id="{elemento}"', html)
        for columna in ("Almacén", "En camino", "Proyectado", "Ventas/mes", "Objetivo", "Pedir", "Estado"):
            self.assertIn(columna, html)
        self.assertEqual(datos["resumen"]["fisico"], sum(f["stock_fisico"] for f in datos["filas"]))
        self.assertEqual(datos["resumen"]["proyectado"], datos["resumen"]["fisico"] + datos["resumen"]["pendiente"])
        self.assertNotIn("en preparación", html.lower())

    def test_exportacion_csv_respeta_categoria_y_estado(self):
        _, datos = self.datos_vista()
        fila = datos["filas"][0]
        respuesta = self.client.get("/reporte/exportar", query_string={"categoria": fila["categoria"], "estado": fila["estado"]})
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("text/csv", respuesta.content_type)
        contenido = respuesta.get_data(as_text=True).lstrip("\ufeff")
        registros = list(csv.DictReader(io.StringIO(contenido)))
        self.assertTrue(registros)
        self.assertTrue(all(r["Categoría"] == fila["categoria"] and r["Estado"] == fila["estado"] for r in registros))

    def test_filtro_sin_coincidencias_exporta_solo_encabezado(self):
        respuesta = self.client.get("/reporte/exportar", query_string={"categoria": "categoria-inexistente"})
        contenido = respuesta.get_data(as_text=True).lstrip("\ufeff")
        registros = list(csv.reader(io.StringIO(contenido)))
        self.assertEqual(len(registros), 1)

    def test_proyectado_se_conserva_despues_de_recibir_pedido(self):
        inventario = self.app.extensions["inventario"]
        antes = inventario.calcular_reposicion("FIL-014")
        self.assertEqual(antes["stock_fisico"], 12)
        self.assertEqual(antes["unidades_pendientes"], 8)
        self.assertEqual(antes["stock_proyectado"], 20)
        pedido = next(p for p in inventario.listar_pedidos() if p.codigo_producto == "FIL-014" and p.cantidad_pendiente == 8)
        inventario.recibir_pedido(pedido.numero, 8)
        despues = inventario.calcular_reposicion("FIL-014")
        self.assertEqual(despues["stock_fisico"], 20)
        self.assertEqual(despues["unidades_pendientes"], 0)
        self.assertEqual(despues["stock_proyectado"], 20)
        respuesta = self.client.get("/reporte")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(b"FIL-014", respuesta.data)


if __name__ == "__main__":
    unittest.main()
