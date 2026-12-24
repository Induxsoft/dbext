# Dbext (Utilidades generales).
El paquete Dbext (Utilidades generales) de V12 es el módulo que reúne un conjunto de bibliotecas y aplicaciones de utilidad general diseñadas para simplificar y optimizar el desarrollo y la operación del sistema. Su propósito es proporcionar herramientas transversales que soporten la administración de variables, privilegios, flujos de autorización y servicios básicos que otros módulos del ERP utilizan como base.


## Manual del usuario

El manual de usuario está disponible aquí: <https://docs.induxsoft.net/es/productos/v12/users/dbext/>

## Código fuente

Todo el código está disponible en la carpeta [src](https://github.com/Induxsoft/dbext/tree/main/src) 



## Servicio de DDM (`/!/dbext/ddm/`)

Desde la versión 1.7.0, para que un agente o una página encuentre qué `element`, `report` o `dashboard` de los paquetes
responde una pregunta, lo describa y lo ejecute **sin abrir los DDM de todos los paquetes**. Es solo de consulta: no
escribe nada en la base.

- **Índice:** tabla `sys_ddm_index` (un renglón por construcción: `name`, `kind`, `pack_id`, `title`, `description`,
  `action`, `file`). La llena el instalador de cada paquete que trae la carpeta `_ddm/` (`v12` 1.0.257,
  `v12.ddm.index.dk`); un paquete sin `_ddm/` se instala igual que antes. El índice copia, no interpreta: `title` y
  `description` son el `title` y la `note` que declara el `report`, el `dashboard` o el `element` (vacíos si no los
  declara).
- **Requiere** `dkl-ddm` 1.8.1 o superior (desde dbext 1.8.1; 1.8.0 pedía 1.8.0 y antes 1.6.1) y sesión de V12. Usa la base y los privilegios del usuario.

| Ruta | Qué hace |
|---|---|
| `GET /!/dbext/ddm/?q=…&kind=…&pack=…` | Busca en el índice (nombre, título y descripción). No carga DDM. Solo devuelve lo que el usuario puede ver. Desde 1.7.1 no exige todas las palabras: primero lo que tiene todas y después lo que tiene algunas (ver «Cómo busca») |
| `GET /!/dbext/ddm/<nombre>/` | Describe: carga ese DDM y devuelve, ya resuelto, `title` y `note` del modelo y además: parámetros, grupo y medidas (informe; en uno `from sql`, desde 1.7.1, también sus columnas: ver «Columnas de un informe `from sql`»); periodo, indicadores, gráficas y tablas (tablero); campos, claves y cada operación con si escribe, su acción, `when`, lo que fija, exige y valida, y sus ganchos (elemento) |
| `POST /!/dbext/ddm/<nombre>/` | Ejecuta. Informe: `{"params": {…}, "limit": n}` (`limit` desde 1.8, ver «Cuántos renglones»). Tablero: `{"params": {…}}` da su plan; con `"run": 1`, todo calculado. Elemento: `{"id": n}` o `{"key": {…}}` para `read`; si no, `list` (`filter`, `order`, `page`, `size`, `fields`; `order` y `fields` también como texto: `"-fecha, folio"`) |

### Cuántos renglones: `limit` (1.8)
- Un informe (y cada tabla y gráfica de un tablero con `"run": 1`) trae a lo más `limit` renglones del último nivel: **200** si no se indica, **2000** a lo más (un número mayor se toma como 2000; 0, negativo o no numérico es error con mensaje). Antes, con más de 2000 renglones el servicio respondía «demasiados renglones» y nada más.
- El corte es en el orden del informe (`dkl-ddm` 1.8, `cfg.report_limit`). Desde 1.8.1, si los grupos son a lo más 10000 (`report_max_rows`), se traen todos en la consulta de siempre y los totales se suman de ellos; si son más, el corte va en el SQL y la cuenta y los totales salen de consultas aparte. Así pedir 200 nunca tarda más que pedir todo.
- Los indicadores de un tablero dan error si sus renglones pasan de 10000 (antes, 2000).
- **`totals` y `count` son siempre de todo.** La respuesta trae además `truncated` (`true` si faltaron renglones) y `rows_total` (cuántos tiene completo). Para «los principales», un informe con `order` (por ejemplo `-saldo`) da los de mayor importe primero.
- Los indicadores de un tablero se calculan con todos los renglones de sus informes.
- Desde DKL: `dbext.ddm.run(db, nombre, {"params": {…}, "limit": n})`. Quien llama al motor directamente (las pantallas) sin `report_limit` recibe lo mismo que antes.

### Parámetros que no existen (1.8.2)
- Al ejecutar un informe o un tablero, un nombre en `params` que no declara es error (`success` false) que dice cuál no existe y cuáles recibe. Antes se ignoraba en silencio: `periodo` a un tablero, que solo recibe `period`, lo calculaba con su periodo por omisión.
- Un tablero recibe solo `period`; un informe, sus `param` (los da «describir»). Los elementos (`list`, `read`) no cambian.
- Solo aplica al servicio: las pantallas llaman al motor directamente.

```text
POST /!/dbext/ddm/ventas.utilidad/   {"params": {"periodo": "month"}}
{"success": false, "message": "El tablero 'ventas.utilidad' no tiene el parámetro 'periodo'. Recibe: period."}
```

```json
POST /!/dbext/ddm/cxc.documentos_al_corte/   {"params": {"corte": "2026-12-23"}, "limit": 20}
{"success": true, "data": {"rows": [ … 20 … ], "totals": {"saldo": …, "saldo_mn": …}, "count": 29561,
 "truncated": true, "rows_total": 29561, …}}
```

### Cómo busca (1.7.1)
- Cuenta cada palabra de `q` sin acentos ni mayúsculas y sin las palabras vacías («el», «de», «qué», «me», «cuánto»,
  «los»…). «sin» y «no» sí cuentan.
- Cada palabra se busca por una raíz simple, como inicio de palabra: se le quita el plural (`es`, `s`), el «se» de un
  infinitivo, la terminación `ar`/`er`/`ir` o la vocal final (`a`, `e`, `o`), sin bajar de 4 letras. Así «ventas»
  encuentra «venta» y al revés, y «clientes», «cliente». No hay sinónimos: «venderse» encuentra «vende» y «vendido»,
  no «venta». La `note` debe llevar las palabras con que se pregunta.
- Orden: primero por cuántas palabras coinciden; a igual número, pesa más la que está en el nombre o el título (2) que
  la que está solo en la descripción (1); después `kind` y `name`.
- Cada resultado trae además `matched` (cuántas palabras coincidieron) y `terms` (cuántas contaron). `matched` igual a
  `terms` es que tiene todas. Si `q` solo trae palabras vacías, `terms` es 0 y responde como sin `q`.

### Columnas de un informe `from sql` (1.7.1)
- Describir un informe `from sql` trae `columns`: `[{"name", "type"}]`, con `type` `string`, `decimal`, `datetime`,
  `time` o `bool`. Las da el motor (`elem.__sql_cols`): corre la consulta con los parámetros por omisión, sin traer
  renglones (`LEFT JOIN … ON 1 = 0`) y en una transacción de solo lectura. Son las mismas que da ejecutar.
- Se guardan en la caché del modelo (`data/dbext/ddm/<paquete>/cols-<md5 del archivo>.json`, por firma del modelo y
  motor); el instalador la borra con las demás al reindexar.
- Si la consulta falla, describir responde igual, sin `columns` y con `columns_error` (el motivo). El fallo no se
  guarda.
- Un informe `of element` y un tablero no cambian.

Pruebas: `pruebas/ddm/servicio.py` (ver `test.md`).

Respuesta, siempre HTTP 200: `{"success": true, "data": …}` o `{"success": false, "message": "…"}`.

- Solo se ejecuta lo que declara `action` (el privilegio de V12). Un `element` sin acción (por ejemplo un buscador) se
  indexa y se describe, pero no se ejecuta por el servicio (`"executable": false`).
- Las operaciones que escriben responden que todavía no están disponibles.
- Cada petición carga solo el DDM de lo que se pide; el motor de elementos se carga solo en estas rutas.
- Desde DKL, sin HTTP (después de `include "dbext/_lib/ddm.dkh"` en el cuerpo del punto de entrada):
  `dbext.ddm.search(db, q, kind, pack)`, `dbext.ddm.describe(db, nombre)` y `dbext.ddm.run(db, nombre, cuerpo)`. Los
  errores son `rise_error(código HTTP, mensaje)`.
