"""Catálogo, alta y datos del panel lateral."""

from flask import Blueprint, jsonify

from modulos import cuerpo_json, descargar_csv, inventario_actual, mostrar_vista, movimiento_json, texto

bp = Blueprint("productos", __name__)
CATEGORIAS_BASE = ("Filamentos", "Resinas", "Impresoras", "Accesorios", "Repuestos", "Otros")


@bp.get("/productos")
def productos():
    estado = inventario_actual().estado_inventario(historial=True)
    filas, _, movimientos = estado
    indice = {f["codigo"]: f for f in filas}
    historial = {}
    for m in sorted(reversed(movimientos), key=lambda m: (m.fecha, m.hora), reverse=True):
        items = historial.setdefault(m.codigo_producto, [])
        if len(items) < 4:
            items.append(movimiento_json(m, indice))
    return mostrar_vista(
        "productos", "productos.html", {"productos": filas, "historial": historial},
        script="modulos/productos.js", estado=estado,
    )


@bp.get("/productos/nuevo")
def nuevo():
    estado = inventario_actual().estado_inventario()
    categorias = sorted(set(CATEGORIAS_BASE) | {f["categoria"] for f in estado[0]})
    datos = {"categorias": categorias, "codigos": [f["codigo"] for f in estado[0]]}
    return mostrar_vista(
        "productos", "nuevo.html", datos, titulo="Nuevo producto",
        script="modulos/nuevo.js", estado=estado,
    )


@bp.post("/api/productos")
def registrar():
    datos = cuerpo_json()
    producto = inventario_actual().registrar_producto(
        texto(datos, "codigo", 40), texto(datos, "nombre", 160), texto(datos, "categoria", 60),
        datos.get("stock_inicial"), datos.get("meses_cobertura"),
    )
    return jsonify(codigo=producto.codigo), 201


@bp.get("/productos/exportar")
def exportar():
    columnas = ("codigo", "nombre", "categoria", "stock_fisico", "unidades_pendientes",
                "stock_proyectado", "estado")
    return descargar_csv(
        "productos", columnas,
        ([f[c] for c in columnas] for f in inventario_actual().reporte_consolidado()),
    )
