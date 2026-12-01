# Pendientes · Pedidos y confirmación de recepción

**Alanis Kiara Barboza Villafuerte** y **Alvaro Aaron Rojas Baca** trabajan en dupla. Alanis arma la lista y el alta de pedidos. Alvaro arma el modal de recepción, las rutas y las pruebas. El módulo cubre **HU04 y HU05**, con la lista de escritorio de la figura 10 y la recepción de escritorio y móvil de la figura 2.

## Archivos de trabajo

| Responsable | Crear o completar |
|---|---|
| Alanis · lista y alta | `templates/pendientes.html`, `static/css/pendientes.css` y `static/js/modulos/pendientes.js`. Tabla en escritorio, tarjetas en móvil, filtros y formulario «Anotar pedido». |
| Alvaro · recepción | `templates/pendientes-recepcion.html`, `static/css/pendientes-recepcion.css` y `static/js/modulos/pendientes-recepcion.js`. Modal «Confirmar recepción», vista previa y validación. |
| Alvaro · backend e integración | `modulos/pendientes/rutas.py`, `test_pendientes_web.py` y el registro del Blueprint de Pendientes en [app.py](../app.py). Quita el GET provisional de Pendientes y conserva los de Reposición y Reporte. |

Usar [base.html](../templates/base.html), [base.css](../static/css/base.css) y [base.js](../static/js/base.js). El servicio, el repositorio y las tablas de este módulo ya existen.

Alanis conecta las dos piezas en sus archivos principales. Incluye el fragmento Jinja `pendientes-recepcion.html`, importa `./pendientes-recepcion.css` al inicio del CSS y conecta el JS del modal al botón «Recibir» pasándole el número de pedido. Tras una confirmación, el modal avisa a la vista principal para que vuelva a leer el listado y sus indicadores. Acuerden al empezar cómo se abre el modal y cómo se notifica la confirmación.

## Conectar la vista al backend

| Ruta por implementar | Qué hace | Función existente que se debe usar |
|---|---|---|
| `GET /pendientes` | Lee productos y pedidos dentro de una instantánea. Renderiza `pendientes.html` con `script="modulos/pendientes.js"`. | `inventario_actual().estado_inventario()` en [inventario.py](../inventario.py). |
| `POST /api/pedidos` | Anota un pedido para un producto. Convierte `llegada` de AAAA-MM-DD a `date`, o usa `None` cuando está vacía. | `registrar_pedido_pendiente(codigo_producto, cantidad, proveedor=..., llegada=...)`. |
| `POST /api/pedidos/<int:numero>/recepciones` | Confirma `cantidad_recibida`, devuelve el saldo físico nuevo y el pedido actualizado. | `recibir_pedido(numero, cantidad_recibida)` y `obtener_pedido(numero)`. |
| `GET /pendientes/exportar` | Descarga el listado si se incluye el botón de la figura. | La misma consulta de la vista y `descargar_csv` en [modulos/__init__.py](../modulos/__init__.py). |

Propuesta de contrato entre Alanis y Alvaro:

```text
POST /api/pedidos
{ "codigo_producto": "FIL-014", "cantidad": 8, "proveedor": "Proveedor Andino", "llegada": "2026-12-18" }
→ 201 con el pedido registrado.

POST /api/pedidos/1/recepciones
{ "cantidad_recibida": 3 }
→ 200 con { "stock_fisico": 15, "pedido": { ... } } en el caso inicial de la demo.
```

Serializa cada pedido con `numero`, `codigo_producto`, `cantidad_total`, `cantidad_pendiente`, `cantidad_recibida`, `proveedor` y `llegada` como ISO o `null`. Calcula `cantidad_recibida = cantidad_total - cantidad_pendiente`. Para el listado añade el nombre y el físico del producto desde las filas de la misma instantánea. Los errores de negocio devuelven 422. Tras confirmar, vuelve a cargar la lista y los indicadores desde el servidor. Durante el envío, deshabilita el botón para evitar una segunda confirmación accidental.

## SQLite y relación con los otros módulos

[schema.sql](../schema.sql) ya contiene `pedidos`, `productos` y `movimientos`. Usa el repositorio existente. En `recibir_pedido`, una transacción valida el pendiente, registra la entrada por «Recepción de pedido», sube el físico y reduce lo pendiente. Una recepción válida produce una sola fila de historial en Movimientos. Panel, Productos, Reposición y Reporte leen después la misma base.

Para contrastar un pedido en una copia local, esta consulta muestra el avance y el stock físico. El `?` recibe el número real devuelto por la aplicación:

```sql
SELECT ped.numero, ped.codigo_producto, ped.cantidad_total,
       ped.cantidad_total - ped.cantidad_pendiente AS cantidad_recibida,
       ped.cantidad_pendiente, p.stock_actual
FROM pedidos AS ped
JOIN productos AS p ON p.codigo = ped.codigo_producto
WHERE ped.numero = ?;
```

El stock proyectado es por **producto** e incluye todos sus pedidos abiertos. En el modal, «Faltan» se refiere al pedido seleccionado. Si otro pedido está en camino, las cifras del pedido y las del total del producto pueden ser distintas.

## Criterios de aceptación del mockup

| Elemento | Qué medir o demostrar |
|---|---|
| Lista de escritorio | Título «Pedidos pendientes de recepción», aviso sobre el doble conteo, tarjetas o tabla blanca con producto y número, proveedor, avance, llegada, estado y acción «Recibir». El encabezado muestra unidades en camino, calculadas desde los saldos. Incluye «Anotar pedido». |
| Avance y estado | La barra representa `recibidas / solicitadas` (por ejemplo, 12 de 20 representa 60 %). Saldo cero significa «Recibido». Con saldo positivo y llegada anterior a hoy, «Retrasado». El resto figura «En camino», incluso si ya se recibió una parte. |
| Modal | Centrado sobre un fondo atenuado en escritorio. Muestra producto, pedido, solicitadas, recibidas y faltantes. Tiene cantidad, controles de ajuste, confirmación, cancelación y vista previa de físico y saldo del pedido. Cancelar conserva los valores guardados. |
| Vista móvil | Tarjetas con barra de avance, filtros «Todos» y «Retrasados», botón «Recibir» y navegación inferior compartida. A 390 px la pantalla y el diálogo deben caber sin desplazamiento horizontal de la página. |
| Inicio de la demo | La base nueva tiene **4 pedidos abiertos y 342 unidades en camino**. `FIL-014` aparece con 20 solicitadas, 12 recibidas, 8 pendientes y 12 físicas. |
| Recepción válida | Recibir 3 cambia el físico a 15 y deja 5 pendientes. Recibir las 5 restantes deja 20 físicas y 0 pendientes. El proyectado de `FIL-014` sigue en 20 y el historial suma dos entradas. Tras completar deja de estar entre los pedidos abiertos. |
| Recepción inválida | Cero, decimales, cantidades mayores al pendiente y recepción de un pedido cerrado se rechazan. Confirma que stock, pendiente e historial conservan sus valores ante el rechazo. |

Entrega captura de la lista a **1280 × 889**, del modal y de la vista móvil a **390 × 844**, más el resultado de la prueba de recepción parcial y completa en SQLite. Consulta la [guía común](modulos-implementados.md) y el [cronograma](cronograma-integracion.md) para las fechas de entrega y merge.
