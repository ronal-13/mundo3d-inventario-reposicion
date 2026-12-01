# Pendientes · HU04 y HU05

Figura 10 para la pantalla de escritorio y figura 2 para recepción en móvil.

- Implementar `GET /pendientes`, `POST /api/pedidos` y `POST /api/pedidos/<int:numero>/recepciones`.
- Usar `inventario_actual().listar_pedidos()` y `inventario_actual().listar_productos()` para el listado. Mostrar solicitadas, recibidas (`cantidad_total - cantidad_pendiente`), pendientes, proveedor y llegada. Con saldo cero mostrar «Recibido», o «Retrasado» si aún hay saldo y la llegada prevista ya pasó.
- Usar `registrar_pedido_pendiente(codigo_producto, cantidad, proveedor=..., llegada=...)`. La fecha se pasa como `date` o `None`.
- Usar `recibir_pedido(numero, cantidad)`. El servicio suma la entrada, registra el movimiento y reduce el saldo pendiente en una transacción. Tras guardar, vuelve a leer el pedido completo desde SQLite.
- Crear `pendientes.html`, `pendientes.css` y `modulos/pendientes.js` en las carpetas de frontend descritas en el README raíz. Usar tabla en escritorio, tarjetas en móvil y un modal con vista previa de los tres saldos.

Validar el caso de ejemplo. Con 12 físicas y 8 pendientes, recibir 3 deja 15 físicas y 5 pendientes; recibir 5 más deja 20 físicas y 0 pendientes. El proyectado se conserva en 20 y una recepción adicional debe devolver un error.
