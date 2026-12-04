"""Vista y exportación del reporte consolidado de inventario."""

from flask import Blueprint, request

from inventario import ahora_local
from modulos import descargar_csv, inventario_actual, mostrar_vista

bp = Blueprint("reporte", __name__)
COLUMNAS = (
    ("codigo", "Código"),
    ("nombre", "Producto"),
    ("categoria", "Categoría"),
    ("stock_fisico", "Almacén"),
    ("unidades_pendientes", "En camino"),
    ("stock_proyectado", "Proyectado"),
    ("promedio_mensual_ventas", "Ventas por mes"),
    ("stock_objetivo", "Objetivo"),
    ("unidades_para_pedir", "Pedir"),
    ("estado", "Estado"),
)


def _filtrar(filas, categoria="", estado=""):
    categoria = categoria.strip().casefold()
    estado = estado.strip().casefold()
    return [
        fila for fila in filas
        if (not categoria or fila["categoria"].casefold() == categoria)
        and (not estado or fila["estado"].casefold() == estado)
    ]


def _resumen(filas):
    return {
        "fisico": sum(f["stock_fisico"] for f in filas),
        "pendiente": sum(f["unidades_pendientes"] for f in filas),
        "proyectado": sum(f["stock_proyectado"] for f in filas),
        "pedir": sum(f["unidades_para_pedir"] for f in filas),
    }


@bp.get("/reporte")
def reporte():
    consulta = ahora_local()
    estado = inventario_actual().estado_inventario(consulta.date())
    filas, _, _ = estado
    datos = {
        "filas": filas,
        "categorias": sorted({f["categoria"] for f in filas}, key=str.casefold),
        "estados": sorted({f["estado"] for f in filas}, key=str.casefold),
        "resumen": _resumen(filas),
        "consulta": consulta.isoformat(timespec="minutes"),
        "fecha_consulta": consulta.strftime("%d/%m/%Y"),
    }
    return mostrar_vista(
        "reporte", "reporte.html", datos, script="modulos/reporte.js", estado=estado,
    )


@bp.get("/reporte/exportar")
def exportar():
    filas = inventario_actual().reporte_consolidado()
    filtradas = _filtrar(filas, request.args.get("categoria", ""), request.args.get("estado", ""))
    return descargar_csv(
        "reporte-inventario", [titulo for _, titulo in COLUMNAS],
        ([fila[campo] for campo, _ in COLUMNAS] for fila in filtradas),
    )
