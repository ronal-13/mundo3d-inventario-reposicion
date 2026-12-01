"""Utilidades de la interfaz compartidas por cada módulo web."""

import csv
import io

from flask import Response, current_app, render_template, request

from modelos import ErrorInventario

MENU = {
    "panel": ("Panel", "/", "▦", "Almacén"),
    "productos": ("Productos", "/productos", "◇", "Almacén"),
    "movimientos": ("Movimientos", "/movimientos", "⇄", "Almacén"),
    "pendientes": ("Pendientes", "/pendientes", "▤", "Almacén"),
    "reposicion": ("Reposición", "/reposicion", "⟳", "Compras"),
    "reporte": ("Reporte", "/reporte", "▧", "Compras"),
}


def inventario_actual():
    return current_app.extensions["inventario"]


def mostrar_vista(modulo, vista, datos, *, titulo=None, script=None, estado=None):
    if estado is None:
        filas, pedidos, _ = inventario_actual().estado_inventario()
    else:
        filas, pedidos, _ = estado
    return render_template(
        "base.html", modulo=modulo, vista=vista, datos=datos, menu=MENU,
        titulo=titulo or MENU[modulo][0], script=script, demo=current_app.config["DEMO"],
        pendientes=sum(p.cantidad_pendiente > 0 for p in pedidos),
        por_reponer=sum(f["reposicion_sugerida"] > 0 for f in filas),
    )


def cuerpo_json():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ErrorInventario("Envía los datos como un objeto JSON.")
    return datos


def texto(datos, campo, limite):
    valor = datos.get(campo, "")
    if not isinstance(valor, str) or len(valor) > limite:
        raise ErrorInventario(f"Usa texto de hasta {limite} caracteres.", campo)
    return valor.strip()


def movimiento_json(movimiento, productos):
    from modelos import Salida

    producto = productos[movimiento.codigo_producto]
    return {
        "codigo": producto["codigo"], "nombre": producto["nombre"], "categoria": producto["categoria"],
        "tipo": "salida" if isinstance(movimiento, Salida) else "entrada",
        "cantidad": movimiento.cantidad, "motivo": movimiento.motivo,
        "fecha": movimiento.fecha.isoformat(), "hora": movimiento.hora, "nota": movimiento.nota,
    }


def descargar_csv(nombre, encabezado, filas):
    def celda(valor):
        if isinstance(valor, str) and valor.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + valor
        return valor

    salida = io.StringIO()
    salida.write("\ufeff")
    escritor = csv.writer(salida)
    escritor.writerow(encabezado)
    escritor.writerows([celda(v) for v in fila] for fila in filas)
    return Response(
        salida.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{nombre}.csv"'},
    )
