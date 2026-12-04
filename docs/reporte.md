# Reporte · Inventario consolidado

**Luis Aaron Sanchez Canales** completa este módulo. Cubre **HU08** y reproduce el Reporte de inventario de la figura 9. El consolidado ya está disponible en Python.

## Archivos de trabajo

- Crear `modulos/reporte/rutas.py`, `templates/reporte.html`, `static/css/reporte.css`, `static/js/modulos/reporte.js` y `test_reporte_web.py`.
- Después del merge de Reposición, actualiza la rama y registra el Blueprint de Reporte en [app.py](../app.py). Retira la función provisional, que en esta etapa solo conserva el GET de Reporte. Reutiliza la navegación, las tarjetas, las tablas y las insignias de [base.css](../static/css/base.css).

## Conectar el frontend al consolidado

| Ruta por implementar | Fuente o acción |
|---|---|
| `GET /reporte` | Usa `inventario_actual().estado_inventario()`. Sus filas son el mismo consolidado que devuelve `reporte_consolidado()` en [inventario.py](../inventario.py). Pasa la instantánea a `mostrar_vista("reporte", "reporte.html", datos, script="modulos/reporte.js", estado=estado)`. |
| `GET /reporte/exportar?categoria=…&estado=…` | Exporta todas las filas que coinciden con los filtros activos, con los valores que muestra la tabla. Si implementas CSV, reutiliza `descargar_csv` y muestra «Exportar CSV». Si el botón se llama «Exportar a Excel», debe descargar un `.xlsx` real. Incluye en la entrega la dependencia que uses para generarlo. |
| Botón «Imprimir» | Usa `window.print()` con reglas `@media print` en `reporte.css`. Conserva título, fecha, filtros aplicados, encabezados y totales. |

Usa el dato de consulta en horario de Lima con `ahora_local().date()`. Si la primera versión presenta un solo estado actual, muestra «Al [fecha]» como referencia. Pasar una fecha a `reporte_consolidado(fecha_referencia=...)` cambia la ventana de ventas. Las existencias y pedidos que devuelve siguen siendo los actuales. Un selector histórico requiere reconstruir los saldos a la fecha elegida y se debe coordinar por separado.

Para las cuatro tarjetas del encabezado, calcula las sumas sobre **todas** las filas. El pie de tabla suma las **filas visibles**. Si hay paginación, identifica los totales de la página y exporta todas las coincidencias filtradas. Los filtros afectan la tabla, el pie y la exportación. Una consulta sin resultados muestra un estado vacío y totales visibles en cero.

La vista y el CSV reciben los mismos parámetros `categoria` y `estado` y aplican el filtro en Python. La comparación ignora mayúsculas y minúsculas. La impresión conserva estos parámetros como texto junto a la fecha de consulta.

## SQLite y métricas

Reporte lee desde el servicio compartido. `productos.stock_actual` aporta el físico, `pedidos.cantidad_pendiente` aporta tránsito, y `movimientos` alimenta las ventas promedio. La vista puede contrastar el físico, el tránsito y el proyectado con esta consulta de solo lectura:

```sql
WITH en_camino AS (
    SELECT codigo_producto, SUM(cantidad_pendiente) AS unidades
    FROM pedidos
    GROUP BY codigo_producto
)
SELECT COALESCE(SUM(p.stock_actual), 0) AS fisico,
       COALESCE(SUM(ec.unidades), 0) AS pendiente,
       COALESCE(SUM(p.stock_actual + COALESCE(ec.unidades, 0)), 0) AS proyectado
FROM productos AS p
LEFT JOIN en_camino AS ec ON ec.codigo_producto = p.codigo;
```

La consulta agrupa pendientes por producto antes de sumar el físico. Así, dos pedidos del mismo producto no duplican su existencia. La vista, el exportador y la impresión toman el promedio, objetivo, sugerencia y estado desde las filas de Python. En la tabla, «Pedir» muestra `unidades_para_pedir` y su total suma ese mismo entero por fila. Un producto puede mostrar estado «En camino» y tener una sugerencia positiva.

## Criterios de aceptación del mockup

| Elemento | Qué medir o demostrar |
|---|---|
| Encabezado | «Reporte de inventario», filtros de categoría y estado, fecha de consulta, y acciones de impresión y exportación si se incorporan. |
| Cuatro tarjetas | Mostrar **Unidades en almacén**, **En camino**, **Tendrás en total** y **Sugerido pedir**. En la demo nueva dan **132 / 342 / 474 / 75**. Son cifras de la demo local. |
| Columnas | Producto y código, almacén, en camino, tendrás o proyectado, ventas/mes, objetivo, pedir y estado. Usa las insignias que ya emplea Productos. |
| Pie de tabla | Indica cuántas filas visibles incluye. Suma físico, tránsito, proyectado y cantidad a pedir. Para cada fila y para los totales, **físico + tránsito = proyectado**. |
| Filtros | Al filtrar por categoría y estado, la tabla y su pie quedan en el mismo alcance. El archivo descargado incluye todas las coincidencias. Comprueba un estado sin coincidencias. |
| Coherencia | En `FIL-014`, antes de recibir: **12 / 8 / 20 / 15 / 30 / 10** para físico, tránsito, proyectado, promedio, objetivo y sugerencia. Tras recibir sus 8 faltantes: **20 / 0 / 20 / 15 / 30 / 10**. Al consultar la misma base, verifica la fila en Productos, las tarjetas del Panel y el resultado de Reposición. |
| Diseño | Captura a **1280 × 889** con tarjetas arriba, tabla blanca y pie de totales. A **390 × 844** los filtros siguen disponibles y la tabla, si lo requiere, se desplaza dentro de su contenedor. |

Entrega las capturas, la evidencia de comparación antes y después de la recepción, y un archivo de exportación de prueba si habilitas ese botón. Consulta la [guía común](modulos-implementados.md) y el [cronograma](cronograma-integracion.md) para las fechas de entrega y merge.
