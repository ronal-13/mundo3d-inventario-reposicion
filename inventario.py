"""Casos de uso y cálculos compartidos por la consola y el servidor."""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from math import ceil

from modelos import Entrada, ErrorInventario, PedidoPendiente, Producto, Salida
from repositorio import RepositorioMemoria

LIMA = timezone(timedelta(hours=-5))


def ahora_local():
    return datetime.now(LIMA)


class Inventario:
    def __init__(self, repositorio=None):
        self.repositorio = repositorio if repositorio is not None else RepositorioMemoria()

    @property
    def productos(self):
        return self.listar_productos()

    @property
    def movimientos(self):
        return self.listar_movimientos()

    @property
    def pedidos(self):
        return self.listar_pedidos()

    @staticmethod
    def _producto(sesion, codigo):
        producto = sesion.obtener_producto(codigo)
        if producto is None:
            raise ErrorInventario("No existe un producto con ese código.", "codigo_producto")
        return producto

    @staticmethod
    def _pedido(sesion, numero):
        pedido = sesion.obtener_pedido(numero)
        if pedido is None:
            raise ErrorInventario("No existe un pedido con ese número.")
        return pedido

    def registrar_producto(self, codigo, nombre, categoria, stock_inicial, meses_cobertura):
        producto = Producto(codigo, nombre, categoria, stock_inicial, meses_cobertura)
        with self.repositorio.transaccion(escritura=True) as sesion:
            if sesion.obtener_producto(producto.codigo):
                raise ErrorInventario("Ya existe un producto con ese código.", "codigo")
            sesion.insertar_producto(producto)
        return producto

    def buscar_productos(self, criterio):
        if not isinstance(criterio, str) or not criterio.strip():
            raise ErrorInventario("Ingrese un código, nombre o categoría para buscar.")
        criterio = criterio.strip().casefold()
        return [
            producto for producto in self.listar_productos()
            if any(criterio in campo.casefold()
                   for campo in (producto.codigo, producto.nombre, producto.categoria))
        ]

    def listar_productos(self):
        with self.repositorio.transaccion() as sesion:
            return sesion.listar_productos()

    def obtener_producto(self, codigo_producto):
        with self.repositorio.transaccion() as sesion:
            return self._producto(sesion, codigo_producto)

    @staticmethod
    def _aplicar(sesion, producto, movimiento):
        saldo = movimiento.aplicar(producto.stock_actual)
        sesion.actualizar_stock(producto, saldo)
        sesion.insertar_movimiento(movimiento)
        return saldo

    def registrar_movimiento(self, codigo_producto, tipo, cantidad, motivo, fecha_movimiento=None, *, nota=""):
        tipos = {"entrada": Entrada, "salida": Salida}
        clase = tipos.get(tipo.strip().lower()) if isinstance(tipo, str) else None
        if clase is None:
            raise ErrorInventario("El tipo debe ser Entrada o Salida.", "tipo")
        instante = ahora_local()
        if isinstance(fecha_movimiento, datetime):
            fecha_movimiento = fecha_movimiento.date()
        movimiento = clase(
            codigo_producto, cantidad, motivo, fecha_movimiento or instante.date(),
            nota=nota, hora=instante.strftime("%H:%M:%S"),
        )
        with self.repositorio.transaccion(escritura=True) as sesion:
            producto = self._producto(sesion, movimiento.codigo_producto)
            return self._aplicar(sesion, producto, movimiento)

    def listar_movimientos(self, desde=None, hasta=None):
        with self.repositorio.transaccion() as sesion:
            return sesion.listar_movimientos(desde, hasta)

    def registrar_pedido_pendiente(self, codigo_producto, cantidad, *, proveedor="", llegada=None):
        if llegada is not None and type(llegada) is not date:
            raise ErrorInventario("La fecha de llegada no es válida.", "llegada")
        with self.repositorio.transaccion(escritura=True) as sesion:
            producto = self._producto(sesion, codigo_producto)
            pedido = PedidoPendiente(None, producto.codigo, cantidad, proveedor=proveedor, llegada=llegada)
            sesion.insertar_pedido(pedido)
            return pedido

    def obtener_pedido(self, numero_pedido):
        with self.repositorio.transaccion() as sesion:
            return self._pedido(sesion, numero_pedido)

    def listar_pedidos(self):
        with self.repositorio.transaccion() as sesion:
            return sesion.listar_pedidos()

    def recibir_pedido(self, numero_pedido, cantidad_recibida):
        with self.repositorio.transaccion(escritura=True) as sesion:
            pedido = self._pedido(sesion, numero_pedido)
            if type(cantidad_recibida) is not int or cantidad_recibida <= 0:
                raise ErrorInventario("La cantidad recibida debe ser un entero mayor que cero.")
            if pedido.cantidad_pendiente == 0:
                raise ErrorInventario("El pedido ya fue recibido completamente.")
            if cantidad_recibida > pedido.cantidad_pendiente:
                raise ErrorInventario("La cantidad recibida supera las unidades pendientes.")
            producto = self._producto(sesion, pedido.codigo_producto)
            instante = ahora_local()
            entrada = Entrada(
                producto.codigo, cantidad_recibida, "Recepción de pedido", instante.date(),
                nota=f"PED-{pedido.numero:04d}", hora=instante.strftime("%H:%M:%S"),
            )
            saldo = self._aplicar(sesion, producto, entrada)
            sesion.actualizar_pendiente(pedido, pedido.cantidad_pendiente - cantidad_recibida)
            return saldo

    @staticmethod
    def primer_dia_hace_tres_meses(fecha_referencia):
        numero_mes = fecha_referencia.year * 12 + fecha_referencia.month - 4
        anio, mes = divmod(numero_mes, 12)
        return date(anio, mes + 1, 1)

    @staticmethod
    def _resumen(producto, pendientes, promedio):
        proyectado = producto.stock_actual + pendientes
        objetivo = promedio * producto.meses_cobertura
        reposicion = max(0, objetivo - proyectado)
        dias = round(30 * producto.stock_actual / promedio) if promedio else None
        if pendientes:
            estado = "En camino"
        elif reposicion > 0:
            estado = "Reponer" if dias is not None and dias <= 7 else "Stock bajo"
        elif producto.stock_actual == 0:
            estado = "Sin stock"
        else:
            estado = "Disponible"
        return {
            "codigo": producto.codigo, "nombre": producto.nombre, "categoria": producto.categoria,
            "promedio_mensual_ventas": promedio, "meses_cobertura": producto.meses_cobertura,
            "stock_objetivo": objetivo, "stock_fisico": producto.stock_actual,
            "unidades_pendientes": pendientes, "stock_proyectado": proyectado,
            "reposicion_sugerida": reposicion, "unidades_para_pedir": ceil(reposicion),
            "dias_cobertura": dias, "estado": estado,
        }

    def _estado_en_sesion(self, sesion, fecha_referencia=None, *, historial=False, desde=None):
        referencia = fecha_referencia or ahora_local().date()
        fin = referencia.replace(day=1)
        inicio = self.primer_dia_hace_tres_meses(fin)
        productos = sesion.listar_productos()
        pedidos = sesion.listar_pedidos()
        ventas = sesion.listar_movimientos(inicio, fin)
        movimientos = sesion.listar_movimientos(desde) if historial else []
        por_pedir, vendidos = Counter(), Counter()
        for pedido in pedidos:
            por_pedir[pedido.codigo_producto] += pedido.cantidad_pendiente
        for movimiento in ventas:
            if isinstance(movimiento, Salida) and movimiento.motivo.casefold() == "venta":
                vendidos[movimiento.codigo_producto] += movimiento.cantidad
        filas = [
            self._resumen(p, por_pedir[p.codigo], vendidos[p.codigo] / 3)
            for p in productos
        ]
        return filas, pedidos, movimientos

    def estado_inventario(self, fecha_referencia=None, *, historial=False, desde=None):
        with self.repositorio.transaccion() as sesion:
            return self._estado_en_sesion(sesion, fecha_referencia, historial=historial, desde=desde)

    def registrar_pedidos_pendientes_lote(self, items, fecha_referencia=None):

        if not isinstance(items, list) or not items:
            raise ErrorInventario("Selecciona al menos un producto para crear el pedido.", "items")

        vistos = set()
        normalizados = []
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                raise ErrorInventario(f"La fila {idx + 1} no tiene un formato válido.", "items")
            codigo = item.get("codigo_producto")
            if not isinstance(codigo, str) or not codigo.strip():
                raise ErrorInventario(f"Falta el código de producto en la fila {idx + 1}.", "codigo_producto")
            codigo = codigo.strip().upper()
            if codigo in vistos:
                raise ErrorInventario(f"El producto {codigo} está repetido en el lote.", "codigo_producto")
            vistos.add(codigo)

            cantidad = item.get("cantidad")
            if type(cantidad) is not int or cantidad <= 0:
                raise ErrorInventario(f"La cantidad para {codigo} debe ser un entero mayor que cero.", "cantidad")
            normalizados.append((codigo, cantidad))

        with self.repositorio.transaccion(escritura=True) as sesion:
            filas, _, _ = self._estado_en_sesion(sesion, fecha_referencia)
            sugerencias = {fila["codigo"]: fila for fila in filas}
            creados = []
            for codigo, cantidad in normalizados:
                self._producto(sesion, codigo)
                fila = sugerencias.get(codigo)
                max_permitido = fila["unidades_para_pedir"] if fila else 0
                if max_permitido <= 0:
                    raise ErrorInventario(f"El producto {codigo} ya no requiere reposición.", "cantidad")
                if cantidad > max_permitido:
                    raise ErrorInventario(
                        f"La cantidad para {codigo} ({cantidad}) excede la sugerencia vigente ({max_permitido}).",
                        "cantidad",
                    )
                pedido = PedidoPendiente(None, codigo, cantidad)
                sesion.insertar_pedido(pedido)
                creados.append(pedido)
            return creados

    def calcular_reposicion(self, codigo_producto, fecha_referencia=None):
        for fila in self.reporte_consolidado(fecha_referencia):
            if fila["codigo"] == codigo_producto:
                return fila
        raise ErrorInventario("No existe un producto con ese código.", "codigo_producto")

    def calcular_stock_proyectado(self, codigo_producto):
        return self.calcular_reposicion(codigo_producto)["stock_proyectado"]

    def calcular_promedio_mensual_ventas(self, codigo_producto, fecha_referencia=None):
        return self.calcular_reposicion(codigo_producto, fecha_referencia)["promedio_mensual_ventas"]

    def listar_productos_por_reponer(self, fecha_referencia=None):
        return [fila for fila in self.reporte_consolidado(fecha_referencia) if fila["reposicion_sugerida"] > 0]

    def reporte_consolidado(self, fecha_referencia=None):
        return self.estado_inventario(fecha_referencia)[0]
    
   # def estado_inventario(self, fecha_referencia=None, *, historial=False, desde=None):
        """Lee cálculos, pedidos e historial opcional dentro de la misma instantánea."""
        referencia = fecha_referencia or ahora_local().date()
        fin = referencia.replace(day=1)
        inicio = self.primer_dia_hace_tres_meses(fin)
        with self.repositorio.transaccion() as sesion:
            productos = sesion.listar_productos()
            pedidos = sesion.listar_pedidos()
            ventas = sesion.listar_movimientos(inicio, fin)
            movimientos = sesion.listar_movimientos(desde) if historial else []
        por_pedir, vendidos = Counter(), Counter()
        for pedido in pedidos:
            por_pedir[pedido.codigo_producto] += pedido.cantidad_pendiente
        for movimiento in ventas:
            if isinstance(movimiento, Salida) and movimiento.motivo.casefold() == "venta":
                vendidos[movimiento.codigo_producto] += movimiento.cantidad
        filas = [
            self._resumen(p, por_pedir[p.codigo], vendidos[p.codigo] / 3)
            for p in productos
        ]
        return filas, pedidos, movimientos

  #  def calcular_reposicion(self, codigo_producto, fecha_referencia=None):
        for fila in self.reporte_consolidado(fecha_referencia):
            if fila["codigo"] == codigo_producto:
                return fila
        raise ErrorInventario("No existe un producto con ese código.", "codigo_producto")

    #def calcular_stock_proyectado(self, codigo_producto):
        return self.calcular_reposicion(codigo_producto)["stock_proyectado"]

   # def calcular_promedio_mensual_ventas(self, codigo_producto, fecha_referencia=None):
        return self.calcular_reposicion(codigo_producto, fecha_referencia)["promedio_mensual_ventas"]

   # def listar_productos_por_reponer(self, fecha_referencia=None):
        return [fila for fila in self.reporte_consolidado(fecha_referencia) if fila["reposicion_sugerida"] > 0]

    #def reporte_consolidado(self, fecha_referencia=None):
        return self.estado_inventario(fecha_referencia)[0]
    
