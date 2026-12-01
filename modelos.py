"""Entidades y validaciones del dominio de inventario."""

from abc import ABC, abstractmethod
from datetime import date
from math import isfinite

MAX_UNIDADES = 2**53 - 1  # Mayor entero que la interfaz JavaScript representa sin pérdida.


class ErrorInventario(Exception):
    """Excepción propia para los errores de las operaciones del inventario."""

    def __init__(self, mensaje, campo=None):
        super().__init__(mensaje)
        self.campo = campo


# ---------------------------------------------------------------------
# CLASES DEL MODELO
# ---------------------------------------------------------------------

class Producto:
    """Representa un producto que administra Mundo 3D."""

    def __init__(self, codigo, nombre, categoria, stock_inicial, meses_cobertura):
        if not isinstance(codigo, str) or codigo.strip() == "":
            raise ErrorInventario("El código del producto es obligatorio.", "codigo")
        if not isinstance(nombre, str) or nombre.strip() == "":
            raise ErrorInventario("El nombre del producto es obligatorio.", "nombre")
        if not isinstance(categoria, str) or categoria.strip() == "":
            raise ErrorInventario("La categoría del producto es obligatoria.", "categoria")
        if isinstance(stock_inicial, bool) or not isinstance(stock_inicial, int):
            raise ErrorInventario("El stock inicial debe ser un número entero.", "stock_inicial")
        if stock_inicial < 0:
            raise ErrorInventario("El stock inicial no puede ser negativo.", "stock_inicial")
        if stock_inicial > MAX_UNIDADES:
            raise ErrorInventario("El stock inicial supera el máximo permitido.", "stock_inicial")
        if isinstance(meses_cobertura, bool) or not isinstance(meses_cobertura, (int, float)):
            raise ErrorInventario("Los meses de cobertura deben ser numéricos.", "meses_cobertura")
        if not 0 < meses_cobertura <= MAX_UNIDADES or not isfinite(meses_cobertura):
            raise ErrorInventario("Ingresa un valor de cobertura positivo y válido.", "meses_cobertura")

        self.codigo = codigo.strip()
        self.nombre = nombre.strip()
        self.categoria = categoria.strip()
        self.stock_inicial = stock_inicial
        self.stock_actual = stock_inicial
        self.meses_cobertura = float(meses_cobertura)

    def __str__(self):
        return (f"{self.codigo} | {self.nombre} | {self.categoria} | "
                f"Stock: {self.stock_actual} | Cobertura: {self.meses_cobertura:g} meses")


class Movimiento(ABC):
    """Clase abstracta y base del patrón Template Method.

    aplicar() mantiene los pasos comunes de validación y luego llama al
    método calcular_saldo(), que cada clase hija implementa de forma distinta.
    """

    def __init__(self, codigo_producto, cantidad, motivo, fecha_movimiento=None, *, nota="", hora=""):
        if not isinstance(codigo_producto, str) or codigo_producto.strip() == "":
            raise ErrorInventario("El código del producto es obligatorio.")
        if not isinstance(motivo, str) or motivo.strip() == "":
            raise ErrorInventario("El motivo del movimiento es obligatorio.")
        if fecha_movimiento is not None and not isinstance(fecha_movimiento, date):
            raise ErrorInventario("La fecha del movimiento no es válida.")

        self.codigo_producto = codigo_producto.strip()
        self.cantidad = cantidad
        self.motivo = motivo.strip()
        self.nota = nota
        self.hora = hora
        if fecha_movimiento is None:
            self.fecha = date.today()
        else:
            self.fecha = fecha_movimiento

    def aplicar(self, stock_actual):
        """Template Method: valida, calcula el nuevo saldo y lo devuelve."""
        if isinstance(self.cantidad, bool) or not isinstance(self.cantidad, int):
            raise ErrorInventario("La cantidad debe ser un número entero.", "cantidad")
        if self.cantidad <= 0:
            raise ErrorInventario("La cantidad debe ser mayor que cero.", "cantidad")
        if isinstance(stock_actual, bool) or not isinstance(stock_actual, int):
            raise ErrorInventario("El stock actual debe ser un número entero.")
        if stock_actual < 0:
            raise ErrorInventario("El stock actual no puede ser negativo.")

        nuevo_stock = self.calcular_saldo(stock_actual)
        if nuevo_stock < 0:
            raise ErrorInventario("La operación no puede dejar el stock en negativo.")
        if nuevo_stock > MAX_UNIDADES:
            raise ErrorInventario("La operación supera el stock máximo permitido.", "cantidad")
        return nuevo_stock

    @abstractmethod
    def calcular_saldo(self, stock_actual):
        """Cada movimiento hijo debe implementar su propio cálculo."""
        pass


class Entrada(Movimiento):
    """Estrategia concreta que aumenta las existencias."""

    def calcular_saldo(self, stock_actual):
        return stock_actual + self.cantidad


class Salida(Movimiento):
    """Estrategia concreta que descuenta existencias disponibles."""

    def calcular_saldo(self, stock_actual):
        if self.cantidad > stock_actual:
            raise ErrorInventario(
                f"No hay stock suficiente: solo hay {stock_actual} unidades en almacén.",
                "cantidad",
            )
        return stock_actual - self.cantidad


class PedidoPendiente:
    """Representa un pedido realizado que todavía no se recibe por completo."""

    def __init__(self, numero, codigo_producto, cantidad_total, *, proveedor="", llegada=None):
        if isinstance(cantidad_total, bool) or not isinstance(cantidad_total, int):
            raise ErrorInventario("La cantidad del pedido debe ser un número entero.")
        if cantidad_total <= 0:
            raise ErrorInventario("La cantidad del pedido debe ser mayor que cero.")
        if cantidad_total > MAX_UNIDADES:
            raise ErrorInventario("La cantidad del pedido supera el máximo permitido.", "cantidad")

        self.numero = numero
        self.codigo_producto = codigo_producto
        self.cantidad_total = cantidad_total
        self.cantidad_pendiente = cantidad_total
        self.proveedor = proveedor
        self.llegada = llegada
