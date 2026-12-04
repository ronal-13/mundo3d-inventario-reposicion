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


def _filtros_activos():
    return {campo: request.args.get(campo, "").strip() for campo in ("categoria", "estado")}


def _filtrar(filas, filtros):
    categoria = filtros["categoria"].casefold()
    estado = filtros["estado"].casefold()
    return [
        fila for fila in filas
        if (not categoria or fila["categoria"].casefold() == categoria)
        and (not estado or fila["estado"].casefold() == estado)
    ]


def _opciones(filas, campo, seleccion):
    opciones = {}
    for fila in filas:
        valor = fila[campo]
        opciones.setdefault(valor.casefold(), valor)
    if seleccion:
        opciones.setdefault(seleccion.casefold(), seleccion)
    return sorted(opciones.values(), key=str.casefold)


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
    filtros = _filtros_activos()
    visibles = _filtrar(filas, filtros)
    datos = {
        "filas": visibles,
        "filtros": filtros,
        "categorias": _opciones(filas, "categoria", filtros["categoria"]),
        "estados": _opciones(filas, "estado", filtros["estado"]),
        "resumen": _resumen(filas),
        "totales_visibles": _resumen(visibles),
        "consulta": consulta.date().isoformat(),
        "fecha_consulta": consulta.strftime("%d/%m/%Y"),
    }
    return mostrar_vista(
        "reporte", "reporte.html", datos, script="modulos/reporte.js", estado=estado,
    )


@bp.get("/reporte/exportar")
def exportar():
    filas = inventario_actual().reporte_consolidado()
    filtradas = _filtrar(filas, _filtros_activos())
    return descargar_csv(
        "reporte-inventario", [titulo for _, titulo in COLUMNAS],
        ([fila[campo] for campo, _ in COLUMNAS] for fila in filtradas),
    )
