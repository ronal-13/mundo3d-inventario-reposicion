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

    def datos_vista(self, **filtros):
        respuesta = self.client.get("/reporte", query_string=filtros)
        self.assertEqual(respuesta.status_code, 200)
        html = respuesta.get_data(as_text=True)
        bloque = re.search(r'<script id="datos-vista" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(bloque)
        return html, json.loads(bloque.group(1))

    def filas_csv(self, **filtros):
        respuesta = self.client.get("/reporte/exportar", query_string=filtros)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.mimetype, "text/csv")
        self.assertIn('filename="reporte-inventario.csv"', respuesta.headers["Content-Disposition"])
        contenido = respuesta.get_data(as_text=True).lstrip("\ufeff")
        return list(csv.DictReader(io.StringIO(contenido)))

    def test_vista_reporte_muestra_tarjetas_y_columnas(self):
        html, datos = self.datos_vista()
        self.assertIn('id="titulo-reporte">Reporte de inventario', html)
        for elemento in ("total-fisico", "total-pendiente", "total-proyectado", "total-pedir"):
            self.assertIn(f'id="{elemento}"', html)
        for columna in ("Almacén", "En camino", "Tendrás", "Ventas/mes", "Objetivo", "Pedir", "Estado"):
            self.assertIn(columna, html)
        self.assertEqual(datos["resumen"], {"fisico": 132, "pendiente": 342, "proyectado": 474, "pedir": 75})
        self.assertEqual(datos["totales_visibles"], datos["resumen"])
        self.assertNotIn("en preparación", html.lower())

    def test_exportacion_csv_respeta_categoria_y_estado(self):
        filtros = {"categoria": "Filamentos", "estado": "En camino"}
        html, datos = self.datos_vista(**filtros)
        self.assertIn("Categoría: Filamentos · Estado: En camino", html)
        self.assertEqual(datos["resumen"]["fisico"], 132)
        self.assertEqual(datos["totales_visibles"], {"fisico": 63, "pendiente": 332, "proyectado": 395, "pedir": 10})
        codigos = [f["codigo"] for f in datos["filas"]]
        self.assertCountEqual(codigos, ("FIL-009", "FIL-014", "FIL-038"))
        self.assertEqual([f["Código"] for f in self.filas_csv(**filtros)], codigos)

    def test_vista_y_csv_filtran_categorias_con_distintas_mayusculas(self):
        inventario = self.app.extensions["inventario"]
        inventario.registrar_producto("QA-01", "Primero", "Prueba", 1, 2)
        inventario.registrar_producto("QA-02", "Segundo", "prueba", 2, 2)
        filtros = {"categoria": "PRUEBA", "estado": "disponible"}
        _, datos = self.datos_vista(**filtros)
        codigos = [f["codigo"] for f in datos["filas"]]
        self.assertCountEqual(codigos, ("QA-01", "QA-02"))
        self.assertEqual([f["Código"] for f in self.filas_csv(**filtros)], codigos)
        self.assertEqual(sum(c.casefold() == "prueba" for c in datos["categorias"]), 1)

    def test_filtro_sin_coincidencias_muestra_pie_en_cero_y_no_exporta_filas(self):
        filtros = {"categoria": "Accesorios", "estado": "En camino"}
        html, datos = self.datos_vista(**filtros)
        self.assertIn('id="reporte-vacio"', html)
        self.assertEqual(datos["filas"], [])
        self.assertEqual(datos["totales_visibles"], {"fisico": 0, "pendiente": 0, "proyectado": 0, "pedir": 0})
        self.assertEqual(self.filas_csv(**filtros), [])

    def test_proyectado_se_conserva_despues_de_recibir_pedido(self):
        inventario = self.app.extensions["inventario"]
        pedido = next(p for p in inventario.listar_pedidos() if p.codigo_producto == "FIL-014" and p.cantidad_pendiente == 8)
        campos = (
            "stock_fisico", "unidades_pendientes", "stock_proyectado", "promedio_mensual_ventas",
            "stock_objetivo", "unidades_para_pedir",
        )
        for recibir, esperados in ((0, (12, 8, 20, 15, 30, 10)),
                                   (3, (15, 5, 20, 15, 30, 10)),
                                   (5, (20, 0, 20, 15, 30, 10))):
            with self.subTest(recibir=recibir):
                if recibir:
                    respuesta = self.client.post(
                        f"/api/pedidos/{pedido.numero}/recepciones", json={"cantidad_recibida": recibir},
                    )
                    self.assertEqual(respuesta.status_code, 200)
                _, datos = self.datos_vista(categoria="Filamentos")
                fila = next(f for f in datos["filas"] if f["codigo"] == "FIL-014")
                self.assertEqual(tuple(fila[campo] for campo in campos), esperados)


if __name__ == "__main__":
    unittest.main()
