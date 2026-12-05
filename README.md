# Mundo 3D — Sistema de Inventario y Reposición

Aplicación local para registrar productos, entradas, salidas y pedidos, y calcular cuánto conviene reponer. El servidor usa Python, Flask y SQLite. El frontend usa HTML, CSS y JavaScript nativo y se abre desde el mismo servidor.

## Ejecutar el proyecto

Abre PowerShell en la carpeta que contiene `main.py`. Si estás en otra ubicación, usa `cd "ruta\al\proyecto"` con la ruta de tu copia. El proyecto está probado con Python 3.13.

Instala las dependencias y arranca la demo:

```powershell
python -m pip install -r requirements.txt
python main.py --demo
```

Abre [http://127.0.0.1:8000](http://127.0.0.1:8000). Para detener el servidor, pulsa `Ctrl+C`. Si quieres ejecutar las pruebas mientras el servidor está abierto, usa otra terminal en la misma carpeta:

```powershell
python -B -m unittest -v
```

### Archivos SQLite y modos de arranque

Al arrancar, la aplicación crea el archivo SQLite si hace falta y aplica [`schema.sql`](schema.sql) para crear las tablas. La extensión `.sqlite3` identifica un archivo de base de datos SQLite, igual que `.db`.

| Uso | Comando | Archivo que crea o reutiliza |
|---|---|---|
| Demo con datos de ejemplo | `python main.py --demo` | `datos/demo.sqlite3`. Carga productos, movimientos y pedidos de ejemplo si la base está vacía. |
| Inventario de trabajo | `python main.py` | `datos/inventario.sqlite3`. Empieza vacío si el archivo se crea por primera vez. |
| Demo separada | `python main.py --demo --db datos/mi-prueba.sqlite3` | `datos/mi-prueba.sqlite3`. Usa un nombre nuevo para partir de los datos originales de la demo. |
| Demo separada en otro puerto | `python main.py --demo --db datos/prueba-pendientes.sqlite3 --puerto 8001` | `datos/prueba-pendientes.sqlite3`. Abre [http://127.0.0.1:8001](http://127.0.0.1:8001). |
| Menú por consola | `python main.py --consola` | `datos/inventario.sqlite3`, el mismo archivo del inventario de trabajo. |

**La demo también guarda los cambios.** Los productos, movimientos y pedidos que registres quedan en el archivo SQLite seleccionado. Si cierras la aplicación y vuelves a abrir el mismo archivo, recuperas los datos guardados. Cada integrante puede usar un archivo propio para sus pruebas. La carpeta `datos/` se guarda localmente y está excluida de Git. [Ver `.gitignore`](.gitignore)

Para listar las bases SQLite que ya se han creado, ejecuta este comando desde la carpeta del proyecto:

```powershell
Get-ChildItem .\datos\*.sqlite3
```

## Módulos y responsables

| Módulo | Función y estado | Responsable |
|---|---|---|
| **Panel** · `/` | Implementado. Indicadores, gráfica de siete días, pedidos por llegar y alertas. HU07 y HU08. | Ronal Eucebio Asencio Minaya |
| **Productos** · `/productos` | Implementado. Alta, búsqueda, filtros, listado y panel lateral de detalle. HU01 y HU02. | Ronal Eucebio Asencio Minaya |
| **Movimientos** · `/movimientos` | Implementado. Entradas, salidas, validación de saldo e historial. HU03. | Ronal Eucebio Asencio Minaya |
| **[Pendientes](docs/pendientes.md)** · `/pendientes` | Implementado. Alta, listado con filtros, tarjetas móviles y recepción parcial o completa. HU04 y HU05. | Alanis Kiara Barboza Villafuerte y Alvaro Aaron Rojas Baca |
| **[Reposición](docs/reposicion.md)** · `/reposicion` | Implementado. Sugerencias, simulación de cobertura y creación de pedidos en lote que aparecen en Pendientes. HU06 y HU07. | Jkarbith Karoll Jimmy Roman Lazo |
| **[Reporte](docs/reporte.md)** · `/reporte` | Consolidado de inventario con filtros, totales generales y visibles, impresión y exportación CSV. HU08. | Luis Aaron Sanchez Canales |

## Estructura del código

| Dónde | Qué se trabaja allí |
|---|---|
| [`main.py`](main.py) y [`app.py`](app.py) | Arranque, opciones de línea de comandos y registro de rutas Flask por módulo. |
| [`modelos.py`](modelos.py) y [`inventario.py`](inventario.py) | Entidades, validación, movimientos, pedidos, proyección y reposición. |
| [`repositorio.py`](repositorio.py) y [`schema.sql`](schema.sql) | Conexión SQLite, consultas, tablas y transacciones. |
| `modulos/<módulo>/rutas.py` | Rutas que reciben formularios y preparan datos para la pantalla. Usa `inventario_actual()` para acceder al servicio ya conectado a SQLite. |
| `templates/`, `static/css/` y `static/js/modulos/` | HTML, estilos y JavaScript por pantalla. `base.html`, `base.css` y `base.js` comparten el diseño y las utilidades. |
| [`demo.py`](demo.py) y `test_*.py` | Datos ficticios y pruebas automatizadas. |
| [`docs/`](docs/modulos-implementados.md) | Archivos asignados a cada integrante, conexión al backend, SQL y criterios de los mockups. |
| [`docs/trello-tf.md`](docs/trello-tf.md) | Estructura lista para reconstruir el tablero Trello del TF/TB2, tarjetas, responsables, HU, pruebas y evidencias. |

Las pantallas comparten el mismo stock en SQLite. Movimientos modifica el físico. Un pedido registrado añade unidades en camino, y al recibirlo esas unidades pasan al físico. Productos, Panel, Reposición y Reporte leen los cálculos del mismo servicio, así el proyectado y la sugerencia coinciden entre vistas.

## Orden de trabajo y merges

El responsable de cada etapa actualiza su rama desde la principal antes de conectar su vista. Registra su Blueprint en `crear_app`, en [`app.py`](app.py), y retira el GET provisional de su módulo. Ronal incorpora cada entrega cuando recibe la rama y la evidencia de pruebas.

| Orden | Periodo de trabajo | Entrega con pruebas | Merge de Ronal |
|---|---|---|---|
| 1. **Pendientes** | 1–2 dic. | Miércoles 2, 13:00 | Miércoles 2, 15:00 |
| 2. **Reposición** | 2–3 dic. | Jueves 3, 14:00 | Jueves 3, 16:00 |
| 3. **Reporte** | 3–4 dic. | Viernes 4, 11:00 | Viernes 4, 13:00 |

Fechas de diciembre de 2026, en horario de Lima. El equipo repite las pruebas integradas el **viernes 4 de 13:00 a 17:00**. El cierre interno es a las **18:00**. El orden permite verificar los pedidos de Reposición en Pendientes y comparar Reporte contra ambos módulos. [Cronograma y recorrido final](docs/cronograma-integracion.md).

## Pruebas y entrega de cada módulo

La suite existente cubre las reglas de inventario, las rutas web implementadas y la persistencia SQLite. Cada responsable añade su archivo de pruebas y ejecuta el comando de su módulo cuando ese archivo esté creado.

| Módulo | Comando | Caso mínimo |
|---|---|---|
| Pendientes | `python -B -m unittest -v test_pendientes_web` | Recepción parcial, completa y rechazada. El proyectado se conserva al recibir. |
| Reposición | `python -B -m unittest -v test_reposicion_web` | El lote válido aparece en Pendientes. Un lote inválido conserva los datos anteriores. |
| Reporte | `python -B -m unittest -v test_reporte_web` | Filtros, totales y coherencia después de recibir mercancía. |

Antes de pedir el merge, ejecuta la suite completa con `python -B -m unittest -v` y comparte el resultado, la rama o el PR y las capturas indicadas en tu guía.

Después del tercer merge, vuelve a correr la suite completa en la rama principal y abre una demo en una base nueva:

```powershell
python -B -m unittest -v
python main.py --demo --db datos/validacion-final-2026-12-04.sqlite3
```

Usa otro nombre de archivo si ya utilizaste esa base. El recorrido final comprueba que una salida inválida se rechaza, la recepción conserva el proyectado, el pedido creado en Reposición aparece en Pendientes y los datos coinciden en Reporte y persisten al reiniciar. [Pasos y resultados esperados](docs/cronograma-integracion.md#prueba-final-del-viernes-4).
