// Notificaciones programadas (V12 Mercurio): «Cancelar» de la lista (snd_scheduled_notif/vista.json)
const snd_scheduled_notif = {
    tabla: null, boton: null,

    init(idTabla) {
        this.tabla = document.getElementById(idTabla);
        this.boton = document.getElementById('btn-cancel');
        this.boton?.classList.add('btn-danger');
        this.revisar();
        // Solo se cancela una pendiente: el botón sigue al renglón elegido
        const enlazar = () => {
            if (!this.tabla?.Events) return void setTimeout(enlazar, 50);
            this.tabla.Events['rowchanged'] = () => this.revisar();
        };
        if (this.tabla) enlazar();
    },

    renglon() {
        const t = this.tabla;
        return (t?.DataArray && typeof t.CurrentRowIndex === 'function') ? (t.DataArray[t.CurrentRowIndex()] ?? null) : null;
    },

    revisar() {
        if (this.boton) this.boton.disabled = this.renglon()?.status !== 'pending';
    },

    cancelar() {
        const r = this.renglon();
        if (!r) { alert('Seleccione una notificación de la lista.'); return; }
        if (r.status !== 'pending') { alert('Solo se pueden cancelar notificaciones en estado Pendiente.'); return; }
        if (!confirm(`¿Cancelar la notificación programada para "${r.recipient_name}" el ${r.scheduled_for ?? ''}?\n\nEsta acción no se puede deshacer.`)) return;
        InduxsoftCrudlModel.InvokeService('./' + r.sys_pk + '/', {},
            () => { window.location.reload(); },
            (error) => { alert('Error al cancelar: ' + error.message); },
            'DELETE', false
        );
    }
};
