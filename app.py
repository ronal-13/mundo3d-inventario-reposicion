"""Servidor local para las vistas y los formularios del inventario."""

from flask import Flask, jsonify, request

from inventario import Inventario
from modelos import ErrorInventario
from modulos import mostrar_vista
from modulos.movimientos.rutas import bp as movimientos
from modulos.panel.rutas import bp as panel
from modulos.pendientes.rutas import bp as pendientes
from modulos.productos.rutas import bp as productos
from modulos.reposicion.rutas import bp as reposicion
from repositorio import RepositorioSQLite


def crear_app(ruta_db, *, demo=False):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=16_384, DEMO=demo)
    repositorio = RepositorioSQLite(ruta_db)
    if demo:
        from demo import cargar_demo

        cargar_demo(repositorio)
    app.extensions["inventario"] = Inventario(repositorio)
    for modulo in (panel, productos, movimientos, pendientes, reposicion):
        app.register_blueprint(modulo)

    @app.before_request
    def limitar_servidor_local():
        if request.host.split(":", 1)[0] not in {"127.0.0.1", "localhost"}:
            return jsonify(error="Usa la dirección local del servidor."), 400

    @app.errorhandler(ErrorInventario)
    def error_inventario(error):
        return jsonify(error=str(error), campo=error.campo), 422

    @app.errorhandler(413)
    def carga_excesiva(_):
        return jsonify(error="Los datos del formulario superan el tamaño permitido."), 413

    @app.get("/reporte")
    def modulo_en_preparacion():
        return mostrar_vista(request.path[1:], "preparacion.html", {})

    return app
