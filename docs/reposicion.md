# Reposición · Sugerencias y generación de pedidos

**Jkarbith Karoll Jimmy Roman Lazo** completa este módulo. Cubre **HU06 y HU07** y toma como referencia las figuras 3 y 7. La lista sugerida ya se calcula en Python. Falta conectar la vista y guardar pedidos desde su selección.

## Archivos de trabajo

- Crear `modulos/reposicion/rutas.py`, `templates/reposicion.html`, `static/css/reposicion.css`, `static/js/modulos/reposicion.js` y `test_reposicion_web.py`.
- Agregar el método de lote en [inventario.py](../inventario.py) como parte de esta entrega. Reutilizar `PedidoPendiente` y las operaciones de [repositorio.py](../repositorio.py). Después del merge de Pendientes, actualizar la rama y registrar únicamente el Blueprint de Reposición en [app.py](../app.py), retirando su GET provisional.

## Conectar el frontend con Python

| Ruta por implementar | Datos o función |
|---|---|
| `GET /reposicion` | La fuente existente es `inventario_actual().listar_productos_por_reponer()`. Si necesitas también las insignias del menú en la misma lectura, usa `estado_inventario()` y toma de sus filas las que tengan `reposicion_sugerida > 0`. Pasa los datos a `mostrar_vista("reposicion", "reposicion.html", datos, script="modulos/reposicion.js", estado=estado)` si obtuviste esa instantánea. |
| `POST /api/reposicion/pedidos` | Recibe la selección, valida con el estado vigente y crea un pedido pendiente por producto en una sola transacción. Propuesta de método nuevo en `Inventario`: `registrar_pedidos_pendientes_lote(items)`. |
| `GET /reposicion/exportar` | Descarga las filas oficiales con el helper `descargar_csv` si se incorpora el botón del mockup. |

Para el POST, una propuesta simple es `{"items":[{"codigo_producto":"FIL-014","cantidad":10}]}`. Devuelve HTTP 201 con los números de pedido creados. Si el producto ya está cubierto, la cantidad excede la sugerencia vigente o una fila es inválida, devuelve HTTP 422 y permite recargar las sugerencias. Bloquea el botón mientras espera la respuesta y conserva la selección si hay un error recuperable.

Cada fila de Python aporta `codigo`, `nombre`, `categoria`, `stock_fisico`, `unidades_pendientes`, `stock_proyectado`, `promedio_mensual_ventas`, `meses_cobertura`, `stock_objetivo`, `reposicion_sugerida` y `unidades_para_pedir`. Usa la sugerencia exacta para juzgar si el producto aparece y el entero `unidades_para_pedir` para preparar la compra. El promedio lo aportan las salidas con motivo `Venta` de los últimos tres meses completos.

### Cobertura e interruptor del mockup

La vista inicial usa la cobertura configurada por producto y cuenta pedidos en camino. Si el usuario cambia la cobertura global o desactiva «Contar pedidos en camino», muestra un escenario marcado **Simulación**. En ese escenario, vuelve a mostrar los valores oficiales antes de habilitar «Crear pedido». Esta decisión de integración mantiene el mismo cálculo confirmado en Panel, Productos y Reporte. La cifra proyectada oficial siempre es físico más tránsito.

## SQLite y creación de pedidos

Usa la tabla `pedidos` de [schema.sql](../schema.sql). Cada fila seleccionada crea un pedido del mismo tipo que usa [Pendientes](pendientes.md). Al crearlo, `cantidad_pendiente = cantidad_total`. El proveedor y la llegada pueden quedar vacíos si la compra se registra sin esos datos.

Para el método de lote en `Inventario`:

1. Valida que haya filas, códigos reales y no repetidos dentro del lote, y cantidades enteras positivas.
2. Abre una sola `with self.repositorio.transaccion(escritura=True) as sesion:`. Dentro, lee el estado y recalcula las sugerencias oficiales con esa misma sesión. Si necesitas un método privado de cálculo, permite que reciba `sesion` para reutilizar el cálculo actual.
3. Una vez validado el lote, instancia `PedidoPendiente` para cada producto y llama a `sesion.insertar_pedido(pedido)`. Una excepción debe abortar el lote completo. Llamar a `registrar_pedido_pendiente()` una vez por fila abriría una transacción independiente para cada pedido.

Esta consulta de comprobación resume la base del stock proyectado para un producto. Enlaza el código como parámetro:

```sql
SELECT p.codigo, p.stock_actual AS fisico,
       COALESCE(SUM(ped.cantidad_pendiente), 0) AS en_camino
FROM productos AS p
LEFT JOIN pedidos AS ped ON ped.codigo_producto = p.codigo
WHERE p.codigo = ?
GROUP BY p.codigo, p.stock_actual;
```

El alta masiva aumenta el tránsito y deja el stock físico intacto. Al recargar, Pendientes muestra los números generados y el Panel actualiza sus contadores. La eventual recepción la ejecuta Pendientes.

## Criterios de aceptación del mockup

| Elemento | Qué medir o demostrar |
|---|---|
| Encabezado y controles | Título «Reposición», fecha o momento de consulta, control de cobertura, interruptor de pedidos en camino y botón «Crear pedido». Mostrar la etiqueta de simulación si se cambia un parámetro de la consulta. |
| Tres tarjetas | «Productos a reponer» cuenta filas con sugerencia positiva. «Unidades sugeridas» suma `unidades_para_pedir`. «Sin pedido en camino» cuenta las filas a reponer cuyo tránsito es cero. En la demo nueva deben dar **7 / 75 / 5**. |
| Tabla | Columnas de selección, producto, almacén, en camino, tendrás o proyectado, ventas por mes, objetivo y pedir. Las cantidades sugeridas aparecen destacadas. Una fila con sugerencia cero queda fuera. |
| Selección | Las filas seleccionadas tienen un fondo distinguible. Selecciona `ACC-031`, `FIL-022`, `FIL-014` y `RES-005`. La barra inferior debe mostrar **4 productos y 50 unidades**. «Limpiar» vuelve a cero y el botón queda inactivo con selección vacía. |
| Caso base | `FIL-014` muestra físico **12**, tránsito **8**, proyectado **20**, ventas/mes **15**, objetivo **30** y sugerencia **10**. |
| Generación | Solicitar **10** para `FIL-014` crea un pendiente por 10. Su físico queda en 12 y su proyectado sube a 30 al recargar. El producto sale de la lista sugerida. Si la segunda fila de un lote es inválida, verifica que tampoco se guarde la primera. |
| Diseño | En escritorio, controles y tarjetas arriba, tabla y barra de selección debajo. A 390 px conserva acceso a selección y total, y permite desplazamiento dentro de la tabla cuando haga falta. |

Entrega captura de escritorio a **1280 × 889**, una comprobación móvil a **390 × 844** y una prueba de lote válido e inválido. Consulta la [guía común](modulos-implementados.md) y el [cronograma](cronograma-integracion.md) para las fechas de entrega y merge.
