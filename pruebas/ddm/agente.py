#!/usr/bin/env python3
"""Pruebas de los servicios de DDM en texto para agentes (dbext 1.8.3 y 1.8.4): /!/dbext/ddm/map/ y /!/dbext/ddm/query/.

Uso: python3 -I agente.py [opciones]
  --host v12ri1.localhost     sitio de V12 (por nginx -> FastCGI)
  --admin ADMIN               usuario con todos los privilegios (contraseña vacía)
  --limitado VENDEDOR         usuario sin VD31 (contraseña vacía)
  --raiz /srv/v12lab/dkri1    raíz de Devkron (para revisar la caché del mapa)

Necesita en la base los _ddm/ de ventas, cxc e inventario indexados (ventas.netas_por_producto, ventas.netas_por_mes,
ventas.utilidad, ventas.utilidad_total, ventas.producto_existencias, ventas.productos_buscar, cxc.saldos_por_cliente),
un producto cuya descripción tenga «cemento» y ninguno con «zzqqxx». Ojo: V12 cierra la sesión anterior de un usuario
cuando inicia otra; no use a la vez los mismos usuarios en otra prueba. Sale con 0 si pasan todas.
"""
import argparse, glob, json, os, sys, time, urllib.parse, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="v12ri1.localhost")
ap.add_argument("--admin", default="ADMIN")
ap.add_argument("--limitado", default="VENDEDOR")
ap.add_argument("--raiz", default="/srv/v12lab/dkri1")
a = ap.parse_args()

bien = mal = 0
tiempos = []


def ok(cond, texto):
    global bien, mal
    if cond:
        bien += 1
        print("  bien:", texto)
    else:
        mal += 1
        print("  MAL: ", texto)


def sesion(u):
    d = urllib.parse.urlencode({"dkl_render": "true", "user": u, "pwd": ""}).encode()
    with urllib.request.urlopen(urllib.request.Request("http://" + a.host + "/", data=d), timeout=60) as r:
        j = json.loads(r.read().decode())
    return j["data"]["ids"] if j.get("success") == 1 else None


def texto(ruta, cuerpo=None, cookie=None, metodo="POST"):
    h = {"X-Lab": "1"}
    if cookie:
        h["Cookie"] = "__induxsoft_token=" + cookie
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode()
        h["Content-Type"] = "application/json"
    rq = urllib.request.Request("http://" + a.host + ruta, data=datos, headers=h, method=metodo if datos else "GET")
    t0 = time.time()
    with urllib.request.urlopen(rq, timeout=180) as r:
        st, ct, txt = r.status, r.headers.get("Content-Type", ""), r.read().decode("utf-8")
    tiempos.append((ruta, int((time.time() - t0) * 1000)))
    return st, ct, txt


def mapa(sid, forma="arriba"):
    cuerpo = {"user_sid": sid} if forma == "arriba" else {"context_id": "datos", "user_sid": "", "params": {"user_sid": sid, "context_id": "datos"}}
    return texto("/!/dbext/ddm/map/", cuerpo)


def consulta(sid, data, forma="motor"):
    # Como la manda el motor de IAE: user_sid arriba (o en params) y el _data de la intención en data
    cuerpo = {"intention": "consultar", "user_sid": "", "params": {"user_sid": sid}, "data": data}
    if forma == "arriba":
        cuerpo = dict(data)
        cuerpo["user_sid"] = sid
    return texto("/!/dbext/ddm/query/", cuerpo)[2]


NEG = "Sin una sesión válida de V12"
adm = sesion(a.admin)
lim = sesion(a.limitado)
if not adm or not lim:
    print("no se pudo iniciar sesión con", a.admin, "y", a.limitado)
    sys.exit(2)

print("== Mapa")
for f in glob.glob(os.path.join(a.raiz, "data/dbext/ddm/*/map-*.json")):
    os.remove(f)
st, ct, m1 = mapa(adm)
frio = tiempos[-1][1]
ok(st == 200 and ct.startswith("text/plain"), "HTTP 200 y text/plain (%s)" % ct)
ok(m1.startswith("Informes y tableros de V12 que tu usuario puede consultar ("), "encabezado del mapa")
nombres = [l.split(" ")[0] for l in m1.splitlines() if "|" in l and not l.startswith("-")]
ok(len(nombres) >= 20, "una línea por informe o tablero (%d)" % len(nombres))
ok("ventas.utilidad [tablero] | Utilidad" in m1, "el tablero ventas.utilidad con su marca [tablero]")
ok("indicadores: k1 Venta neta" in m1 and "Margen (%)" in m1, "el tablero trae sus indicadores")
ok("Parámetros que se repiten:" in m1 and "\n- periodo: periodo {from,to}" in m1, "los parámetros comunes se explican una vez")
lin = [l for l in m1.splitlines() if l.startswith("ventas.netas_por_producto |")]
ok(len(lin) == 1 and "params: periodo, linea" in lin[0] and "columnas:" in lin[0], "línea de un informe: params comunes solo por nombre y columnas")
lin = [l for l in m1.splitlines() if l.startswith("ventas.comparativo |")]
ok(len(lin) == 1 and "anterior (periodo {from,to}: " in lin[0], "un parámetro que no se repite trae su tipo y título")
ok(not any(n.startswith(("ventas.impresion", "logistica.unidad ")) for n in nombres), "sin elementos ni informes sin acción")
ok("cxc.documentos_al_corte sumados" in m1, "la nota se corta en «. », no en el punto de un nombre")
ok(adm not in m1, "el mapa no trae la sesión")
cache = glob.glob(os.path.join(a.raiz, "data/dbext/ddm/*/map-*.json"))
ok(len(cache) >= 3, "se guarda en la caché del modelo de cada paquete (%d archivos)" % len(cache))
st, ct, m2 = mapa(adm)
ok(m2 == m1, "con caché, el mismo texto (frío %d ms, caliente %d ms)" % (frio, tiempos[-1][1]))
st, ct, m3 = mapa(adm, "motor")
ok(m3 == m1, "con la sesión en params.user_sid (como get_var_context del motor)")
st, ct, m4 = texto("/!/dbext/ddm/map/", cookie=adm)
ok(m4 == m1, "GET con la sesión del navegador (cookie)")
st, ct, ml = mapa(lim)
nl = [l.split(" ")[0] for l in ml.splitlines() if "|" in l and not l.startswith("-")]
ok(0 < len(nl) < len(nombres), "usuario limitado: solo lo de sus privilegios (%d de %d)" % (len(nl), len(nombres)))
ok("ventas.utilidad_total" not in ml and "ventas.utilidad " not in ml, "usuario limitado: no ve la utilidad (VD31)")

print("== Sesión")
cerrada = sesion(a.admin)          # al iniciar otra, V12 cierra esta
adm = sesion(a.admin)
for nombre, sid in (("ausente", ""), ("inventada", "0123456789abcdef0123456789abcdef"), ("cerrada (el usuario inició otra)", cerrada),
                    ("con comilla", "x' OR '1'='1"), ("de más de 64", "a" * 80)):
    st, ct, t = mapa(sid)
    q = consulta(sid, {"name": "cxc.saldos_por_cliente"})
    ok(st == 200 and t.startswith(NEG) and q.startswith(NEG) and "|" not in t + q, "sesión %s: ni mapa ni datos" % nombre)
st, ct, t = texto("/!/dbext/ddm/map/")
ok(t.startswith(NEG), "sin cuerpo ni cookie: ni mapa")
st, ct, t = texto("/!/dbext/ddm/query/", cuerpo=None, metodo="POST")
ok(t.startswith(NEG), "consultar sin cuerpo ni cookie")
st, ct, t = texto("/!/dbext/ddm/query/", cuerpo={"user_sid": adm, "data": {}})
ok(t.startswith("Error: no llegó ninguna consulta"), "sin consultas: dice cómo mandarlas")

print("== Consultar")
t = consulta(adm, {"queries": [{"name": "ventas.netas_por_producto", "params": {"periodo": {"from": "2026-01-01", "to": "2026-12-31"}}, "order": "-ventas", "limit": 3, "share": "ventas"}]})
ok("[consulta 1]\r\ninforme|ventas.netas_por_producto|Ventas netas por producto" in t and "[resultado 1]" in t and "[totales 1]" in t, "bloques [consulta], [resultado] y [totales]")
filas = t.split("[resultado 1]\r\n")[1].split("\r\n")
cab = filas[0].split("|")
ok(cab[0] == "Producto" and cab[-1] == "ventas_pct_del_total", "encabezado con el título del grupo y el porcentaje pedido")
iv = cab.index("ventas")
vals = [float(f.split("|")[iv]) for f in filas[1:4]]
ok(vals == sorted(vals, reverse=True), "orden -ventas: de mayor a menor (%s)" % vals)
tot = float([l for l in t.split("\r\n") if l.startswith("ventas|")][0].split("|")[1])
pct = float(filas[1].split("|")[-1])
ok(abs(pct - round(vals[0] * 100 / tot, 2)) < 0.011, "porcentaje del total calculado en el servidor (%s %%)" % pct)
ok("hay_mas|si|se muestran 3 de" in t, "recorte avisado con hay_mas")
ok(adm not in t, "la respuesta no trae la sesión")

t = consulta(adm, {"name": "ventas.netas_por_mes", "params": {"periodo": ["2026-11-01", "2026-11-30"]}, "compare": {"from": "2026-10-01", "to": "2026-10-31"}})
ok("params|periodo=2026-11-01..2026-11-30" in t and "comparado|periodo=2026-10-01..2026-10-31" in t, "periodo como lista y compare {from,to}")
ok("ventas_referencia|ventas_diferencia|ventas_variacion_pct" in t, "columnas de la comparación")
lt = [l for l in t.split("\r\n") if l.startswith("ventas|")][0].split("|")
va, vb, dif, vp = float(lt[1]), float(lt[3]), float(lt[5]), lt[7]
ok(abs(va - vb - dif) < 0.011 and (vb == 0 or abs(float(vp) - round((va - vb) * 100 / vb, 2)) < 0.011), "diferencia y porcentaje de los totales calculados en el servidor")
ok("misma posición" in t, "agrupado por mes: se compara por posición y se avisa")

t = consulta(adm, {"name": "cxc.saldos_por_cliente", "params": {"fecha_corte": "2026-12-24"}, "limit": 2})
ok("params|corte=2026-12-24" in t and "aviso|Se tomó 'fecha_corte' como 'corte'" in t, "parámetro evidente (fecha_corte por corte): lo acepta y lo avisa")
t = consulta(adm, {"name": "ventas.utilidad", "params": {"periodo": {"from": "2026-11-01", "to": "2026-11-30"}}, "limit": 2, "compare": {"from": "2026-10-01", "to": "2026-10-31"}})
ok("tablero|ventas.utilidad|Utilidad" in t and "periodo|2026-11-01..2026-11-30" in t and "aviso|Se tomó 'periodo' como 'period'" in t, "tablero: periodo por period, avisado")
ok("[indicadores 1]" in t and "|Margen|" in t and " %|referencia|" in t and "diferencia_puntos" in t, "tablero: indicadores con % y la comparación")
ok("[tabla 1 t1]" in t, "tablero: sus tablas")
t = consulta(adm, {"name": "ventas.utilidad_total", "params": {"desde": "2026-01-01", "hasta": "2026-01-31"}})
ok("Error en la consulta 1:" in t and "Recibe:" in t, "parámetros que no son evidentes: error con los que recibe")

t = consulta(adm, {"queries": [{"name": "ventas.producto_existencias", "params": {"producto": "cemento"}},
                               {"name": "ventas.producto_existencias", "params": {"producto": "zzqqxx"}},
                               {"name": "ventas.no_existe"},
                               {"name": "cxc.saldos_por_cliente", "params": {"corte": "2026-12-24"}, "limit": 1}]})
b = t.split("[consulta ")
ok(len(b) == 5, "cuatro bloques, uno por consulta")
ok("aviso|producto «cemento» = " in b[1] and "[totales 1]" in b[1], "nombre de producto resuelto con el buscador y avisado")
ok("No encontré ningún producto con «zzqqxx»" in b[2] and "no prueba que no exista" in b[2] and "[resultado" not in b[2], "nombre que no aparece: lo dice, sin datos")
ok("Error en la consulta 3: No existe 'ventas.no_existe'" in b[3], "informe que no existe: error solo en su consulta")
ok("[totales 4]" in b[4], "un error no afecta a las demás consultas")
t = consulta(adm, {"queries": [{"name": "cxc.saldos_por_cliente", "params": {"cliente": "zzqqxx"}}, {"name": "cxc.saldos_por_cliente", "params": {"cliente": "ficticio"}}]})
if "cxc.clientes_buscar" in t or "clientes que coinciden" in t:
    ok("No encontré ningún cliente con «zzqqxx» (buscado con cxc.clientes_buscar)" in t, "cliente por nombre con cxc.clientes_buscar (cxc 1.7.0): no aparece")
    ok("aviso|Hay " in t and " clientes que coinciden con «ficticio»" in t, "cliente con varias coincidencias: las enumera para preguntar cuál")
else:
    print("  (sin cxc.clientes_buscar en el índice: se omiten los casos de cliente por nombre)")
t = consulta(adm, {"queries": [{"name": "cxc.saldos_por_cliente", "params": {"corte": "2026-12-24"}, "limit": 1}] * 6})
ok(t.startswith("aviso|llegaron 6 consultas; solo se hacen las primeras 5") and "[consulta 5]" in t and "[consulta 6]" not in t, "más de 5: solo 5 y lo avisa")
t = consulta(adm, {"name": "cxc.saldos_por_cliente", "params": {"corte": "2026-12-24"}, "limit": 1}, "arriba")
ok("[totales 1]" in t, "también con la consulta y user_sid en el primer nivel")

print("== Privilegios en cada consulta")
t = consulta(lim, {"queries": [{"name": "ventas.utilidad_total", "params": {}}, {"name": "ventas.utilidad"}]})
ok("Error en la consulta 1: No tiene el privilegio que requiere 'ventas.utilidad_total' (VD31)." in t and "Error en la consulta 2: No tiene el privilegio" in t, "usuario limitado: pedirlo por nombre lo niega el servicio")
ok("[resultado" not in t and "[indicadores" not in t, "usuario limitado: sin datos")

print("\nTiempos (ms):")
for r, ms in tiempos[:4]:
    print("  %6d  %s" % (ms, r))
print("\nRESULTADO: %s, %d bien, %d mal" % ("OK" if mal == 0 else "CON FALLAS", bien, mal))
sys.exit(0 if mal == 0 else 1)
