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
