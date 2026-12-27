/*
    dbext (V12 Mercurio): lo que vista.json no puede declarar en los formularios de divisas, tipos de autorización, tipos de
    documento, integraciones y series de folios (form.script). Se carga antes de V12Document.init.
      atributos: los de cada control (tipo numérico, mínimo, requerido…), los mismos de la pantalla de siempre.
      solo_ver: controles que se ven, no se editan y no se mandan.
      requeridos: el mensaje de un campo que la pantalla exige y el elemento del DDM no.
      listo: lo demás de esa pantalla.
*/
(function (global) {
    'use strict';
    const D = global.V12Document, f = document.getElementById('mv_form');
    if (!D || !f) return;
    const nuevo = !Number(f.getAttribute('data-el-id') || 0);
    const control = (n) => f.querySelector('[name="' + n + '"]:not([type=hidden])');

    const PANTALLAS = {
        'dbext.divisa': {
            atributos: {
                tcambio: { type: 'number', step: '0.000001', min: '1', max: '9999999999.99999999' },
                decimales: { type: 'number', step: '1', min: '0' }
            }
        },
        'dbext.tipo_autorizacion': {
            // como siempre, en el alta el mínimo de usuarios se escribe (el DDM lo propone en 1)
            listo: () => { if (nuevo) control('min_users').value = ''; }
        },
        'dbext.tipo_documento': {
            // La lista de este catálogo selecciona por id
            listo: () => { const ir = D.go; D.go = (url, aviso) => ir(url.indexOf('_select=') < 0 ? url + '?_select=' + control('id').value + '&_key=id' : url, aviso); },
            atributos: { id: { type: 'number', placeholder: String(1 + Math.floor(Math.random() * 100)) } },
            solo_ver: nuevo ? [] : ['id']   // la clave no se cambia
        },
        'dbext.integracion': {
            listo: () => {
                // Source es de una línea aunque admita 1024 caracteres: Enter guarda, como en una caja de texto
                control('source').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); D.save(); } });
                if (!nuevo) urlDeIntegracion();
            }
        },
        'dbext.serie_folios': {
            atributos: {
                serie: { required: '', maxlength: '10' },
                finicial: { type: 'number', min: '1' },
                numcontrol: { type: 'number' }
            },
            requeridos: { serie: 'Indique la serie.' },
            solo_ver: ['fultimo']           // lo mueven los documentos mientras esta pantalla está abierta
        }
    };

    // Dirección a la que se envían los datos de la integración
    function urlDeIntegracion() {
        const caja = document.createElement('div');
        caja.className = 'col-md-12 mt-4 border';
        const t = document.createElement('h6'); t.textContent = 'POST:';
        const u = document.createElement('small'); u.className = 'fw-bold';
        u.textContent = global.location.origin + '/!/sise/' + control('id').value + '/';
        caja.append(t, u);
        control('token').closest('.row').appendChild(caja);
    }

    const p = PANTALLAS[f.getAttribute('data-el-element')];
    if (!p) return;
    Object.entries(p.atributos || {}).forEach(([n, at]) => {
        const c = control(n);
        if (c) Object.entries(at).forEach(([k, v]) => c.setAttribute(k, v));
    });
    // Ubicaciones: el catálogo de catbas, con su propio privilegio (dbext no depende de catbas y no declara su buscador)
    const ubicacion = document.getElementById('ik_ubicacion');
    if (ubicacion) ubicacion.setAttribute('data-source', '/!/catbas/ubicacion/?s=@search');

    D.extend({
        ready: () => {
            Object.entries(p.requeridos || {}).forEach(([n, m]) => D.requires.push({ fields: [n], message: m }));
            (p.solo_ver || []).forEach((n) => { control(n).disabled = true; });
            if (p.listo) p.listo();
        },
        // Mínimos, máximos y pasos de los controles (el formulario va con novalidate)
        beforeSave: (cuerpo) => {
            (p.solo_ver || []).forEach((n) => { delete cuerpo[n]; });
            const malo = Array.from(f.elements).find((c) => c.willValidate && !c.checkValidity());
            if (!malo) return cuerpo;
            D.showTabOf(malo);
            malo.classList.add('is-invalid');
            malo.focus();
            const l = f.querySelector('label[for="' + malo.id + '"]');
            throw { code: 0, message: (l ? l.textContent.replace(/:\s*$/, '') + ': ' : '') + malo.validationMessage };
        }
    });
})(window);
