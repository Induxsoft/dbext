// Grupos de usuarios (V12 Mercurio): «Esquema de seguridad» abre el perfil del grupo (/!/dbext/profile/<id>/) en una ventana.
// Lo llama el botón de usergroup/vista.json.
const DbextGrupo = {
    esquema() {
        const id = Number(document.getElementById('mv_form').getAttribute('data-el-id') || 0);
        if (!id) return;
        const marco = document.createElement('iframe');
        marco.title = 'Esquema de seguridad';
        marco.style.cssText = 'width:100%; height:70vh; border:0;';
        marco.src = '/!/dbext/profile/' + id + '/?_output=raw&iframe=true';
        V12Document.dialog({ title: 'Esquema de seguridad', element: marco, size: 'lg', buttons: [{ text: 'Cerrar', value: null }] });
    }
};
