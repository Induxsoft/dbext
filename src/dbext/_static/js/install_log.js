// Paquetes instalados (V12 Mercurio): «Reinstalar» de cada renglón (install_log/vista.json)
const install_log = {
    reinstalar(paquete) {
        alert('Este proceso puede tardar más de 3 minutos.');
        InduxsoftCrudlModel.InvokeService('./re-install/?packs=' + paquete, null,
            () => { window.location.reload(); },
            (error) => { if (error.message) alert(error.message); else console.error(error); },
            'PATCH', false, false
        );
    }
};
