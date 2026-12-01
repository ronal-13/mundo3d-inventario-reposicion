"""Operaciones de almacenamiento y límites transaccionales de SQLite."""

from contextlib import contextmanager
from datetime import date
from pathlib import Path
import sqlite3
from threading import RLock

from modelos import Entrada, PedidoPendiente, Producto, Salida


class RepositorioMemoria:
    """Adaptador para las pruebas y los usos de Inventario sin archivo."""

    def __init__(self):
        self.productos = {}
        self.movimientos = []
        self.pedidos = {}
        self.lock = RLock()

    @contextmanager
    def transaccion(self, escritura=False):
        with self.lock:
            yield self

    def obtener_producto(self, codigo):
        return self.productos.get(codigo)

    def listar_productos(self):
        return list(self.productos.values())

    def insertar_producto(self, producto):
        self.productos[producto.codigo] = producto

    def actualizar_stock(self, producto, saldo):
        producto.stock_actual = saldo

    def insertar_movimiento(self, movimiento):
        self.movimientos.append(movimiento)

    def listar_movimientos(self, desde=None, hasta=None):
        return [
            m for m in self.movimientos
            if (desde is None or m.fecha >= desde) and (hasta is None or m.fecha < hasta)
        ]

    def insertar_pedido(self, pedido):
        pedido.numero = len(self.pedidos) + 1
        self.pedidos[pedido.numero] = pedido

    def obtener_pedido(self, numero):
        return self.pedidos.get(numero)

    def listar_pedidos(self):
        return list(self.pedidos.values())

    def actualizar_pendiente(self, pedido, cantidad):
        pedido.cantidad_pendiente = cantidad


class RepositorioSQLite:
    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        esquema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with self.transaccion(escritura=True) as sesion:
            for sentencia in esquema.split(";"):
                if sentencia.strip():
                    sesion.db.execute(sentencia)

    @contextmanager
    def transaccion(self, escritura=False):
        db = sqlite3.connect(self.ruta, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if escritura else "BEGIN")
            yield SesionSQLite(db)
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()


class SesionSQLite:
    def __init__(self, db):
        self.db = db

    @staticmethod
    def producto(fila):
        producto = Producto(
            fila["codigo"], fila["nombre"], fila["categoria"],
            fila["stock_inicial"], fila["meses_cobertura"],
        )
        producto.stock_actual = fila["stock_actual"]
        return producto

    def obtener_producto(self, codigo):
        fila = self.db.execute("SELECT * FROM productos WHERE codigo = ?", (codigo,)).fetchone()
        return self.producto(fila) if fila else None

    def listar_productos(self):
        return [self.producto(fila) for fila in self.db.execute("SELECT * FROM productos ORDER BY rowid")]

    def insertar_producto(self, producto):
        self.db.execute(
            """INSERT INTO productos
               (codigo, nombre, categoria, stock_inicial, stock_actual, meses_cobertura)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (producto.codigo, producto.nombre, producto.categoria, producto.stock_inicial,
             producto.stock_actual, producto.meses_cobertura),
        )

    def actualizar_stock(self, producto, saldo):
        self.db.execute("UPDATE productos SET stock_actual = ? WHERE codigo = ?", (saldo, producto.codigo))
        producto.stock_actual = saldo

    def insertar_movimiento(self, movimiento):
        self.db.execute(
            """INSERT INTO movimientos (codigo_producto, tipo, cantidad, motivo, fecha, hora, nota)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (movimiento.codigo_producto, "salida" if isinstance(movimiento, Salida) else "entrada",
             movimiento.cantidad, movimiento.motivo, movimiento.fecha.isoformat(),
             movimiento.hora, movimiento.nota),
        )

    def listar_movimientos(self, desde=None, hasta=None):
        condiciones, valores = [], []
        if desde is not None:
            condiciones.append("fecha >= ?")
            valores.append(desde.isoformat())
        if hasta is not None:
            condiciones.append("fecha < ?")
            valores.append(hasta.isoformat())
        filtro = " WHERE " + " AND ".join(condiciones) if condiciones else ""
        filas = self.db.execute("SELECT * FROM movimientos" + filtro + " ORDER BY id", valores)
        return [
            (Entrada if fila["tipo"] == "entrada" else Salida)(
                fila["codigo_producto"], fila["cantidad"], fila["motivo"],
                date.fromisoformat(fila["fecha"]), nota=fila["nota"], hora=fila["hora"],
            )
            for fila in filas
        ]

    @staticmethod
    def pedido(fila):
        pedido = PedidoPendiente(
            fila["numero"], fila["codigo_producto"], fila["cantidad_total"],
            proveedor=fila["proveedor"],
            llegada=date.fromisoformat(fila["llegada"]) if fila["llegada"] else None,
        )
        pedido.cantidad_pendiente = fila["cantidad_pendiente"]
        return pedido

    def insertar_pedido(self, pedido):
        cursor = self.db.execute(
            """INSERT INTO pedidos (codigo_producto, cantidad_total, cantidad_pendiente, proveedor, llegada)
               VALUES (?, ?, ?, ?, ?)""",
            (pedido.codigo_producto, pedido.cantidad_total, pedido.cantidad_pendiente,
             pedido.proveedor, pedido.llegada.isoformat() if pedido.llegada else None),
        )
        pedido.numero = cursor.lastrowid

    def obtener_pedido(self, numero):
        fila = self.db.execute("SELECT * FROM pedidos WHERE numero = ?", (numero,)).fetchone()
        return self.pedido(fila) if fila else None

    def listar_pedidos(self):
        return [self.pedido(fila) for fila in self.db.execute("SELECT * FROM pedidos ORDER BY numero")]

    def actualizar_pendiente(self, pedido, cantidad):
        self.db.execute("UPDATE pedidos SET cantidad_pendiente = ? WHERE numero = ?", (cantidad, pedido.numero))
        pedido.cantidad_pendiente = cantidad
