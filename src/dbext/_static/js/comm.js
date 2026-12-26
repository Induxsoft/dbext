// Canales de comunicación (V12 Mercurio): «Agregar» de la lista (comm/vista.json) pide el proveedor y el nombre
const comm = {
    agregar(boton) {
        if (boton) boton.disabled = true;
        const listo = () => { if (boton) boton.disabled = false; };
        InduxsoftCrudlModel.InvokeService('./?_view=proveedor', null,
            (proveedores) => { listo(); this.preguntar(proveedores ?? []); },
            (error) => { listo(); alert(error?.message ?? JSON.stringify(error)); },
            'GET', false
        );
    },

    campo(texto, control) {
        const caja = document.createElement('div');
        caja.className = 'mb-3';
        const l = document.createElement('label');
        l.className = 'form-label small mb-0';
        l.textContent = texto;
        l.htmlFor = control.id;
        caja.append(l, control);
        return caja;
    },

    async preguntar(proveedores) {
        const prov = document.createElement('select');
        prov.id = 'comm_proveedor';
        prov.className = 'form-select form-select-sm rounded-0';
        prov.append(...proveedores.map((p) => new Option(p.proveedor, p.sys_pk)));
        const nombre = document.createElement('input');
        nombre.id = 'comm_nombre';
        nombre.className = 'form-control form-control-sm rounded-0';
        nombre.maxLength = 32;

        const cuerpo = document.createElement('div');
        cuerpo.append(this.campo('Proveedor de comunicaciones:', prov), this.campo('Nombre:', nombre));
        const r = await V12Document.dialog({
            title: 'Agregar canal', element: cuerpo, size: 'sm',
            buttons: [{ text: 'Cancelar', value: null }, { text: 'Agregar', value: 'ok', primary: true }],
            onOpen: () => (proveedores.length > 1 ? prov : nombre).focus()
        });
        if (r !== 'ok') return;
        if (nombre.value.trim() === '' || !prov.value) {
            alert('El campo: ' + (prov.value ? 'nombre' : 'proveedor') + ' es requerido');
            return;
        }
        InduxsoftCrudlModel.InvokeService('./_new/', { proveedor: prov.value, nombre: nombre.value },
            () => { window.location.reload(); },
            (error) => { alert('No se pudo guardar el canal\n\n' + (error.message ?? JSON.stringify(error))); },
            'POST', false
        );
    }
};
