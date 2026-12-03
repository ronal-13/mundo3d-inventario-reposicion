"""Rutas web para pedidos pendientes y confirmación de recepciones."""

from datetime import date

from flask import Blueprint, jsonify, request

from inventario import ahora_local
from modelos import ErrorInventario
from modulos import cuerpo_json, descargar_csv, inventario_actual, mostrar_vista, texto

bp = Blueprint("pendientes", __name__)


def estado_pedido(pedido, hoy):
    if pedido.cantidad_pendiente == 0:
        return "Recibido"
    if pedido.llegada is not None and pedido.llegada < hoy:
        return "Retrasado"
    return "En camino"


def pedido_json(pedido, producto=None, hoy=None):
    hoy = hoy or ahora_local().date()
    recibida = pedido.cantidad_total - pedido.cantidad_pendiente
    datos = {
        "numero": pedido.numero,
        "codigo_producto": pedido.codigo_producto,
        "codigo": pedido.codigo_producto,
        "cantidad_total": pedido.cantidad_total,
        "cantidad_pendiente": pedido.cantidad_pendiente,
        "cantidad_recibida": recibida,
        "proveedor": pedido.proveedor,
        "llegada": pedido.llegada.isoformat() if pedido.llegada else None,
        "estado": estado_pedido(pedido, hoy),
    }
    if producto is not None:
        datos["nombre"] = producto["nombre"]
        datos["categoria"] = producto["categoria"]
        datos["stock_fisico"] = producto["stock_fisico"]
    return datos


def armar_datos_pendientes():
    estado = inventario_actual().estado_inventario()
    filas, pedidos, _ = estado
    hoy = ahora_local().date()
    indice = {f["codigo"]: f for f in filas}
    lista_pedidos = [pedido_json(p, indice.get(p.codigo_producto), hoy) for p in pedidos]
    datos = {
        "productos": filas,
        "pedidos": lista_pedidos,
        "hoy": hoy.isoformat(),
        "unidades_en_camino": sum(p.cantidad_pendiente for p in pedidos),
        "pedidos_abiertos": sum(p.cantidad_pendiente > 0 for p in pedidos),
    }
    return estado, datos


@bp.get("/pendientes")
def pendientes():
    estado, datos = armar_datos_pendientes()
    filtro = request.args.get("estado", "todos")
    datos["filtro"] = filtro if filtro in ("todos", "retrasados", "recibidos") else "todos"
    datos["pedidos"].sort(key=lambda p: (p["llegada"] is None, p["llegada"] or "", p["numero"]))

    recibio = request.args.get("recibido", type=int)
    anoto = request.args.get("anotado", type=int)
    confirmacion = next((p for p in datos["pedidos"] if p["numero"] == (recibio or anoto)), None)
    if confirmacion:
        accion = "Recepción registrada" if recibio else "Pedido anotado"
        datos["mensaje"] = f"{accion} en PED-{confirmacion['numero']:04d}."

    return mostrar_vista(
        "pendientes", "pendientes.html", datos, script="modulos/pendientes.js", estado=estado,
    )


@bp.get("/api/pedidos")
def listar_pedidos():
    _, datos = armar_datos_pendientes()
    return jsonify(datos)


@bp.post("/api/pedidos")
def anotar_pedido():
    datos = cuerpo_json()
    codigo_producto = texto(datos, "codigo_producto", 40)
    proveedor = "" if datos.get("proveedor") is None else texto(datos, "proveedor", 120)
    llegada_texto = "" if datos.get("llegada") is None else texto(datos, "llegada", 10)
    if llegada_texto:
        try:
            llegada = date.fromisoformat(llegada_texto)
        except ValueError:
            raise ErrorInventario("Ingresa una fecha de llegada válida.", "llegada") from None
    else:
        llegada = None

    inventario = inventario_actual()
    pedido = inventario.registrar_pedido_pendiente(
        codigo_producto, datos.get("cantidad"), proveedor=proveedor, llegada=llegada,
    )
    producto = inventario.calcular_reposicion(pedido.codigo_producto)
    return jsonify(pedido_json(pedido, producto)), 201


@bp.post("/api/pedidos/<int:numero>/recepciones")
def confirmar_recepcion(numero):
    datos = cuerpo_json()
    cantidad_recibida = datos.get("cantidad_recibida")
    if isinstance(cantidad_recibida, bool) or not isinstance(cantidad_recibida, int) or cantidad_recibida <= 0:
        raise ErrorInventario("La cantidad recibida debe ser un entero mayor que cero.", "cantidad_recibida")

    inventario = inventario_actual()
    saldo = inventario.recibir_pedido(numero, cantidad_recibida)
    pedido = inventario.obtener_pedido(numero)
    producto = inventario.calcular_reposicion(pedido.codigo_producto)
    return jsonify(stock_fisico=saldo, pedido=pedido_json(pedido, producto)), 200


@bp.get("/pendientes/exportar")
def exportar():
    _, datos = armar_datos_pendientes()
    columnas = (
        "numero", "codigo_producto", "nombre", "proveedor",
        "cantidad_total", "cantidad_recibida", "cantidad_pendiente", "llegada", "estado",
    )
    filas = (["" if p.get(c) is None else p.get(c) for c in columnas] for p in datos["pedidos"])
    return descargar_csv("pendientes", columnas, filas)
