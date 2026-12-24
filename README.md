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
- **Requiere** `dkl-ddm` 1.9.0 o superior (desde dbext 1.9.0; 1.8.1 a 1.8.4 pedían 1.8.1, 1.8.0 pedía 1.8.0 y antes 1.6.1) y sesión de V12. Usa la base y los privilegios del usuario.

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

### Para agentes de IA: mapa y consultar, en texto (1.8.3)
Dos rutas más del mismo servicio, pensadas para un agente de IAE (agent.induxsoft.net). Responden **texto** (no JSON),
siempre con HTTP 200, y trabajan con la base y los privilegios del usuario de la sesión.

| Ruta | Qué hace |
|---|---|
| `GET` o `POST /!/dbext/ddm/map/` | **Mapa**: una línea por informe o tablero que ese usuario puede ejecutar: `nombre \| título \| cuándo usarlo (la nota, sin «Necesita…» ni «Cuadra con…», hasta 260 caracteres) \| params \| columnas o indicadores`. Los parámetros que se repiten en 3 o más informes se explican una vez al principio y en cada línea van solo por nombre. Es el **contexto variable** del motor (`context { endpoint }` del `.iae`, `get_var_context`) |
| `POST /!/dbext/ddm/query/` | **Consultar**: hasta 5 consultas independientes; la respuesta, en bloques como la de IVÁN. Es una herramienta remota del motor (`answer: ai`) |

**Sesión.** Las dos leen la sesión de V12 de `user_sid` (primer nivel del JSON) o de `params.user_sid` (como la manda el
motor de IAE), y la verifican como el proveedor de identidad de V12 (`dbr.reconnect` con la conexión del sitio y el
usuario de `sys_session`); después dejan el usuario y la conexión en `session/user` y `session/idp/database`, donde
los buscan los privilegios. Sin `user_sid` usan la sesión del navegador (cookie). Sesión ausente, inventada, cerrada
(V12 cierra la anterior cuando el usuario inicia otra) o de otro sitio: «Sin una sesión válida de V12 no hay informes
ni datos…», y nada más. No escriben la sesión ni en la respuesta ni en bitácoras.

**Caché.** La descripción de cada informe se guarda en la caché del modelo de su paquete
(`data/dbext/ddm/<paquete>/map-<md5 del archivo>.json`, por firma del `.ddm`, el título, la nota y la acción del
índice; el instalador la borra con las demás). El filtro por privilegios se aplica en cada petición, y consultar
revisa el privilegio de cada consulta (`dbext.ddm.run`).

**Consultar.** Cuerpo: `{"queries": [{…}, …]}`, o una sola consulta en el primer nivel; también dentro de `data` (el
`_data` de la intención, como lo manda el motor). Cada consulta:

| Campo | |
|---|---|
| `name` | informe o tablero del mapa |
| `params` | sus parámetros. Un periodo `{"from","to"}`; también `["aaaa-mm-dd","aaaa-mm-dd"]` o `"aaaa-mm-dd..aaaa-mm-dd"` |
| `order` | `columna` o `-columna` (de mayor a menor); el servicio ordena |
| `limit` | renglones que se muestran (20 si no se dice, 100 a lo más). `[totales]` siempre es de todos |
| `compare` | otro periodo: `{"from","to"}` (va al parámetro de periodo del informe; en un tablero, a `period`) o `{"<parámetro>": valor}`. Agrega `_referencia`, `_diferencia` y `_variacion_pct` a cada cifra y a los totales, calculados en el servidor. Si el informe agrupa por tiempo (mes, día), cada renglón se compara con el de la misma posición |
| `share` | una columna numérica: agrega `<columna>_pct_del_total` (renglón entre total, por 100) |

- **Parámetros evidentes:** un nombre que el informe no recibe se toma por el que sí, si es evidente (mismo nombre en
  otras mayúsculas; uno contiene al otro, como `fecha_corte` y `corte` o `periodo` y `period`; o la forma del valor:
  un periodo o una fecha cuando el informe tiene uno solo de esa clase) y se avisa (`aviso|Se tomó …`). Si no, el error
  dice cuáles recibe.
- **Nombres por códigos (1.9.0):** los parámetros que declaran `lookup` (dkl-ddm 1.9, ver «De un nombre al código»)
  los resuelve el motor con su buscador. Coincidencia exacta de código, una sola, o una y solo una con el nombre exacto:
  se usa y se avisa. Ninguna: «No encontré ningún producto con «…»… no prueba que no exista», sin datos. Varias
  (incluidas dos con el mismo nombre exacto): un bloque **`[opciones N]`** por parámetro, nunca en `[resultado]`, y
  ningún dato de esa consulta. Sin buscador o sin su privilegio, el valor va tal cual. Respaldo para paquetes viejos:
  un parámetro **sin** `lookup` cuyo título dice «código» se busca con el buscador del índice por convención
  (`<paquete>.<parámetro>s_buscar` o `…es_buscar`), con las mismas reglas (`elem.lookup_one`).
- **Errores:** cada consulta falla sola (`Error en la consulta N: …`) y dice cómo corregirla; un nombre que no existe
  trae los más parecidos.

```text
[consulta 1]
informe|ventas.netas_por_producto|Ventas netas por producto
params|periodo=2026-01-01..2026-12-31
orden|-ventas
renglones|10
[resultado 1]
Producto|cantidad|bruto|descuento|ventas|impuestos|total|ventas_pct_del_total
FLETE — Servicio de flete|53|530000|20500|509500|81520|591020|56.97
hay_mas|si|se muestran 1 de 10 renglones; los totales son de todos
[totales 1]
ventas|894308.37
…
[consulta 2]
tablero|ventas.utilidad|Utilidad
periodo|2026-11-01..2026-11-30
[indicadores 2]
k4|Margen|39.36 %
[tabla 2 t1]|Los 20 productos con más utilidad (ventas.utilidad_mejores)
…
aviso|Se tomó 'periodo' como 'period' (ventas.utilidad recibe period).
```

Opciones (1.9.0): una por renglón; **la primera columna es el valor que se manda** en el parámetro. Hasta 20, con
las columnas del buscador que ayudan a distinguir (unidad, línea, RFC…):

```text
[consulta 1]
informe|ventas.producto_mes
[opciones 1]
informe|ventas.producto_mes
parametro|producto
buscado|pizza
codigo|producto|unidad|tipo|linea
LKP-HW1|Pizza Hawaiana|Bulto|Inventariable|Línea predeterminada
LKP-HW2|Pizza Hawaiana |KG|Inventariable|Línea predeterminada
hay_mas|no
aviso|Hay 2 productos que coinciden con «pizza» (producto): elija uno y mande su codigo. Pregunte al usuario cuál y consulte con ese valor.
```

### De un nombre al código (`lookup`, 1.9.0)

Un parámetro de un `report` puede declarar qué informe convierte un nombre en su código (dkl-ddm 1.9,
`ESPEC-report-dashboard.md` §3.10):

```dkl
param "producto" string title "Producto (código)" lookup "ventas.productos_buscar"
param "producto" string title "Producto (código)" lookup "ventas.productos_buscar" column "codigo"
```

El primer parámetro del buscador recibe el texto; el valor sale de la primera columna (o de `column`) y el nombre, de
la segunda (o de la primera que no sea `column`). El buscador puede estar en otro paquete: `dbext` le da al motor el
puntero `cfg.lookup` (`dbext.ddm.__lookup_fetch`), que lo encuentra en `sys_ddm_index` y revisa su privilegio.

- **Describir** (`GET /!/dbext/ddm/<nombre>/`) trae `lookup` y `column` en los parámetros que los declaran. El **mapa**
  dice «o nombre» en esos parámetros.
- **Servicio JSON:** solo con **`"lookup": 1`** en el cuerpo (`POST /!/dbext/ddm/<nombre>/`); sin él, responde igual que
  antes (el texto va como código).
  - Resuelto: `{"success": true, "data": {…, "rows": […], "lookups": […]}}`; `lookups` dice qué se tomó (`param`,
    `text`, `status`, `report`, `column`, `value`, `name`).
  - Con opciones, **el informe no se ejecuta**: `{"success": false, "code": "lookup_options", "message": "Hay 2
    productos que coinciden con «pizza»…", "lookups": [{…, "columns": […], "rows": […], "more": false}]}`, **sin
    `data`**: quien no conozca `code` muestra el mensaje y nunca confunde opciones con datos.
  - Sin coincidencias: `"code": "lookup_none"`, igual. Los demás errores no cambian (sin `code`).
- Desde DKL: `dbext.ddm.lookup(db, nombre, params)` → `{status, params, lookups}` (lo de `elem.lookup`).

Pruebas: `pruebas/ddm/servicio.py`, `pruebas/ddm/agente.py` y `pruebas/ddm/lookup.py` (ver `test.md`).

Respuesta, siempre HTTP 200: `{"success": true, "data": …}` o `{"success": false, "message": "…"}`.

- Solo se ejecuta lo que declara `action` (el privilegio de V12). Un `element` sin acción (por ejemplo un buscador) se
  indexa y se describe, pero no se ejecuta por el servicio (`"executable": false`).
- Las operaciones que escriben responden que todavía no están disponibles.
- Cada petición carga solo el DDM de lo que se pide; el motor de elementos se carga solo en estas rutas.
- Desde DKL, sin HTTP (después de `include "dbext/_lib/ddm.dkh"` en el cuerpo del punto de entrada):
  `dbext.ddm.search(db, q, kind, pack)`, `dbext.ddm.describe(db, nombre)` y `dbext.ddm.run(db, nombre, cuerpo)`. Los
  errores son `rise_error(código HTTP, mensaje)`.
