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
