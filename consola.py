"""Interfaz de consola del prototipo, conectable al mismo inventario."""

from modelos import ErrorInventario


def leer_entero(mensaje, minimo=None):
    while True:
        try:
            valor = int(input(mensaje))
            if minimo is not None and valor < minimo:
                print(f"Ingrese un número igual o mayor que {minimo}.")
            else:
                return valor
        except ValueError:
            print("Ingrese un número entero válido.")


def leer_decimal_positivo(mensaje):
    while True:
        try:
            valor = float(input(mensaje).replace(",", "."))
            if valor <= 0:
                print("Ingrese un número mayor que cero.")
            else:
                return valor
        except ValueError:
            print("Ingrese un número válido.")


def mostrar_productos(productos):
    if len(productos) == 0:
        print("No se encontraron productos.")
        return

    print("\nCODIGO | NOMBRE | CATEGORIA | STOCK FISICO | COBERTURA")
    for producto in productos:
        print(producto)


def mostrar_reporte(filas):
    if len(filas) == 0:
        print("No hay productos para mostrar.")
        return

    print("\nCODIGO | PRODUCTO | FISICO | PENDIENTE | PROYECTADO | PROMEDIO/MES | REPONER")
    for fila in filas:
        print(f"{fila['codigo']} | {fila['nombre']} | {fila['stock_fisico']} | "
              f"{fila['unidades_pendientes']} | {fila['stock_proyectado']} | "
              f"{fila['promedio_mensual_ventas']:.2f} | "
              f"{fila['reposicion_sugerida']:.2f}")


def menu_principal(inventario):

    while True:
        print("\n========== MUNDO 3D ==========")
        print("SISTEMA DE GESTION DE INVENTARIO Y REPOSICION")
        print("1. Registrar producto")
        print("2. Buscar producto")
        print("3. Listar productos")
        print("4. Registrar entrada o salida")
        print("5. Registrar pedido pendiente")
        print("6. Confirmar recepcion de pedido")
        print("7. Listar productos por reponer")
        print("8. Reporte consolidado")
        print("0. Salir")

        opcion = input("Seleccione una opcion: ").strip()

        try:
            if opcion == "1":
                codigo = input("Codigo: ").strip()
                nombre = input("Nombre: ").strip()
                categoria = input("Categoria: ").strip()
                stock = leer_entero("Stock inicial: ", 0)
                cobertura = leer_decimal_positivo("Meses de cobertura: ")
                inventario.registrar_producto(codigo, nombre, categoria, stock, cobertura)
                print("Producto registrado correctamente.")

            elif opcion == "2":
                criterio = input("Ingrese codigo, nombre o categoria: ")
                mostrar_productos(inventario.buscar_productos(criterio))

            elif opcion == "3":
                mostrar_productos(inventario.listar_productos())

            elif opcion == "4":
                codigo = input("Codigo del producto: ").strip()
                print("1. Entrada")
                print("2. Salida")
                tipo = input("Tipo de movimiento: ").strip()
                cantidad = leer_entero("Cantidad: ", 1)
                motivo = input("Motivo (Compra, Venta, Merma, Ajuste, etc.): ").strip()

                if tipo == "1":
                    tipo_movimiento = "entrada"
                elif tipo == "2":
                    tipo_movimiento = "salida"
                else:
                    print("Tipo de movimiento no válido.")
                    continue

                nuevo_stock = inventario.registrar_movimiento(
                    codigo, tipo_movimiento, cantidad, motivo
                )
                print(f"Movimiento registrado. Stock físico actual: {nuevo_stock}.")

            elif opcion == "5":
                codigo = input("Codigo del producto: ").strip()
                cantidad = leer_entero("Cantidad solicitada: ", 1)
                pedido = inventario.registrar_pedido_pendiente(codigo, cantidad)
                print(f"Pedido N.° {pedido.numero} registrado. Pendiente: {pedido.cantidad_pendiente}.")

            elif opcion == "6":
                numero = leer_entero("Numero de pedido: ", 1)
                cantidad = leer_entero("Cantidad recibida ahora: ", 1)
                nuevo_stock = inventario.recibir_pedido(numero, cantidad)
                pedido = inventario.obtener_pedido(numero)
                print(f"Recepcion registrada. Stock físico: {nuevo_stock}. "
                      f"Pendiente del pedido: {pedido.cantidad_pendiente}.")

            elif opcion == "7":
                mostrar_reporte(inventario.listar_productos_por_reponer())

            elif opcion == "8":
                mostrar_reporte(inventario.reporte_consolidado())

            elif opcion == "0":
                print("Programa finalizado.")
                break

            else:
                print("Opción no válida. Seleccione una opción del menú.")

        except ErrorInventario as error:
            print(f"No se pudo completar la operación: {error}")
        except (EOFError, KeyboardInterrupt):
            print("\nPrograma finalizado.")
            break
