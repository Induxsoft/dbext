# Pruebas de dbext

## Servicio de DDM (`/!/dbext/ddm/`)

`pruebas/ddm/servicio.py` prueba el servicio por HTTP contra un V12 de laboratorio con `ventas` y `ventas2` indexados,
un usuario `ADMIN` y otro (`PRUEBA`) con solo el privilegio `VD34`, los dos con contraseña vacía:

```
MYSQL_PWD=… python3 -I pruebas/ddm/servicio.py --host v12rbc.localhost --raiz /srv/v12lab/dkrbc \
  --mysql "-uv12req -h127.0.0.1 --ssl-mode=REQUIRED v12r_vd"
```

Sin `--mysql` se omite el caso de la consulta que falla (renombra un momento la tabla `existencias`: solo en una base
de laboratorio). Sale con 0 si pasan todas.

| Caso | Espera |
|---|---|
| Buscar «utilidad producto» | primero `matched` = 2, después `matched` = 1; `terms` = 2; los campos de antes más `matched` y `terms` |
| «cuánto me deben los clientes» | `terms` = 2 (sin palabras vacías); trae `ventas2.saldos` y `ventas2.antiguedad` |
| Solo palabras vacías («qué de el me») | `terms` = 0, lo mismo que sin `q` |
| «cobranzas», «COBRÁNZA»; «existencias»/«existencia»; «utilidades» | plural, acentos y mayúsculas no importan |
| «margen» | primero lo que lo tiene en nombre o título |
| `kind`, `pack`, `kind` inválido, `q` con `%`, `_` y comilla | filtran; mensaje con HTTP 200; sin error de SQL |
| Usuario con solo `VD34` | solo ve `VD34` y lo que no tiene acción; describir o ejecutar `VD31` da «privilegio» |
| Sin sesión | «Inicie sesión», HTTP 200 |
| Describir `ventas.utilidad_total` (from sql) | los campos de antes y `columns` (8, con tipo); se guarda `cols-*.json`; con caché, las mismas; iguales a las de ejecutar |
| Describir con la tabla `existencias` renombrada | `success` true, sin `columns`, `columns_error` con el motivo; no se guarda |
| Describir informe `of element`, tablero, `element` | sin `columns`; igual que en 1.7.0 |
| Ejecutar informe, tablero (plan y `run`), `list` con `order`/`fields` de texto | `success` true |
| `element` sin acción; operación que escribe | no se ejecuta; «afecta datos» |

### `limit` (1.8)

`lab/svc.py` de la tarea `20261224-0430-ddm-muchos-renglones` (en `dkl-ddm_qa/hallazgos/2026-12-24-dkl-ddm-1.8.0/`) lo prueba por HTTP contra un V12 de laboratorio con los `_ddm/` de los paquetes indexados.

| Caso | Espera |
|---|---|
| `cxc.documentos_al_corte`, `ventas.utilidad_partidas` (`from sql` plano), `ventas.netas_por_cliente`, `ventas.por_facturar`, `ventas.netas_por_mes`, `inventario.valor_actual` con `limit` 2000 | `truncated` false, `rows_total` = renglones |
| Los mismos sin `limit` | 200 renglones a lo más, `rows_total` de todo |
| `limit` 1, 3 y `"5"` (texto) | los primeros `limit` renglones de la respuesta completa; `totals` y `count` iguales; `truncated` true si faltan |
| `limit` 0, -1, `"x"` | `success` false, «limit debe ser un número de 1 a 2000.» |
| `limit` 2001 | se toma como 2000 |
| Tablero `ventas.utilidad` con `run` y `limit` 2 | tablas de 2 renglones con `truncated`; indicadores y totales iguales que con 2000 |
| Tablero (plan) | sin cambios |
| 1.8.1: `ventas.netas_por_cliente` de un año (más de 2000 clientes, menos de 10000) con `limit` 200 | una sola consulta (tarda lo mismo o menos que con `limit` 2000), `totals` iguales a los de 2000 |

### Parámetros que no existen (1.8.2)

`pruebas/ddm/servicio.py`, sección «Parámetros que no existen».

| Caso | Espera |
|---|---|
| Tablero `ventas.utilidad` con `periodo` (plan y `run: 1`) | `success` false: «El tablero 'ventas.utilidad' no tiene el parámetro 'periodo'. Recibe: period.» |
| Tablero `ventas.utilidad` con `run: 1` y `period` de noviembre | `success` true y `period.from` = 2026-11-01 |
| Informe `ventas.utilidad_total` con `period` | `success` false: nombra `period` y, tras «Recibe:», sus parámetros (`periodo`, …) |
| Informe con dos que no existen (`desde`, `hasta`) | «no tiene los parámetros 'desde', 'hasta'» |
| Informe con sus parámetros (`periodo`) y `limit` | responde como antes |
| Las pantallas (VD31–VD34, logística) | no pasan por `dbext.ddm.run`: llaman a `elem.report` directamente |

### Para agentes: mapa y consultar (1.8.3)

`pruebas/ddm/agente.py` prueba `/!/dbext/ddm/map/` y `/!/dbext/ddm/query/` por HTTP contra un V12 de laboratorio con
los `_ddm/` de `ventas`, `cxc` e `inventario` indexados, un usuario `ADMIN` y otro sin `VD31` (`VENDEDOR`), los dos con
contraseña vacía. V12 cierra la sesión anterior de un usuario cuando inicia otra: no correrla a la vez que
`servicio.py`.

```
python3 -I pruebas/ddm/agente.py --host v12ri1.localhost --raiz /srv/v12lab/dkri1 --admin ADMIN --limitado VENDEDOR
```

| Caso | Espera |
|---|---|
| Mapa con `user_sid`, con `params.user_sid` (como el motor) y con la cookie | el mismo texto, `text/plain`, HTTP 200; una línea por informe o tablero ejecutable; sin elementos ni informes sin acción |
| Mapa: parámetros comunes, tablero, nota | «Parámetros que se repiten» una vez; en la línea, solo el nombre; el tablero con `[tablero]` e indicadores; la nota cortada en «. », no en `cxc.documentos_al_corte` |
| Caché del mapa | `map-*.json` en la caché de cada paquete; en caliente, el mismo texto |
| Usuario sin `VD31` | su mapa no nombra la utilidad; pedir `ventas.utilidad_total` o `ventas.utilidad` por nombre: «No tiene el privilegio… (VD31)», sin datos |
| Sesión ausente, inventada, cerrada (el usuario inició otra), con comilla, de más de 64 | mapa y consultar: «Sin una sesión válida de V12…», sin una sola línea con datos |
| La sesión en la respuesta | nunca aparece |
| `order` `-ventas`, `limit` 3, `share` | de mayor a menor; `ventas_pct_del_total` = renglón / total × 100; `hay_mas` |
| Periodo como lista y `compare` `{from,to}` en un informe por mes | `params` y `comparado` con las fechas; `_referencia`, `_diferencia`, `_variacion_pct`; totales comparados; aviso de comparación por posición |
| `fecha_corte` por `corte`; `periodo` a un tablero | se toma el que recibe y se avisa |
| `desde`/`hasta` | error de esa consulta con «Recibe: …» |
| Nombre de producto que existe, que no aparece, informe que no existe y una buena, en una sola petición | cuatro bloques: el primero con el aviso del código; el segundo «No encontré… no prueba que no exista» sin datos; el tercero con los parecidos; el cuarto con sus totales |
| 6 consultas | solo 5, con aviso |
| Privilegio quitado entre el mapa y la consulta (manual, 2026-12-24: grupo del usuario dado de baja un momento) | el mapa ya no lo nombra y consultar lo niega; al devolverlo, vuelven |
| Cliente por nombre (con `cxc.clientes_buscar`, cxc 1.7.0): que no aparece; con varias coincidencias | «No encontré ningún cliente…»; «Hay N clientes que coinciden…» con código\|nombre (1.8.4) |
| `servicio.py` | lo mismo que con 1.8.2 (el servicio JSON no cambia) |
| `lookup.py` (1.9.0, con dkl-ddm 1.9.0 y ventas 1.12.0, cxc 1.8.0, cxp 1.11.0): servicio JSON sin `"lookup": 1` | igual que antes: el nombre va como código, sin `lookups` ni opciones |
| Servicio JSON con `"lookup": 1`: un renglón, el código en minúsculas, dos con el mismo nombre (laboratorio: «Pizza Hawaiana» y «Pizza Hawaiana »), más de 20, ninguno, dos parámetros con opciones, uno resuelto y otro sin coincidencias, cliente, proveedor, informe que no existe | `data.lookups` con lo que se tomó; `lookup_options` / `lookup_none` con `message` y `lookups`, **sin `data`**; 20 opciones y `more: true`; los errores de hoy, sin `code` |
| Describir y mapa | `lookup` en los parámetros que lo declaran; «o nombre» en el mapa |
| Consultar: dos nombres con opciones, más de 20, elegir la opción (mandar el código), un solo renglón | dos bloques `[opciones N]` sin `[resultado]`, con el código primero y `hay_mas`; 20 y `hay_mas\|si`; sin opciones; aviso del código |
| `agente.py` y `servicio.py` con 1.9.0 | iguales (51 de 51; en `dkri1`, `servicio.py` 40 de 48: las 8 que fallan piden `ventas2`, que esa raíz no tiene) |
| Búsqueda (`GET ?q=`) con 1.9.0 | igual que antes (la respuesta es una lista: no se toma por la de opciones) |

## Privilegios previos (1.11.0, Mercurio)

Esta versión exige privilegios que antes no se pedían. `_install/privilegios_previos.dk` los otorga **una sola vez por base**
a quien ya usaba la función (reglas en `_install/privilegios_previos.json`; marca en `globalvar.priv_previos_dbext`).
Lista completa y por qué: `v12_qa/herramientas/mercurio/reemplazo/` (`privileges.json`, `LEEME.md`).

| Privilegio | Lo reciben |
|---|---|
| `XB82` | los grupos con XB80 |
| `XB213` | los grupos con XB210 |

| Caso | Qué hacer | Resultado esperado |
|---|---|---|
| PP1 | Actualizar (sube `schema_ver`) una base con la versión anterior y un grupo con el privilegio previo, sin el nuevo | La bitácora de `install.dkl` dice «PRIVILEGIOS QUE ESTA VERSIÓN EXIGE…»; el grupo tiene el nuevo; `priv_previos_dbext` lista los privilegios |
| PP2 | Un grupo sin ningún privilegio previo | No recibe nada (salvo las reglas de todos los grupos) |
| PP3 | Quitar a un grupo el privilegio otorgado y volver a correr `install.dkl` | No se le devuelve («ya otorgado antes») |
| PP4 | Instalación nueva (el paquete no estaba en `sys_packs`) | Las reglas de todos los grupos no reparten nada; se marcan igual |

## Editor de campos adicionales sin variable (1.11.1, Mercurio)

Ensayo de la actualización (bandeja `20261225-2195`): `/!/dbext/userfields/` sin `?var=` respondía 500 «Tipos no
coinciden» porque el error de `uf_elemento` se perdía dentro del bloque `new p { … }`.

| Caso | Qué hacer | Resultado esperado |
|---|---|---|
| UF1 | `GET /!/dbext/userfields/` sin `?var=` (JSON) | 404 «Indique la variable de campos adicionales…» |
| UF2 | `?var=ventas.venta` (sin `.userfields`) | 404 «… no es una variable de campos adicionales» |
| UF3 | `?var=ventas.venta.userfields` | 200 con `var`, `titulo`, `config` y `sys_recver` |
| UF4 | `?var=nada.userfields` | 404 «No existe la variable…» |
