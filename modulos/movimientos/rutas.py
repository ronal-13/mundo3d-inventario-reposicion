"""Registro de entradas y salidas e historial del inventario."""

from datetime import date

from flask import Blueprint, jsonify

from inventario import ahora_local
from modelos import ErrorInventario
from modulos import cuerpo_json, descargar_csv, inventario_actual, mostrar_vista, movimiento_json, texto

bp = Blueprint("movimientos", __name__)


@bp.get("/movimientos")
def movimientos():
    estado = inventario_actual().estado_inventario(historial=True)
    filas, _, historial = estado
    indice = {f["codigo"]: f for f in filas}
    datos = {
        "productos": filas, "hoy": ahora_local().date().isoformat(),
        "historial": [movimiento_json(m, indice) for m in sorted(
            reversed(historial), key=lambda m: (m.fecha, m.hora), reverse=True
        )],
    }
    return mostrar_vista(
        "movimientos", "movimientos.html", datos, script="modulos/movimientos.js", estado=estado,
    )


@bp.post("/api/movimientos")
def registrar():
    datos = cuerpo_json()
    fecha = texto(datos, "fecha", 10)
    try:
        fecha_movimiento = date.fromisoformat(fecha)
        if fecha_movimiento > ahora_local().date():
            raise ValueError
    except ValueError:
        raise ErrorInventario("Ingresa una fecha válida hasta el día de hoy.", "fecha") from None
    saldo = inventario_actual().registrar_movimiento(
        texto(datos, "codigo_producto", 40), texto(datos, "tipo", 12), datos.get("cantidad"),
        texto(datos, "motivo", 80), fecha_movimiento, nota=texto(datos, "nota", 400),
    )
    return jsonify(stock_fisico=saldo), 201


@bp.get("/movimientos/exportar")
def exportar():
    filas, _, movimientos = inventario_actual().estado_inventario(historial=True)
    indice = {f["codigo"]: f for f in filas}
    columnas = ("tipo", "codigo", "nombre", "cantidad", "motivo", "fecha", "hora", "nota")
    datos = (movimiento_json(m, indice) for m in reversed(movimientos))
    return descargar_csv("movimientos", columnas, ([m[c] for c in columnas] for m in datos))
