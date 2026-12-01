# Reporte · HU08

Figura 9. El consolidado reúne físico, tránsito, proyectado, ventas promedio, objetivo y cantidad sugerida.

- Implementar `GET /reporte` a partir de `inventario_actual().reporte_consolidado()`. Usa las mismas filas y fórmulas del detalle del producto y del Panel.
- Añadir filtros de categoría y estado. Distinguir las tarjetas de resumen general de los totales de las filas visibles.
- Mostrar claramente la fecha de consulta. Si se decide admitir una consulta histórica, reconstruir la existencia y el tránsito para esa fecha. El parámetro `fecha_referencia` de las funciones actuales solo desplaza la ventana de ventas.
- Para imprimir, agrega estilos `@media print`. Si descargas CSV, usa el helper `descargar_csv` y etiqueta la acción como CSV. Usa «Exportar a Excel» si se genera un archivo Excel.
- Crear `reporte.html`, `reporte.css` y `modulos/reporte.js` en las carpetas de frontend descritas en el README raíz.

Verificar que la suma de físico y pendiente coincida con el proyectado en cada fila y en el total, también después de registrar una recepción.
