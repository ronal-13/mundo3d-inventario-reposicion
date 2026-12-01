"""Datos ficticios para mostrar los tres módulos con un inventario coherente."""

from collections import Counter
from datetime import timedelta

from inventario import Inventario, ahora_local


def cargar_demo(repositorio):
    fecha = ahora_local().date()
    inventario = Inventario()
    catalogo = [
        ("FIL-014", "Filamento PLA 1 kg · Negro", "Filamentos", 12, 15),
        ("FIL-022", "Filamento PETG 1 kg · Azul", "Filamentos", 5, 10),
        ("RES-005", "Resina estándar 1 L · Gris", "Resinas", 3, 10),
        ("ACC-031", "Boquilla 0,4 mm · pack x5", "Accesorios", 2, 10),
        ("IMP-001", "Impresora 3D Ender-3 V3", "Impresoras", 14, 6),
        ("ACC-040", "Cama PEI flexible 235 mm", "Accesorios", 21, 8),
        ("FIL-031", "Filamento TPU 1 kg · Rojo", "Filamentos", 9, 4),
        ("FIL-009", "Filamento PLA 1 kg · Blanco", "Filamentos", 30, 12),
        ("FIL-027", "Filamento PLA 1 kg · Verde", "Filamentos", 4, 9),
        ("RES-009", "Resina transparente 1 L", "Resinas", 6, 6),
        ("ACC-052", "Correa GT2 · 2 m", "Accesorios", 5, 5),
        ("FIL-038", "Filamento ABS 1 kg · Gris", "Filamentos", 21, 9),
    ]
    recientes = [
        (6, "ACC-031", 10), (6, "ACC-031", -8), (5, "FIL-031", 9), (5, "FIL-031", -4),
        (4, "RES-005", 14), (4, "RES-005", -12), (3, "FIL-014", 21), (3, "FIL-014", -17),
        (2, "ACC-040", 9), (2, "ACC-040", -12), (1, "FIL-022", 23), (1, "FIL-022", -18),
        (0, "FIL-009", 8), (0, "FIL-014", -4),
    ]
    cambios = Counter({"FIL-014": 12})
    for _, codigo, cantidad in recientes:
        cambios[codigo] += cantidad
    inicio = inventario.primer_dia_hace_tres_meses(fecha)
    mes = inicio.year * 12 + inicio.month - 1

    for codigo, nombre, categoria, saldo, demanda in catalogo:
        # Una compra inicial permite registrar toda la muestra de ventas con stock suficiente.
        inicial = saldo - cambios[codigo]
        inventario.registrar_producto(codigo, nombre, categoria, inicial, 2)
        inventario.registrar_movimiento(codigo, "entrada", demanda * 3, "Compra", inicio)
        for i in range(3):
            anio, numero_mes = divmod(mes + i, 12)
            inventario.registrar_movimiento(
                codigo, "salida", demanda, "Venta", inicio.replace(year=anio, month=numero_mes + 1, day=3),
            )
    # Se confirma la primera entrega de FIL-014 antes de las salidas recientes.
    pedido = inventario.registrar_pedido_pendiente(
        "FIL-014", 20, proveedor="Proveedor Andino", llegada=fecha + timedelta(days=1),
    )
    inventario.recibir_pedido(pedido.numero, 12)
    for codigo, cantidad, proveedor, dias in [
        ("FIL-038", 24, "Plásticos Lima", -2), ("RES-005", 10, "Resinas del Perú", 8),
        ("FIL-009", 300, "Proveedor Andino", 15),
    ]:
        inventario.registrar_pedido_pendiente(
            codigo, cantidad, proveedor=proveedor, llegada=fecha + timedelta(days=dias),
        )
    for dias, codigo, cantidad in recientes:
        dia = fecha - timedelta(days=dias)
        tipo = "entrada" if cantidad > 0 else "salida"
        motivo = "Compra" if cantidad > 0 else ("Venta" if dia.month == fecha.month else "Merma")
        inventario.registrar_movimiento(codigo, tipo, abs(cantidad), motivo, dia)

    with repositorio.transaccion(escritura=True) as sesion:
        if sesion.listar_productos():
            return
        for producto in inventario.productos:
            sesion.insertar_producto(producto)
        for movimiento in inventario.movimientos:
            sesion.insertar_movimiento(movimiento)
        for pedido in inventario.pedidos:
            sesion.insertar_pedido(pedido)
