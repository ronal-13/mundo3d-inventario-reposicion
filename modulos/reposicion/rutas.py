"""Sugerencias de reposición y generación de pedidos pendientes."""

from flask import Blueprint, jsonify

from inventario import ahora_local
from modelos import ErrorInventario
from modulos import cuerpo_json, descargar_csv, inventario_actual, mostrar_vista, texto

bp = Blueprint("reposicion", __name__)


def _filas_a_reponer(filas):
    return [fila for fila in filas if fila["reposicion_sugerida"] > 0]


@bp.get("/reposicion")
def reposicion():
    consulta = ahora_local()
    estado = inventario_actual().estado_inventario(consulta.date())
    filas, _, _ = estado
    datos = {
        "productos": filas,
        "consulta": consulta.isoformat(timespec="minutes"),
        "hora_consulta": consulta.strftime("%H:%M"),
    }
    return mostrar_vista(
        "reposicion", "reposicion.html", datos, script="modulos/reposicion.js", estado=estado,
    )


@bp.post("/api/reposicion/pedidos")
def crear_pedidos():
    datos = cuerpo_json()
    items_raw = datos.get("items")
    if not isinstance(items_raw, list) or not items_raw:
        raise ErrorInventario("Selecciona al menos un producto para crear el pedido.", "items")

    items = []
    for fila in items_raw:
        if not isinstance(fila, dict):
            raise ErrorInventario("Cada elemento del lote debe ser un objeto válido.", "items")
        codigo = texto(fila, "codigo_producto", 40)
        cantidad = fila.get("cantidad")
        items.append({"codigo_producto": codigo, "cantidad": cantidad})

    creados = inventario_actual().registrar_pedidos_pendientes_lote(items)
    return jsonify(
        pedidos=[
            {
                "numero": pedido.numero,
                "codigo_producto": pedido.codigo_producto,
                "cantidad_total": pedido.cantidad_total,
                "cantidad_pendiente": pedido.cantidad_pendiente,
            }
            for pedido in creados
        ]
    ), 201


@bp.get("/reposicion/exportar")
def exportar():
    filas, _, _ = inventario_actual().estado_inventario()
    columnas = (
        "codigo",
        "nombre",
        "categoria",
        "stock_fisico",
        "unidades_pendientes",
        "stock_proyectado",
        "promedio_mensual_ventas",
        "meses_cobertura",
        "stock_objetivo",
        "reposicion_sugerida",
        "unidades_para_pedir",
    )
    sugerencias = _filas_a_reponer(filas)
    return descargar_csv("reposicion", columnas, ([f[c] for c in columnas] for f in sugerencias))
