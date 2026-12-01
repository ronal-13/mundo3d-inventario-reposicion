# Mundo 3D · Módulos implementados e integración

Esta guía reúne el estado de los seis módulos, el reparto de trabajo y el camino que siguen las vistas para leer o actualizar el mismo inventario.

## Responsables y alcance

| Responsable | Módulo | Vista o tarea |
|---|---|---|
| **Ronal Eucebio Asencio Minaya** | Panel, Productos y Movimientos ya implementados | Espera la prueba de cada entrega y hace los tres merges en el orden del cronograma. |
| **Alanis Kiara Barboza Villafuerte** | [Pendientes](pendientes.md), en dupla | Lista de pedidos en escritorio y tarjetas en móvil. Formulario «Anotar pedido», filtros y acciones de cada fila. Vista principal `templates/pendientes.html`. |
| **Alvaro Aaron Rojas Baca** | [Pendientes](pendientes.md), en dupla | Modal «Confirmar recepción» y su vista previa en `templates/pendientes-recepcion.html`. Completa las rutas, las pruebas y el registro de Pendientes en `app.py`. |
| **Jkarbith Karoll Jimmy Roman Lazo** | [Reposición](reposicion.md), individual | Vista `templates/reposicion.html` con controles, indicadores, tabla, selección y generación de pedidos en lote. |
| **Luis Aaron Sanchez Canales** | [Reporte](reporte.md), individual | Vista `templates/reporte.html` con filtros, tarjetas de totales, consolidado, impresión y exportación. |

Los cuatro compañeros completan tres módulos. El alta de un producto y su detalle pertenecen a Productos. El registro de pedido y el modal de recepción pertenecen a Pendientes.

## Qué está hecho y dónde

| Módulo | Documento | Rutas y archivos | Relación con los demás |
|---|---|---|---|
| **Panel** | Figuras 1 y 11. HU07 y HU08. | `GET /` en [modulos/panel/rutas.py](../modulos/panel/rutas.py). [panel.html](../templates/panel.html) y [panel.css](../static/css/panel.css). Flask genera la vista y la gráfica de siete días. | Lee una instantánea de productos, pedidos y movimientos. Sus contadores y enlaces apuntan a los módulos correspondientes. |
| **Productos** | Figuras 4, 5 y 8. HU01 y HU02. El detalle muestra HU05 y HU06. | `GET /productos`, `GET /productos/nuevo`, `POST /api/productos` y `GET /productos/exportar` en [modulos/productos/rutas.py](../modulos/productos/rutas.py). [productos.html](../templates/productos.html), [nuevo.html](../templates/nuevo.html), [productos.css](../static/css/productos.css), [productos.js](../static/js/modulos/productos.js) y [nuevo.js](../static/js/modulos/nuevo.js). | El código de producto identifica movimientos y pedidos. El detalle muestra proyección, reposición e historial con los datos del backend. |
| **Movimientos** | Figuras 3 y 6. HU03. | `GET /movimientos`, `POST /api/movimientos` y `GET /movimientos/exportar` en [modulos/movimientos/rutas.py](../modulos/movimientos/rutas.py). [movimientos.html](../templates/movimientos.html), [movimientos.css](../static/css/movimientos.css) y [movimientos.js](../static/js/modulos/movimientos.js). | Una entrada o salida cambia el saldo físico. Solo las salidas con motivo `Venta` de los últimos tres meses completos alimentan el promedio que usan Panel, Productos, Reposición y Reporte. |

## Backend, frontend y SQLite

El flujo es **HTML y JavaScript → ruta Flask del módulo → `Inventario` → repositorio → SQLite**. Para leer, Flask prepara los datos que usa la vista. Para escribir, Python valida, ejecuta la transacción y responde. El navegador actualiza la pantalla con el resultado confirmado.

| Archivo | Responsabilidad |
|---|---|
| [main.py](../main.py) y [app.py](../app.py) | Arrancan Flask, inicializan el repositorio y registran los Blueprints. |
| [modelos.py](../modelos.py) y [inventario.py](../inventario.py) | Validaciones y reglas del dominio. `Inventario.estado_inventario()` devuelve `(filas, pedidos, movimientos)`; el historial se solicita con `historial=True`. |
| [repositorio.py](../repositorio.py) y [schema.sql](../schema.sql) | Abren la conexión, habilitan llaves foráneas, ejecutan SQL y coordinan confirmación o reversión. |
| [modulos/__init__.py](../modulos/__init__.py), [base.html](../templates/base.html), [base.css](../static/css/base.css) y [base.js](../static/js/base.js) | Menú y estilos comunes, servicio accesible desde las rutas, datos de la vista, formularios JSON y exportación CSV. |

### Abrir la base local

En PowerShell, desde la raíz del proyecto:

```powershell
python -m pip install -r requirements.txt
python main.py --demo --db datos/mi-modulo.sqlite3 --puerto 8000
```

Abre [http://127.0.0.1:8000](http://127.0.0.1:8000). El arranque crea las tablas con `schema.sql`. El modo `--demo` siembra una base vacía y conserva los cambios en las siguientes ejecuciones. Cada integrante usa su propio archivo de prueba y otro puerto si ejecuta dos servidores en la misma máquina. Las bases y sus datos locales quedan fuera de los cambios que se comparten.

### Tablas compartidas y casos de uso

| Tabla | Identificador y relación | Qué se guarda |
|---|---|---|
| `productos` | `codigo`, clave primaria. | Nombre, categoría, stock inicial, stock físico actual y meses de cobertura. |
| `movimientos` | `id`, con `codigo_producto` que referencia a `productos.codigo`. | Tipo, cantidad, motivo, fecha, hora y nota. |
| `pedidos` | `numero`, con `codigo_producto` que referencia a `productos.codigo`. | Cantidad total, cantidad pendiente, proveedor y fecha de llegada. Cada registro corresponde a un producto. |

El tránsito por producto se suma desde `pedidos.cantidad_pendiente`. El promedio, el objetivo, el proyectado y la reposición se calculan en `Inventario`. Las operaciones propuestas para los tres módulos pendientes usan estas tablas. Si surge una columna imprescindible, la persona a cargo de ese módulo acuerda el cambio con los otros responsables, actualiza el esquema para bases nuevas y prueba cómo migrar una copia de una base existente. `CREATE TABLE IF NOT EXISTS` crea una tabla ausente y conserva la estructura de las tablas existentes. Un cambio de estructura requiere su propia migración.

En las rutas usa `inventario_actual()`, que obtiene la instancia ya conectada a SQLite. Al construir una vista, pasa su identificador y plantilla a `mostrar_vista`. Para lograr una lectura consistente con las insignias del menú, obtén una instantánea con `estado = inventario_actual().estado_inventario()` y pasa `estado=estado` a la misma llamada.

```python
from flask import Blueprint
from modulos import inventario_actual, mostrar_vista

bp = Blueprint("reporte", __name__)

@bp.get("/reporte")
def reporte():
    estado = inventario_actual().estado_inventario()
    filas, _, _ = estado
    return mostrar_vista(
        "reporte", "reporte.html", {"filas": filas},
        script="modulos/reporte.js", estado=estado,
    )
```

El HTML es un fragmento que `base.html` incorpora. El identificador del módulo carga automáticamente `static/css/<módulo>.css`; `script` carga el JS desde `static/js/`. En JavaScript se pueden importar `datos`, `guardar`, `erroresFormulario`, `formato` y los helpers de DOM desde `../base.js`. Los POST web reciben un objeto JSON y responden HTTP 422 con `error` y `campo` en errores de negocio. Convierte tipos y fechas en la ruta, y conserva en Python la validación de cantidades y existencias.

Si hace falta una consulta nueva, agrégala a `SesionSQLite` en `repositorio.py`, con parámetros `?` y una transacción administrada por el repositorio. Cuando una operación modifica varios registros, usa una sola sesión de escritura para toda la operación. Las pruebas que instancian `Inventario()` sin argumentos usan memoria. Para comprobar persistencia, usa `RepositorioSQLite` o `crear_app` con una ruta de prueba.

## Integrar el trabajo del equipo

Sigue el [cronograma de entregas, merges y pruebas](cronograma-integracion.md). La dupla entrega **Pendientes el 2 de diciembre**, Jkarbith entrega **Reposición el 3** y Luis entrega **Reporte el 4**. Cada responsable registra su Blueprint en [app.py](../app.py) después de actualizar su rama con el merge anterior y presenta evidencia de sus pruebas. El menú en [modulos/__init__.py](../modulos/__init__.py) ya contiene las seis rutas. Ronal incorpora cada entrega verificada, y el equipo comprueba los seis módulos juntos el 4 de diciembre.

### Comprobación conjunta

En la demo inicial, `FIL-014` tiene **12 físicas + 8 en camino = 20 proyectadas**. Con **15 ventas al mes × 2 meses**, su objetivo es **30** y su reposición es **10**. Al recibir 3 y luego 5, el físico cambia a 15 y a 20, el tránsito cambia a 5 y a 0, y el proyectado y la sugerencia se conservan. Los movimientos muestran dos entradas nuevas.

Después, en Reposición, crea un pedido por las 10 unidades de `FIL-014`. El nuevo pedido debe aparecer en Pendientes, el físico se conserva en 20, el proyectado pasa a 30 y la sugerencia llega a 0. Verifica la misma fila en Productos y Reporte y vuelve a abrir la aplicación con el mismo archivo para comprobar la persistencia.
