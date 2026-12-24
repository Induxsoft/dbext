#!/usr/bin/env python3
"""Pruebas del servicio de DDM de dbext (/!/dbext/ddm/) contra un V12 de laboratorio.

Uso: python3 -I servicio.py [opciones]
  --host v12rbc.localhost     sitio de V12 (por nginx -> FastCGI)
  --admin ADMIN               usuario con todos los privilegios (contraseña vacía)
  --limitado PRUEBA           usuario con solo VD34 (contraseña vacía); se omiten sus casos si no existe
  --raiz /srv/v12lab/dkrbc    raíz de Devkron (para revisar y borrar la caché de columnas)
  --mysql "args"              cómo entrar a la base del sitio con el cliente mysql (para el caso de consulta que
                              falla: renombra un momento la tabla existencias). Sin esto, ese caso se omite.

Necesita en la base: ventas (utilidad.ddm, impresion.ddm) y ventas2 (analisis.ddm) indexados.
Sale con 0 si pasan todas.
"""
import argparse, glob, json, os, subprocess, sys, time, urllib.parse, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="v12rbc.localhost")
ap.add_argument("--admin", default="ADMIN")
ap.add_argument("--limitado", default="PRUEBA")
ap.add_argument("--raiz", default="/srv/v12lab/dkrbc")
ap.add_argument("--mysql", default="")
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


def peticion(metodo, ruta, ids=None, cuerpo=None):
    url = "http://" + a.host + ruta
    datos = None
    h = {"X-Lab": "1"}
    if ids:
        h = {"Cookie": "__induxsoft_token=" + ids, "X-Lab": "1"}
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode()
        h["Content-Type"] = "application/json"
    rq = urllib.request.Request(url, data=datos, headers=h, method=metodo)
    t0 = time.time()
    with urllib.request.urlopen(rq, timeout=180) as r:
        st = r.status
        txt = r.read().decode("utf-8")
    ms = int((time.time() - t0) * 1000)
    tiempos.append((metodo + " " + ruta, ms))
    try:
        j = json.loads(txt)
    except Exception:
        j = {"_texto": txt[:300]}
    return st, j, ms


def sesion(u):
    d = urllib.parse.urlencode({"dkl_render": "true", "user": u, "pwd": ""}).encode()
    with urllib.request.urlopen(urllib.request.Request("http://" + a.host + "/", data=d), timeout=60) as r:
        j = json.loads(r.read().decode())
    if j.get("success") != 1:
        return None
    return j["data"]["ids"]


def buscar(ids, q="", **kw):
    p = {"q": q}
    p.update(kw)
    st, j, ms = peticion("GET", "/!/dbext/ddm/?" + urllib.parse.urlencode(p), ids)
    return st, j


def nombres(j):
    return [x["name"] for x in j.get("data", [])]


adm = sesion(a.admin)
if not adm:
    print("no se pudo iniciar sesión como", a.admin)
    sys.exit(2)
lim = sesion(a.limitado)

print("== Buscar")
st, j = buscar(adm, "utilidad producto")
d = j.get("data", [])
ok(st == 200 and j.get("success") is True and len(d) > 0, "«utilidad producto» encuentra algo (%d)" % len(d))
campos = {"name", "kind", "pack", "title", "description", "action", "executable", "matched", "terms"}
ok(all(campos <= set(x) for x in d), "cada resultado trae los campos de antes más matched y terms")
ok(all(x["terms"] == 2 for x in d), "terms = 2")
m = [x["matched"] for x in d]
ok(m == sorted(m, reverse=True), "ordenado por matched, de más a menos")
ok(d[0]["matched"] == 2, "primero lo que tiene todas las palabras")
ok(1 in m, "después lo que tiene algunas (antes no salía)")

st, j = buscar(adm, "cuánto me deben los clientes")
d = j.get("data", [])
ok(len(d) > 0 and all(x["terms"] == 2 for x in d), "«cuánto me deben los clientes»: sin palabras vacías cuentan 2 (deben, clientes) y encuentra %d" % len(d))
ok("ventas2.saldos" in nombres(j) and "ventas2.antiguedad" in nombres(j), "trae ventas2.saldos y ventas2.antiguedad")

st, j = buscar(adm, "qué de el me")
ok(len(j.get("data", [])) > 0 and j["data"][0]["terms"] == 0, "solo palabras vacías: como sin q (terms = 0)")
n_todo = len(buscar(adm, "")[1].get("data", []))
ok(len(j["data"]) == n_todo, "y devuelve lo mismo que sin q (%d)" % n_todo)

st, j1 = buscar(adm, "cobranzas")
st, j2 = buscar(adm, "COBRÁNZA")
ok("ventas2.cobranza" in nombres(j1) and "ventas2.cobranza" in nombres(j2), "«cobranzas» y «COBRÁNZA» encuentran ventas2.cobranza (plural, acentos, mayúsculas)")
st, j1 = buscar(adm, "existencias")
st, j2 = buscar(adm, "existencia")
ok(nombres(j1) == nombres(j2) and "ventas.producto_existencias" in nombres(j1), "«existencias» y «existencia» dan lo mismo e incluyen producto_existencias")
st, j1 = buscar(adm, "utilidades")
ok("ventas.utilidad_total" in nombres(j1), "«utilidades» encuentra «utilidad»")
st, j1 = buscar(adm, "inventario")
ok("ventas.inventario_sin_venta" in nombres(j1), "«inventario» encuentra inventario_sin_venta")
st, j1 = buscar(adm, "ventas", kind="report")
ok(len(j1["data"]) > 0 and all(x["kind"] == "report" for x in j1["data"]), "kind=report filtra")
st, j1 = buscar(adm, "", pack="ventas2")
ok(len(j1["data"]) > 0 and all(x["pack"] == "ventas2" for x in j1["data"]), "pack=ventas2 filtra")
st, j1 = buscar(adm, "x", kind="otro")
ok(st == 200 and j1.get("success") is False and "kind" in j1.get("message", ""), "kind inválido: success false, HTTP 200")
st, j1 = buscar(adm, "100% _x'")
ok(st == 200 and j1.get("success") is True, "comodines y comilla en q no rompen la consulta")
# el nombre y el título pesan más que la descripción
st, j1 = buscar(adm, "margen")
d = j1["data"]
pos_t = [i for i, x in enumerate(d) if "margen" in (x["name"] + x["title"]).lower()]
pos_d = [i for i, x in enumerate(d) if "margen" not in (x["name"] + x["title"]).lower()]
ok(pos_t and pos_d and max(pos_t) < min(pos_d), "«margen»: primero los que lo tienen en nombre o título")
# palabra como inicio de palabra: «vent» no debe traer «inventario» solo por la descripción
st, j1 = buscar(adm, "ventas", pack="ventas", kind="report")
ok(all(x["matched"] == 1 for x in j1["data"]), "matched por resultado")

if lim:
    st, j1 = buscar(lim, "utilidad")
    acc = {x["action"] for x in j1["data"]}
    ok(len(j1["data"]) > 0 and acc <= {"VD34", ""}, "usuario limitado: solo VD34 o sin acción (%d)" % len(j1["data"]))
    st, j1 = buscar(lim, "")
    ok(all(x["action"] in ("VD34", "") for x in j1["data"]), "usuario limitado sin q: igual")
else:
    print("  (sin usuario limitado: se omiten sus casos)")

st, j1 = peticion("GET", "/!/dbext/ddm/?q=utilidad")[:2]
ok(st == 200 and j1.get("success") is False and "Inicie sesi" in j1.get("message", ""), "sin sesión: «Inicie sesión», HTTP 200")

print("== Describir")
cache = os.path.join(a.raiz, "data/dbext/ddm/ventas")
for f in glob.glob(cache + "/cols-*.json"):
    os.remove(f)
st, j, ms_frio = peticion("GET", "/!/dbext/ddm/ventas.utilidad_total/", adm)
d = j.get("data", {})
ok(j.get("success") is True, "ventas.utilidad_total responde (%d ms, sin caché de columnas)" % ms_frio)
for k in ("name", "kind", "pack", "action", "executable", "title", "note", "source", "params", "measures"):
    if k not in d:
        ok(False, "falta el campo de antes " + k)
ok(all(k in d for k in ("name", "kind", "pack", "action", "executable", "title", "note", "source", "params", "measures")), "trae los campos de antes")
cols = d.get("columns", [])
ok(len(cols) == 8 and cols[1] == {"name": "venta", "type": "decimal"}, "columns con nombre y tipo (%d)" % len(cols))
ok(len(glob.glob(cache + "/cols-*.json")) == 1, "guardó la caché de columnas")
st, j, ms_cache = peticion("GET", "/!/dbext/ddm/ventas.utilidad_total/", adm)
ok(j["data"].get("columns") == cols, "con caché: las mismas columnas (%d ms)" % ms_cache)
st, j, ms = peticion("GET", "/!/dbext/ddm/ventas.inventario_sin_venta/", adm)
c2 = [c["name"] + ":" + c["type"] for c in j["data"].get("columns", [])]
ok("existencia:decimal" in c2 and "codigo:string" in c2, "otro informe del mismo modelo: %s" % ",".join(c2))
cc = json.load(open(glob.glob(cache + "/cols-*.json")[0]))
ok("MY_SQL|ventas.utilidad_total" in cc and "MY_SQL|ventas.inventario_sin_venta" in cc and "signature" in cc, "la caché guarda los dos, por motor y con la firma del modelo")
# comparación con lo que da ejecutar
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad_total/", adm, {"params": {"periodo": "year"}})
ec = [{"name": c["name"], "type": c["type"]} for c in j.get("data", {}).get("columns", [])]
ok(ec == cols, "las columnas de describir son las mismas que da ejecutar")

st, j, ms = peticion("GET", "/!/dbext/ddm/ventas2.saldos/", adm)
d = j.get("data", {})
ok(j.get("success") is True and d.get("source") == "element" and "columns" not in d and "columns_error" not in d, "informe of element: sin columns (como antes)")
st, j, ms = peticion("GET", "/!/dbext/ddm/ventas.utilidad/", adm)
d = j.get("data", {})
ok(d.get("kind") == "dashboard" and len(d.get("kpis", [])) > 0 and "charts" in d and "tables" in d, "tablero: kpis, charts y tables")
st, j, ms = peticion("GET", "/!/dbext/ddm/ventas2.cxc/", adm)
d = j.get("data", {})
ok(d.get("kind") == "element" and "fields" in d and "operations" in d, "element: campos y operaciones")
st, j, ms = peticion("GET", "/!/dbext/ddm/ventas.impresion/", adm)
ok(j.get("success") is True and j["data"].get("executable") is False, "element sin acción: executable false")
st, j, ms = peticion("GET", "/!/dbext/ddm/no.existe/", adm)
ok(st == 200 and j.get("success") is False and "No existe" in j.get("message", ""), "nombre inexistente: mensaje claro")

if a.mysql:
    print("== Describir con la consulta que falla")
    for f in glob.glob(cache + "/cols-*.json"):
        os.remove(f)
    sh = lambda q: subprocess.run("mysql " + a.mysql + " -e \"" + q + "\"", shell=True, check=True)
    sh("RENAME TABLE existencias TO existencias_prueba_ddm")
    try:
        st, j, ms = peticion("GET", "/!/dbext/ddm/ventas.inventario_sin_venta/", adm)
    finally:
        sh("RENAME TABLE existencias_prueba_ddm TO existencias")
    d = j.get("data", {})
    ok(j.get("success") is True and "columns" not in d and "existencias" in d.get("columns_error", ""), "responde igual, sin columns y con el motivo: " + d.get("columns_error", "")[:120])
    ok(len(d.get("params", [])) > 0 and d.get("note", "") != "", "y con lo demás (params, note)")
    st, j, ms = peticion("GET", "/!/dbext/ddm/ventas.inventario_sin_venta/", adm)
    ok("columns" in j["data"], "el fallo no se guardó: al volver la tabla salen las columnas")

print("== Ejecutar")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad_total/", adm, {"params": {"periodo": "month"}})
ok(j.get("success") is True and "totals" in j["data"], "informe from sql")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas2.por_mes/", adm, {"params": {}})
ok(j.get("success") is True and "rows" in j["data"], "informe of element")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad/", adm, {"params": {}})
ok(j.get("success") is True, "tablero: plan")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad/", adm, {"run": 1, "params": {"period": "month"}})
ok(j.get("success") is True and "kpis" in j["data"], "tablero con run: 1")
print("== Parámetros que no existen (1.8.2)")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad/", adm, {"params": {"periodo": "month"}})
m = j.get("message", "")
ok(j.get("success") is False and "'periodo'" in m and "Recibe: period." in m, "tablero con «periodo»: error que dice cuál no existe y cuál sí («%s»)" % m)
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad/", adm, {"run": 1, "params": {"periodo": "month"}})
ok(j.get("success") is False and "'periodo'" in j.get("message", ""), "tablero con run: 1 y «periodo»: el mismo error")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad/", adm, {"run": 1, "params": {"period": "2026-11-01,2026-11-30"}})
ok(j.get("success") is True and j["data"].get("period", {}).get("from") == "2026-11-01", "tablero con «period»: calcula ese periodo")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad_total/", adm, {"params": {"period": "month"}})
m = j.get("message", "")
ok(j.get("success") is False and "no tiene el parámetro 'period'" in m and "periodo" in m.split("Recibe:")[-1], "informe con «period»: error con los que recibe («%s»)" % m)
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad_total/", adm, {"params": {"periodo": "month", "desde": "x", "hasta": "y"}})
m = j.get("message", "")
ok(j.get("success") is False and "los parámetros 'desde', 'hasta'" in m, "dos que no existen: los nombra a los dos («%s»)" % m)
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad_total/", adm, {"params": {"periodo": "month"}, "limit": 5})
ok(j.get("success") is True, "informe con sus parámetros: responde como antes")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas2.cliente/", adm, {"size": 5, "order": "-codigo", "fields": "codigo, nombre"})
ok(j.get("success") is True, "element: list con order y fields como texto")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.impresion/", adm, {})
ok(j.get("success") is False and "no declara una acci" in j.get("message", ""), "element sin acción: no se ejecuta")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas2.venta/", adm, {"op": "emitir"})
ok(j.get("success") is False and ("afecta datos" in j.get("message", "") or "solo consulta" in j.get("message", "")), "operación que no es list/read: rechazada (%s)" % j.get("message", "")[:80])
if lim:
    st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad_total/", lim, {"params": {}})
    ok(j.get("success") is False and "privilegio" in j.get("message", ""), "usuario limitado: ejecutar VD31 da el privilegio")
    st, j, ms = peticion("GET", "/!/dbext/ddm/ventas.utilidad_total/", lim)
    ok(j.get("success") is False and "privilegio" in j.get("message", ""), "usuario limitado: describir VD31 da el privilegio")
    st, j, ms = peticion("GET", "/!/dbext/ddm/ventas.producto_datos/", lim)
    ok(j.get("success") is True and len(j["data"].get("columns", [])) > 0, "usuario limitado: describe VD34 con columnas")
st, j, ms = peticion("POST", "/!/dbext/ddm/ventas.utilidad_total/", None, {"params": {}})
ok(st == 200 and j.get("success") is False, "ejecutar sin sesión")

print("\nTiempos (ms):")
for r, ms in tiempos:
    if "/ddm/ventas.utilidad_total/" in r or "?q=utilidad+producto" in r or "cu%C3%A1nto" in r:
        print("  %6d  %s" % (ms, r))
print("\nRESULTADO: %s, %d bien, %d mal" % ("TODO BIEN" if mal == 0 else "CON FALLAS", bien, mal))
sys.exit(0 if mal == 0 else 1)
