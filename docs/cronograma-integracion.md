# Mundo 3D · Cronograma de entregas, merges y pruebas

**Del martes 1 al viernes 4 de diciembre de 2026. Horario de Lima (UTC−05:00).** El viernes 4 a las 18:00 es el cierre interno. El orden de incorporación es **Pendientes → Reposición → Reporte → prueba final**.

Ronal Eucebio Asencio Minaya ya completó Panel, Productos y Movimientos. En estas etapas espera el aviso de cada entrega verificada y hace su merge. Los responsables implementan, prueban y preparan sus ramas para entregar.

## Orden y fechas

| Etapa | Ventana y entrega | Prueba que entrega el responsable | Merge de Ronal y paso siguiente |
|---|---|---|---|
| **1. [Pendientes](pendientes.md)** | **1 al 2 dic.** Alanis Kiara Barboza Villafuerte hace la lista y «Anotar pedido». Alvaro Aaron Rojas Baca hace «Confirmar recepción», las rutas y sus pruebas. Entrega el **mié. 2 a las 13:00**. | `test_pendientes_web.py`, capturas de lista y modal, y evidencia de recepción parcial, completa e inválida. | **Mié. 2 a las 15:00**. Después, Jkarbith incorpora la base actualizada y verifica que sus pedidos aparezcan en Pendientes. |
| **2. [Reposición](reposicion.md)** | **2 al 3 dic.** Jkarbith Karoll Jimmy Roman Lazo trabaja controles, sugerencias, selección y creación de pedidos. Desde el merge de Pendientes verifica la conexión con SQLite. Entrega el **jue. 3 a las 14:00**. | `test_reposicion_web.py`, captura de la tabla y evidencia de un lote válido y de un lote inválido que se revierte completo. | **Jue. 3 a las 16:00**. Después, Luis incorpora la base actualizada y compara Reporte con los datos ya integrados. |
| **3. [Reporte](reporte.md)** | **3 al 4 dic.** Luis Aaron Sanchez Canales trabaja filtros, tarjetas, totales, impresión y exportación. Desde el merge de Reposición valida el consolidado contra los otros módulos. Entrega el **vie. 4 a las 11:00**. | `test_reporte_web.py`, captura con filtros y totales, y evidencia de impresión o descarga según las acciones implementadas. | **Vie. 4 a las 13:00**. Con los seis módulos ya conectados, el equipo repite las pruebas en la rama principal. |
| **4. Prueba final** | **Vie. 4, de 13:00 a 17:00**. Alvaro corre la suite completa en la rama principal y cada responsable revisa su vista en una base demo nueva. | Salida de la suite, capturas y resultado del recorrido completo de inventario. | **Vie. 4 a las 18:00**, cierre interno. Se reserva la última hora para repetir una prueba o incorporar una corrección ya validada por su responsable. |

Mientras espera el merge anterior, cada responsable puede preparar su HTML, CSS y JavaScript con los datos disponibles. La conexión definitiva de su ruta y las pruebas cruzadas se hacen con la rama principal actualizada.

## Qué entregar antes de cada merge

1. Actualiza tu rama desde la rama principal y registra **tu único Blueprint** en `crear_app`, dentro de [app.py](../app.py). Quita el decorador provisional de tu GET y conserva los de las vistas que siguen pendientes. En el último cambio, Luis retira la función provisional completa. Cada responsable entrega su propio cambio de `app.py` después del merge anterior.
2. Crea y ejecuta el archivo de pruebas de tu etapa. Usa una base SQLite de prueba y comprueba la ruta web y el estado guardado. Después corre la suite completa.

   | Módulo | Comando para su responsable | Casos mínimos |
   |---|---|---|
   | Pendientes | `python -B -m unittest -v test_pendientes_web` | Anotar un pedido, recibir 3 y luego 5, conservar el proyectado en 20 y rechazar una recepción que exceda el saldo. |
   | Reposición | `python -B -m unittest -v test_reposicion_web` | Listar sugerencias positivas, guardar un lote válido visible en Pendientes y confirmar que un lote inválido deja SQLite sin escrituras parciales. |
   | Reporte | `python -B -m unittest -v test_reporte_web` | Verificar totales, filtros, estado vacío y coherencia tras recepción. Si hay exportación, comprobar el formato y que respete los filtros activos. |

3. Ejecuta `python -B -m unittest -v` y comparte con Ronal el resultado, el enlace de tu rama o PR y las capturas de tu guía. Si falla una prueba, el responsable corrige y vuelve a ejecutar las comprobaciones. Ronal hace el merge cuando recibe la entrega validada. Tras el merge, el responsable abre su ruta desde la rama principal y confirma que sigue disponible antes de dar paso a la siguiente conexión.

## Prueba final del viernes 4

En la rama principal, después del último merge, corre `python -B -m unittest -v`. Deben pasar las pruebas existentes y las incorporadas por los tres módulos. Arranca la aplicación con un archivo demo nuevo:

```powershell
python main.py --demo --db datos/validacion-final-2026-12-04.sqlite3
```

Si ya usaste ese archivo, elige otro nombre para empezar con los datos iniciales de la demo. Abre [http://127.0.0.1:8000](http://127.0.0.1:8000) y realiza este recorrido:

1. Comprueba que abren las seis secciones. En Productos, `FIL-014` parte con **12 físicas, 8 en camino, 20 proyectadas y 10 sugeridas**.
2. En Movimientos, intenta una salida de **15** con **12** disponibles y comprueba que se rechaza. Verifica que el físico siga en 12.
3. En Pendientes, recibe **3** y luego **5**. Comprueba en Productos y Reporte que queda **20 físicas, 0 pendientes y 20 proyectadas**. Movimientos debe mostrar las dos entradas de recepción y la sugerencia debe seguir en **10**.
4. Desde Reposición, crea el pedido de **10** para `FIL-014`. El pedido aparece en Pendientes, el físico queda en **20**, el proyectado sube a **30** y el producto deja de aparecer entre las sugerencias.
5. En Reporte, filtra por categoría y comprueba que su pie y su descarga, si está habilitada, coinciden con las filas correspondientes. Reinicia usando el mismo SQLite y vuelve a verificar el pedido recién creado y los saldos.

Guarden la salida de las pruebas y una captura de la secuencia. Si el recorrido integrado presenta un fallo, el responsable del módulo afectado prepara la corrección y comparte una nueva prueba antes de que Ronal incorpore ese cambio.
