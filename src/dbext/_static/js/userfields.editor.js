// Editor de campos adicionales (/!/dbext/userfields/?var=<elemento>.userfields, D118)
const ufEditor = {
    tabla: null, tipos: {}, variable: "", recver: 0, guardados: {}, original: "", fila: null,

    // ---------------------------------------------------------------- conversión (sin pantalla)

    // Tipo de dato de cada control (dbr.userfields.__type)
    dato(control) {
        if (["integer", "decimal", "number"].includes(control)) return "number";
        if (["bool", "date", "datetime", "time"].includes(control)) return control;
        return "text";
    },

    // Nombre interno a partir de la etiqueta: minúsculas, dígitos y _, empieza con letra, máximo 40, sin repetir
    nombre(etiqueta, usados) {
        let base = String(etiqueta).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
            .replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
        if (!/^[a-z]/.test(base)) base = ("campo_" + base).replace(/_+$/, "");
        base = base.slice(0, 40).replace(/_+$/, "");
        let n = base;
        for (let i = 2; usados.includes(n); i++) n = base.slice(0, 40 - String(i).length - 1) + "_" + i;
        return n;
    },

    // Opciones ↔ texto: una por renglón, «valor = texto» o solo el texto
    textoDeOpciones(fuente) {
        const k = fuente?.keyfield || "id", t = fuente?.showfield || "text";
        return (fuente?.values ?? []).map(o => {
            const id = String(o[k] ?? ""), texto = String(o[t] ?? "") || id;
            return (id === texto && !id.includes("=")) ? id : `${id} = ${texto}`;
        }).join("\n");
    },
    opcionesDeTexto(texto, fuente) {
        const k = fuente?.keyfield || "id", t = fuente?.showfield || "text";
        const antes = new Map((fuente?.values ?? []).map(o => [String(o[k]), o]));
        return String(texto).split(/\r?\n/).map(r => r.trim()).filter(r => r).map(r => {
            const p = r.indexOf("=");
            const id = (p > 0 ? r.slice(0, p) : r).trim();
            const txt = (p > 0 ? r.slice(p + 1).trim() : "") || id;
            const o = antes.get(id);
            return o ? { ...o, [t]: txt } : { [k]: id, [t]: txt };   // conserva lo demás que tuviera la opción
        });
    },

    // Valor inicial: lo que se escribe en la celda → el valor en su tipo. Devuelve {valor} o {error}
    valorInicial(texto, control, fuente) {
        const s = String(texto ?? "").trim();
        if (s === "") return {};
        switch (this.dato(control)) {
            case "number":
                if (!/^[+-]?(\d+(\.\d+)?|\.\d+)$/.test(s)) return { error: "debe ser un número" };
                if (control === "integer" && !Number.isInteger(Number(s))) return { error: "debe ser un número entero" };
                return { valor: Number(s) };
            case "bool":
                if (["sí", "si", "true", "1"].includes(s.toLowerCase())) return { valor: true };
                if (["no", "false", "0"].includes(s.toLowerCase())) return { valor: false };
                return { error: "debe ser Sí o No" };
            case "date":
                return this.esFecha(s) ? { valor: s } : { error: "debe ser una fecha aaaa-mm-dd" };
            case "datetime": {
                const m = /^(\d{4}-\d{2}-\d{2})[T ](([01]\d|2[0-3]):[0-5]\d)$/.exec(s);
                return m && this.esFecha(m[1]) ? { valor: m[1] + "T" + m[2] } : { error: "debe ser una fecha con hora aaaa-mm-dd hh:mm" };
            }
            case "time":
                return /^([01]\d|2[0-3]):[0-5]\d$/.test(s) ? { valor: s } : { error: "debe ser una hora hh:mm" };
        }
        if (control !== "select" || fuente?.type === "query") return { valor: String(texto) };
        // En una lista se acepta el valor o el texto de la opción
        const k = fuente?.keyfield || "id", t = fuente?.showfield || "text", vs = fuente?.values ?? [];
        const o = vs.find(x => String(x[k]) === s) ?? vs.find(x => String(x[t]) === s);
        return o ? { valor: String(o[k]) } : { error: "no es una de las opciones" };
    },
    esFecha(s) {
        const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
        if (!m) return false;
        const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
        return d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3];
    },
    textoDeValor(v) {
        if (v === true) return "Sí";
        if (v === false) return "No";
        return v === null || v === undefined ? "" : String(v);
    },

    // Campo de la configuración → fila de la tabla. campo conserva lo que el editor no muestra (readonly, wrp_attr…)
    aFila(campo) {
        const control = String(campo.control || "text").toLowerCase();
        const f = {
            campo, control, caption: campo.caption ?? campo.label ?? campo.name ?? "", name: campo.name ?? "",
            tipo: this.tipos[control] ?? "Número", required: this.cierto(campo.required) ? "Sí" : "No",
            value: control === "bool" && campo.value !== undefined && campo.value !== "" ? (this.cierto(campo.value) ? "Sí" : "No") : this.textoDeValor(campo.value),
            decimales: campo.decimals ?? 2, fuente: campo.source ?? null, lineas: this.textoDeOpciones(campo.source)
        };
        this.resume(f);
        return f;
    },
    cierto(v) { return ["1", "true", "sí", "si", "yes", "on"].includes(String(v ?? "").toLowerCase()); },

    // Lo que muestra la columna Opciones
    resume(f) {
        f.opciones = "";
        if (f.control === "decimal") f.opciones = `${f.decimales} decimales`;
        if (f.control !== "select") return;
        if (f.fuente?.type === "query") { f.opciones = "De una consulta"; return; }
        f.opciones = this.opcionesDeTexto(f.lineas, f.fuente).map(o => o[f.fuente?.showfield || "text"]).join(", ") || "Sin opciones";
    },

    // Filas → configuración. Lanza un error con lo primero que falta
    aConfig(filas) {
        const usados = filas.map(f => f.name).filter(n => n);
        const fields = filas.map((f, i) => {
            const caption = String(f.caption ?? "").trim();
            const falla = (m) => { const e = new Error(m); e.fila = i; throw e; };
            if (!caption) falla(`El campo ${i + 1} no tiene etiqueta.`);
            const { name: _n, caption: _c, label: _l, control: _t, required: _r, value: _v, decimals: _d, source: _s, ...resto } = f.campo ?? {};
            let name = f.name;
            if (!name) { name = this.nombre(caption, usados); usados.push(name); }
            const c = { name, caption, control: f.control };
            if (this.cierto(f.required)) c.required = true;
            let fuente = f.fuente;
            if (f.control === "decimal") {
                c.decimals = Number(f.decimales);
                if (!Number.isInteger(c.decimals) || c.decimals < 0 || c.decimals > 10) falla(`Los decimales de «${caption}» van de 0 a 10.`);
            }
            if (f.control === "select" && fuente?.type !== "query") {
                const values = this.opcionesDeTexto(f.lineas, fuente);
                const k = fuente?.keyfield || "id";
                if (!values.length) falla(`Escribe las opciones de la lista «${caption}».`);
                const ids = values.map(o => String(o[k]));
                const doble = ids.find((x, j) => ids.indexOf(x) !== j);
                if (doble !== undefined) falla(`La lista «${caption}» repite la opción «${doble}».`);
                fuente = { ...(fuente ?? {}), type: "list", keyfield: k, showfield: fuente?.showfield || "text", values };
            }
            const v = this.valorInicial(f.value, f.control, fuente);
            if (v.error) falla(`El valor inicial de «${caption}» ${v.error}.`);
            if (v.valor !== undefined) c.value = v.valor;
            if (f.control === "select") c.source = fuente;
            return { ...c, ...resto };
        });
        return fields.length ? { version: 1, fields } : null;
    },

    // ---------------------------------------------------------------- pantalla

    init(d) {
        this.tipos = d.types;
        this.variable = d.var;
        this.recver = d.sys_recver;
        let campos = [];
        try { campos = JSON.parse(d.config || "{}")?.fields ?? []; } catch (e) { /* inválida: ya se avisó; se empieza de cero */ }
        if (!Array.isArray(campos)) campos = [];
        campos = campos.filter(c => c && typeof c === "object");

        const t = this.tabla = document.getElementById("tbl_uf");
        t.AutoAddRow = false; t.AutoDelRow = false; t.EverMove = false; t.sorTable = false;
        const ev = t.EdiTable.Const.Events;
        t.Events[ev.EnterCell] = () => this.panel();
        t.Events[ev.FieldUpdated] = (e) => this.cambio(e);
        t.DataArray = campos.map(c => this.aFila(c));
        this.recuerda();
        t._printRows();

        const opciones = document.getElementById("uf_opciones"), decimales = document.getElementById("uf_decimales");
        opciones.addEventListener("input", () => { if (this.fila) { this.fila.lineas = opciones.value; this.repinta(); } });
        decimales.addEventListener("input", () => { if (this.fila) { this.fila.decimales = decimales.value; this.repinta(); } });
        window.addEventListener("beforeunload", (e) => { if (this.pendiente()) e.preventDefault(); });
        if (t.DataArray.length) t.NavTo(0, 0);
        this.previa();
    },

    // Lo que hay guardado, para saber si hay cambios y si un campo cambió de tipo
    recuerda() {
        this.guardados = Object.fromEntries(this.tabla.DataArray.filter(f => f.name).map(f => [f.name, f.control]));
        this.original = this.estado();
    },
    estado() { return JSON.stringify(this.tabla.DataArray.map(f => [f.name, f.caption, f.control, f.required, f.value, f.lineas, f.decimales])); },
    pendiente() { return this.estado() !== this.original; },

    actual() { return this.tabla.CurrentRowIndex(); },

    cambio(e) {
        const f = this.tabla.DataArray[e.row];
        // El select escribe primero control (keyfield) y después tipo
        if (!f || !["control", "tipo"].includes(e.field)) return;
        if (f.control === "select" && !f.fuente) f.fuente = { type: "list", keyfield: "id", showfield: "text", values: [] };
        this.resume(f);
        setTimeout(() => { this.tabla.UpdateRow(e.row); this.panel(); }, 0);   // cuando la celda termine de confirmar
    },

    repinta() {
        this.resume(this.fila);
        const i = this.tabla.DataArray.indexOf(this.fila);
        if (i >= 0) this.tabla.UpdateRow(i);
    },

    // Debajo de la tabla, lo propio del campo elegido: opciones de una lista o decimales
    panel() {
        const f = this.fila = this.tabla.DataArray[this.actual()] ?? null;
        const consulta = f?.control === "select" && f.fuente?.type === "query";
        const ver = (id, si) => document.getElementById(id).classList.toggle("d-none", !si);
        ver("uf_panel_lista", f?.control === "select" && !consulta);
        ver("uf_panel_consulta", consulta);
        ver("uf_panel_decimales", f?.control === "decimal");
        if (!f) return;
        document.getElementById("uf_opciones_de").textContent = `Opciones de «${f.caption || "campo sin etiqueta"}»`;
        document.getElementById("uf_decimales_de").textContent = `Decimales de «${f.caption || "campo sin etiqueta"}»`;
        const opciones = document.getElementById("uf_opciones"), decimales = document.getElementById("uf_decimales");
        if (opciones.value !== f.lineas) opciones.value = f.lineas;
        if (decimales.value !== String(f.decimales)) decimales.value = f.decimales;
    },

    pinta(fila, columna = 0) {
        this.tabla._printRows();
        if (this.tabla.DataArray.length) this.tabla.NavTo(Math.max(0, Math.min(fila, this.tabla.DataArray.length - 1)), columna);
        this.panel();
    },

    agregar() {
        this.tabla.DataArray.push(this.aFila({ control: "text" }));
        this.pinta(this.tabla.DataArray.length - 1);
    },

    quitar() {
        const i = this.actual(), f = this.tabla.DataArray[i];
        if (!f) { this.error("Elige en la tabla el campo que quieres quitar."); return; }
        if (f.name in this.guardados && !confirm(`¿Quitar «${f.caption}»?\nLo que ya se capturó en este campo se conserva en cada registro, pero deja de verse en la pantalla.`)) return;
        this.error("");
        this.tabla.DataArray.splice(i, 1);
        this.fila = null;
        this.pinta(i);
    },

    mover(paso) {
        const d = this.tabla.DataArray, i = this.actual(), j = i + paso;
        if (i < 0 || j < 0 || j >= d.length) return;
        [d[i], d[j]] = [d[j], d[i]];
        this.pinta(j);
    },

    error(texto, id = "uf_error") {
        const caja = document.getElementById(id);
        caja.textContent = texto;
        caja.classList.toggle("d-none", !texto);
        if (texto) caja.scrollIntoView({ block: "nearest" });
    },

    // Texto de la configuración, o null si algo falta (y lo dice)
    config() {
        this.error(""); this.error("", "uf_aviso");
        try {
            const c = this.aConfig(this.tabla.DataArray);
            return c ? JSON.stringify(c) : "";
        } catch (e) {
            this.error(e.message);
            if (e.fila !== undefined) this.tabla.NavTo(e.fila, 0);
            return null;
        }
    },

    previa() {
        const c = this.config();
        if (c !== null) this.previaDe(c);
    },

    guardar() {
        const c = this.config();
        if (c === null) return;
        const otros = this.tabla.DataArray.filter(f => f.name in this.guardados && this.dato(this.guardados[f.name]) !== this.dato(f.control));
        if (otros.length && !confirm(`Cambió el tipo de ${otros.map(f => `«${f.caption}»`).join(", ")}.\nLo ya capturado se conserva como está hasta que alguien lo vuelva a capturar. ¿Guardar?`)) return;
        const boton = document.getElementById("uf_guardar");
        boton.disabled = true;
        InduxsoftCrudlModel.InvokeService("./?var=" + encodeURIComponent(this.variable), { config: c, sys_recver: this.recver },
            r => {
                boton.disabled = false;
                this.recver = r.sys_recver;
                // Los nombres internos quedan fijos desde aquí
                const campos = c ? JSON.parse(c).fields : [];
                this.tabla.DataArray = campos.map(x => this.aFila(x));
                this.recuerda();
                this.pinta(Math.max(0, this.actual()));
                this.error("Se guardó. Los campos aparecen al volver a abrir la pantalla.", "uf_aviso");
                this.previaDe(c);
            },
            e => { boton.disabled = false; this.error(e?.message ?? JSON.stringify(e)); }, "POST", false);
    },

    previaDe(c) {
        const forma = document.getElementById("uf_forma_previa");
        forma.config.value = c;
        forma.submit();
    }
};
