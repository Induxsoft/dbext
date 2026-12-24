#!/usr/bin/env python3
"""Pruebas de lookup (dbext 1.9.0 con dkl-ddm 1.9.0): de un nombre al código en los servicios de DDM.

Uso: python3 -I lookup.py [--host v12ri1.localhost] [--admin ADMIN]

Necesita en la base ventas, cxc, cxp y compras con lookup en sus _ddm/ indexados, y estos datos de laboratorio:
- productos LKP-HW1 «Pizza Hawaiana» y LKP-HW2 «Pizza Hawaiana » (mismo nombre salvo un espacio al final: en V12 la
  descripción es única), 24 productos LKG-01..LKG-24 «Galletita lab NN» y el producto CEM-50 (único con «cemento»);
- más de un cliente con «ficticio» en el nombre y más de un proveedor con «ficticio»;
- ningún producto, cliente ni proveedor con «zzqqxx».
Sale con 0 si pasan todas.
"""
import argparse, json, sys, urllib.parse, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="v12ri1.localhost")
ap.add_argument("--admin", default="ADMIN")
a = ap.parse_args()
bien = mal = 0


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


def post(ruta, cuerpo, sid, metodo="POST"):
    h = {"Cookie": "__induxsoft_token=" + sid, "X-Lab": "1", "Content-Type": "application/json"}
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    rq = urllib.request.Request("http://" + a.host + ruta, data=datos, headers=h, method=metodo)
    with urllib.request.urlopen(rq, timeout=180) as r:
        return r.read().decode("utf-8")


def js(nombre, cuerpo, sid):
    return json.loads(post("/!/dbext/ddm/" + nombre + "/", cuerpo, sid))


def lk(j, p):
    for x in j.get("lookups") or (j.get("data") or {}).get("lookups") or []:
        if x.get("param") == p:
            return x
    return {}


adm = sesion(a.admin)
if not adm:
    print("no se pudo iniciar sesión con", a.admin)
    sys.exit(2)

print("== Servicio JSON sin \"lookup\": 1 (igual que antes)")
j = js("ventas.producto_existencias", {"params": {"producto": "cemento"}}, adm)
ok(j.get("success") is True and "lookups" not in j["data"] and j["data"]["params"]["producto"] == "cemento" and j["data"]["rows"] == [],
   "sin lookup: el nombre va tal cual como código, sin lookups (0 renglones)")
j = js("ventas.producto_existencias", {"params": {"producto": "pizza hawaiana"}}, adm)
ok(j.get("success") is True and "code" not in j, "sin lookup: nunca opciones")

print("== Servicio JSON con \"lookup\": 1")
j = js("ventas.producto_existencias", {"params": {"producto": "cemento"}, "lookup": 1}, adm)
x = lk(j, "producto")
ok(j.get("success") is True and j["data"]["params"]["producto"] == "CEM-50" and len(j["data"]["rows"]) > 0, "un solo renglón: resuelto a CEM-50 y con datos")
ok(x.get("status") == "resolved" and x.get("value") == "CEM-50" and x.get("text") == "cemento" and x.get("report") == "ventas.productos_buscar" and x.get("name"),
   "data.lookups dice lo que se tomó (value, name, text, report)")
j = js("ventas.producto_existencias", {"params": {"producto": "cem-50"}, "lookup": 1}, adm)
ok(j.get("success") is True and j["data"]["params"]["producto"] == "CEM-50", "el texto es el código (sin distinguir mayúsculas)")
j = js("ventas.producto_existencias", {"params": {"producto": "pizza hawaiana"}, "lookup": 1}, adm)
x = lk(j, "producto")
ok(j.get("success") is False and j.get("code") == "lookup_options" and "data" not in j and "rows" not in j,
   "dos con el mismo nombre: lookup_options, sin data ni rows")
ok(x.get("status") == "options" and len(x.get("rows", [])) == 2 and x["columns"][0] == "codigo" and x.get("more") is False,
   "las dos opciones, con el código primero y more false")
ok("Hay 2 productos que coinciden con «pizza hawaiana»" in j.get("message", ""), "mensaje legible: " + j.get("message", "")[:90])
j = js("ventas.producto_existencias", {"params": {"producto": "galletita"}, "lookup": 1}, adm)
x = lk(j, "producto")
ok(j.get("code") == "lookup_options" and len(x.get("rows", [])) == 20 and x.get("more") is True and "o más" in j.get("message", ""),
   "más de 20: 20 opciones, more true y «o más»")
j = js("ventas.producto_existencias", {"params": {"producto": "zzqqxx"}, "lookup": 1}, adm)
ok(j.get("success") is False and j.get("code") == "lookup_none" and "data" not in j and "zzqqxx" in j.get("message", ""),
   "sin coincidencias: lookup_none con mensaje, sin data")
j = js("ventas.producto_mes", {"params": {"producto": "pizza", "cliente": "ficticio", "periodo": "year"}, "lookup": 1}, adm)
ok(j.get("code") == "lookup_options" and lk(j, "producto").get("status") == "options" and lk(j, "cliente").get("status") == "options"
   and "productos" in j.get("message", "") and "clientes" in j.get("message", ""), "dos parámetros con opciones a la vez")
j = js("ventas.producto_mes", {"params": {"producto": "cemento", "cliente": "zzqqxx"}, "lookup": 1}, adm)
ok(j.get("code") == "lookup_none" and lk(j, "producto").get("status") == "resolved", "uno resuelto y otro sin coincidencias: lookup_none")
j = js("cxc.saldos_por_cliente", {"params": {"cliente": "ficticio"}, "lookup": 1}, adm)
ok(j.get("code") == "lookup_options" and lk(j, "cliente").get("report") == "cxc.clientes_buscar" and "rfc" in lk(j, "cliente").get("columns", []),
   "cliente por nombre (cxc.clientes_buscar), con el RFC para distinguir")
j = js("cxp.antiguedad_saldos", {"params": {"proveedor": "ficticio"}, "lookup": 1}, adm)
ok(j.get("code") == "lookup_options" and lk(j, "proveedor").get("report") == "cxp.proveedores_buscar", "proveedor por nombre (cxp.proveedores_buscar)")
j = js("ventas.no_existe", {"params": {}, "lookup": 1}, adm)
ok(j.get("success") is False and "code" not in j and "No existe" in j.get("message", ""), "los errores de hoy no cambian")

print("== Describir y mapa")
d = json.loads(post("/!/dbext/ddm/ventas.producto_mes/", None, adm, "GET"))
ps = {p["name"]: p for p in d["data"]["params"]}
ok(ps["producto"].get("lookup") == "ventas.productos_buscar" and ps["cliente"].get("lookup") == "cxc.clientes_buscar" and "lookup" not in ps.get("periodo", {}),
   "describir trae lookup en los parámetros que lo declaran")
m = post("/!/dbext/ddm/map/", {}, adm)
ok("«o nombre»" in m and "- producto: texto (Producto (código exacto)); o nombre" in m, "el mapa marca «o nombre» (corto)")

print("== Servicio de agentes")
t = post("/!/dbext/ddm/query/", {"queries": [{"name": "ventas.producto_mes", "params": {"producto": "pizza", "cliente": "ficticio", "periodo": "year"}}]}, adm)
ok("[opciones 1]" in t and "[opciones 2]" in t and "[resultado" not in t, "dos nombres con opciones: dos bloques [opciones], sin [resultado]")
ok("parametro|producto\r\nbuscado|pizza\r\ncodigo|producto|unidad" in t and "LKP-HW1|Pizza Hawaiana|" in t and "hay_mas|no" in t,
   "bloque de opciones: informe, parametro, buscado, columnas con el código primero, hay_mas")
ok("parametro|cliente" in t and "codigo|cliente|rfc" in t, "opciones del cliente con su RFC")
t = post("/!/dbext/ddm/query/", {"queries": [{"name": "ventas.producto_existencias", "params": {"producto": "galletita"}}]}, adm)
ok(t.count("|Galletita lab ") == 20 and "hay_mas|si" in t, "más de 20: 20 renglones y hay_mas|si")
t = post("/!/dbext/ddm/query/", {"queries": [{"name": "ventas.producto_existencias", "params": {"producto": "LKP-HW2"}}]}, adm)
ok("[opciones" not in t and "params|producto=LKP-HW2" in t, "elegida la opción (el código): consulta sin opciones")
t = post("/!/dbext/ddm/query/", {"queries": [{"name": "ventas.producto_existencias", "params": {"producto": "cemento"}}]}, adm)
ok("aviso|producto «cemento» = CEM-50" in t and "[resultado 1" in t, "un solo renglón: resuelto y avisado")

print("\nRESULTADO:", "OK" if mal == 0 else "FALLAS", f"{bien} bien, {mal} mal")
sys.exit(0 if mal == 0 else 1)
