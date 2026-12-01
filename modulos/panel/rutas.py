"""Vista de inicio y consolidados de movimientos recientes."""

from collections import Counter
from datetime import timedelta

from flask import Blueprint

from inventario import ahora_local
from modelos import Salida
from modulos import inventario_actual, mostrar_vista, movimiento_json

bp = Blueprint("panel", __name__)
DIAS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")
DIAS_LARGOS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


@bp.get("/")
def panel():
    ahora = ahora_local()
    hoy = ahora.date()
    dias = [hoy - timedelta(days=i) for i in range(6, -1, -1)]
    estado = inventario_actual().estado_inventario(hoy, historial=True, desde=dias[0])
    filas, pedidos, movimientos = estado
    productos = {fila["codigo"]: fila for fila in filas}
    ordenes = [p for p in pedidos if p.cantidad_pendiente > 0]
    ordenes.sort(key=lambda p: (p.llegada is None, p.llegada, p.numero))
    reposicion = [f for f in filas if f["reposicion_sugerida"] > 0]
    reposicion.sort(key=lambda f: (f["dias_cobertura"], -f["reposicion_sugerida"], f["nombre"]))
    entradas, salidas, registros_hoy = Counter(), Counter(), Counter()
    for m in movimientos:
        es_salida = isinstance(m, Salida)
        (salidas if es_salida else entradas)[m.fecha] += m.cantidad
        if m.fecha == hoy:
            registros_hoy["salidas" if es_salida else "entradas"] += 1
    maximo = max(1, *(entradas[d] for d in dias), *(salidas[d] for d in dias))
    grafica = [{
        "dia": DIAS[d.weekday()], "fecha": d.isoformat(), "entradas": entradas[d], "salidas": salidas[d],
        "alto_entradas": 100 * entradas[d] / maximo, "alto_salidas": 100 * salidas[d] / maximo,
    } for d in dias]
    fechas = []
    for pedido in ordenes[:3]:
        llegada = pedido.llegada
        dias_faltantes = (llegada - hoy).days if llegada else None
        if dias_faltantes is None:
            etiqueta, estilo = "Fecha por definir", ""
        elif dias_faltantes < 0:
            etiqueta, estilo = f"Retrasado {abs(dias_faltantes)} d", "danger"
        elif dias_faltantes <= 1:
            etiqueta, estilo = ("Llega hoy" if dias_faltantes == 0 else "Llega mañana"), "success"
        else:
            etiqueta, estilo = f"{llegada.day} {MESES[llegada.month - 1][:3]}", ""
        fechas.append({
            "nombre": productos[pedido.codigo_producto]["nombre"], "numero": f"PED-{pedido.numero:04d}",
            "etiqueta": etiqueta, "estilo": estilo,
        })
    recientes = sorted(
        (m for m in reversed(movimientos) if m.fecha <= hoy),
        key=lambda m: (m.fecha, m.hora), reverse=True,
    )[:4]
    datos = {
        "saludo": "Buenos días" if ahora.hour < 12 else "Buenas tardes" if ahora.hour < 19 else "Buenas noches",
        "fecha": f"{DIAS_LARGOS[hoy.weekday()].capitalize()} {hoy.day} de {MESES[hoy.month - 1]}",
        "productos": len(filas), "reposicion": len(reposicion), "pedidos": len(ordenes),
        "unidades": sum(p.cantidad_pendiente for p in ordenes),
        "sin_pedidos": sum(not f["unidades_pendientes"] for f in reposicion),
        "movimientos": sum(registros_hoy.values()), "entradas": registros_hoy["entradas"],
        "salidas": registros_hoy["salidas"], "grafica": grafica, "proximos": fechas,
        "requiere_accion": reposicion[:3], "recientes": [movimiento_json(m, productos) for m in recientes],
    }
    return mostrar_vista("panel", "panel.html", datos, estado=estado)
