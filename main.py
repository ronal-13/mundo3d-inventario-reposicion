"""Punto de entrada de Mundo 3D y compatibilidad con el prototipo."""

import argparse
from pathlib import Path

from inventario import Inventario
from modelos import Entrada, ErrorInventario, Movimiento, PedidoPendiente, Producto, Salida

__all__ = ["Inventario", "Entrada", "ErrorInventario", "Movimiento", "PedidoPendiente", "Producto", "Salida"]


def main():
    parser = argparse.ArgumentParser(description="Mundo 3D · Inventario y reposición")
    parser.add_argument("--db", type=Path, help="Ruta del archivo SQLite")
    parser.add_argument("--puerto", type=int, default=8000)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="Abrir una base con datos ficticios")
    mode.add_argument("--consola", action="store_true", help="Usar el menú de texto con SQLite")
    opciones = parser.parse_args()
    directorio = Path(__file__).resolve().parent / "datos"
    ruta = opciones.db or directorio / ("demo.sqlite3" if opciones.demo else "inventario.sqlite3")

    if opciones.consola:
        from consola import menu_principal
        from repositorio import RepositorioSQLite

        menu_principal(Inventario(RepositorioSQLite(ruta)))
        return

    from app import crear_app

    app = crear_app(ruta, demo=opciones.demo)
    app.run(host="127.0.0.1", port=opciones.puerto)


if __name__ == "__main__":
    main()
