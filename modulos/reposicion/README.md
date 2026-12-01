# Reposición · HU06 y HU07

Figuras 3 y 7. La regla oficial calcula `max(0, promedio_mensual × meses_cobertura - stock_proyectado)`.

- Implementar `GET /reposicion` con `inventario_actual().listar_productos_por_reponer()`. Las filas ya incluyen físico, pendiente, proyectado, promedio, cobertura, objetivo, sugerencia exacta y `unidades_para_pedir` redondeado hacia arriba.
- Usar las filas con sugerencia positiva para calcular las tres tarjetas. Añadir selección por producto, total seleccionado y confirmación de cantidades.
- Para crear varios pedidos juntos, implementar un caso de uso de lote en `Inventario` con una única transacción. Validar todas las cantidades antes de confirmar y recalcular en el servidor con la información vigente.
- Si se incluye el interruptor «Contar pedidos en camino», identificar su estado desactivado como simulación. El proyectado oficial siempre incluye las unidades en tránsito.
- Crear `reposicion.html`, `reposicion.css` y `modulos/reposicion.js` en las carpetas de frontend descritas en el README raíz.

Verificar que el caso demo FIL-014 sugiera 10 unidades y que las filas con sugerencia cero queden fuera de la lista.
