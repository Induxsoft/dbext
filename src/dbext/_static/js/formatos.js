// Formatos de impresión en PDF (/!/dbext/formatos/)
const formatos = {
    tabla: null, esNuevo: false, id: "",

    pedir(url, ok, metodo = "GET", datos = null, boton = null) {
        if (boton) boton.disabled = true;
        const fin = () => { if (boton) boton.disabled = false; };
        InduxsoftCrudlModel.InvokeService(url, datos, r => { fin(); ok(r); }, e => { fin(); this.error(e?.message ?? JSON.stringify(e)); }, metodo, false);
    },

    error(texto) {
        const caja = document.getElementById("formato_error");
        if (!caja) { alert(texto); return; }
        caja.textContent = texto;
        caja.classList.toggle("d-none", !texto);
        if (texto) caja.scrollIntoView({ block: "nearest" });
    },

    // ---------------------------------------------------------------- lista
    initLista(idTabla) {
        this.tabla = document.getElementById(idTabla);
        this.tabla?.addEventListener("dblclick", () => this.abrir());
        if (this.tabla && !this.tabla.DataArray?.length) {
            const p = document.createElement("p");
            p.className = "text-muted my-2";
            p.textContent = "Sin formatos, los documentos se imprimen con su diseño de siempre.";
            document.getElementById("work_area").prepend(p);
        }
    },

    actual() {
        const pk = this.tabla?.DataArray[this.tabla.CurrentRowIndex()]?.sys_pk;
        if (!pk) alert("Selecciona un formato de la lista.");
        return pk;
    },

    abrir() {
        const pk = this.actual();
        if (pk) window.location.href = `./${pk}/`;
    },

    eliminar() {
        const pk = this.actual();
        if (pk && confirm("¿Eliminar el formato? Los documentos que lo usan volverán a imprimirse con su diseño de siempre."))
            this.pedir(`./${pk}/`, () => window.location.reload(), "DELETE");
    },

    probar(boton) {
        this.pedir("/dbext/_services/formatos.dkl?op=probar", () => alert("El servicio de PDF responde correctamente."), "GET", null, boton);
    },

    // ---------------------------------------------------------------- forma
    initForma(esNuevo, id) {
        this.esNuevo = !!esNuevo;
        this.id = id;
        document.getElementById("frm_formato").addEventListener("submit", e => { e.preventDefault(); this.guardar(); });
        document.getElementById("elemento").addEventListener("change", e => {
            window.location.href = "?elemento=" + encodeURIComponent(e.target.value);
        });
        const tabla = document.getElementById("tbl_usos");
        tabla.onTdPaint = (td, fila, columna, campo) => { if (campo === "usar") this.casilla(td, tabla.DataArray[fila]); };
        tabla._printRows();
    },

    // Casilla que se marca con un clic, sin entrar a editar la celda
    casilla(td, uso) {
        if (!uso) return;
        const c = document.createElement("input");
        c.type = "checkbox";
        c.checked = ["1", "true"].includes(String(uso.usar).toLowerCase());
        c.setAttribute("aria-label", `Usar en ${uso.cdocumento} ${uso.serie}`);
        c.addEventListener("change", () => { uso.usar = c.checked ? 1 : 0; });
        // edit-table redibuja la celda al enfocarla: los eventos de la casilla no deben llegarle
        for (const evento of ["pointerdown", "mousedown", "mouseup", "click", "dblclick", "focusin", "keydown"])
            c.addEventListener(evento, e => e.stopPropagation());
        td.style.textAlign = "center";
        td.replaceChildren(c);
    },

    // Códice genera UTF-8; otras herramientas pueden guardar UTF-16, que se reconoce por su marca inicial
    async leerXslt() {
        const archivo = document.getElementById("xslt_archivo").files[0];
        if (!archivo) return null;
        const bytes = new Uint8Array(await archivo.arrayBuffer());
        let codigo = "utf-8";
        if (bytes[0] === 0xFF && bytes[1] === 0xFE) codigo = "utf-16le";
        if (bytes[0] === 0xFE && bytes[1] === 0xFF) codigo = "utf-16be";
        return { nombre: archivo.name, texto: new TextDecoder(codigo).decode(bytes) };
    },

    async guardar() {
        this.error("");
        const forma = document.getElementById("frm_formato");
        const datos = {
            nombre: forma.nombre.value,
            elemento: forma.elemento.value,
            sys_recver: forma.sys_recver.value,
            usos: document.getElementById("tbl_usos").DataArray
                .filter(u => ["1", "true"].includes(String(u.usar).toLowerCase()))
                .map(u => ({ usar: 1, documento: u.documento, block: u.block }))
        };
        const xslt = await this.leerXslt();
        if (!xslt && this.esNuevo) { this.error("Falta la plantilla: sube la hoja XSLT que genera Códice Xml Reports."); return; }
        if (xslt) { datos.archivo = xslt.nombre; datos.xslt = xslt.texto; }
        this.pedir(".", () => { window.location.href = "/!/dbext/formatos/"; }, this.esNuevo ? "POST" : "PATCH", datos, document.getElementById("btn_guardar"));
    },

    muestra() {
        const elemento = document.getElementById("elemento").value;
        window.location.href = "/dbext/_services/formatos.dkl?op=muestra&elemento=" + encodeURIComponent(elemento);
    },

    ver(boton) {
        this.pedir("/dbext/_services/formatos.dkl?op=ejemplo&id=" + this.id, r => window.open(r.url, "_blank"), "GET", null, boton);
    }
};
