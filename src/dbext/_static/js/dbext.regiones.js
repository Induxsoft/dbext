/*
    dbext (V12 Mercurio): estados y ciudades en las vistas comunes de lista y formulario (vista.json: scripts y script).
    Se llega eligiendo el país (edoprov/?pais=5) o el estado (ciudad/?edo=7&p=5), y ese dato se conserva al buscar, agregar, guardar
    y salir. Aquí va solo eso; el enlace de cada renglón y el de Editar los arma la lista (vista.json, template).
      - Lista de estados: pais.   Formulario de estado: p (el país).
      - Lista y formulario de ciudad: edo (el estado) y p (su país).
*/
(function (global) {
    'use strict';
    const q = new URLSearchParams(global.location.search);
    const numero = (n) => { const v = Number(q.get(n)); return Number.isInteger(v) && v > 0 ? String(v) : ''; };
    const salir = () => document.getElementById('btn_go_back');

    function lista(entidad) {
        const pais = numero('pais'), edo = numero('edo'), p = numero('p');
        const fijos = entidad === 'edoprov' ? (pais ? { pais: pais } : null) : (edo ? { edo: edo, p: p } : null);
        // Salir de las ciudades regresa a los estados del país de donde se vino
        if (entidad === 'ciudad' && p && salir()) salir().setAttribute('href', '/!/dbext/edoprov/?pais=' + p);
        if (!fijos) return;
        const f = document.getElementById('form-filter');
        if (f) Object.keys(fijos).forEach((k) => {
            const c = document.createElement('input');
            c.type = 'hidden'; c.name = k; c.value = fijos[k];
            f.appendChild(c);
        });
        const nuevo = entidad === 'edoprov' ? '?p=' + pais : '?edo=' + edo + '&p=' + p;
        document.querySelectorAll('#top_area a[href="./_new/"]').forEach((a) => a.setAttribute('href', './_new/' + nuevo));
    }

    // Guardar y Salir regresan a la lista de donde se llegó: V12Document agrega data-mv-keep a sus direcciones
    function formulario(f) {
        // Lo obligatorio, con la ventana de siempre
        const D = global.V12Document, revisa = D.check;
        D.check = function () {
            const falta = [['codigo', 'Código'], ['nombre', 'Nombre']].find(([n]) => f.querySelector('[name="' + n + '"]').value === '');
            if (falta) { alert('Rellene el campo: ' + falta[1]); return false; }
            return revisa.apply(D, arguments);
        };
        const edo = numero('edo'), p = numero('p');
        const deEstado = f.getAttribute('data-el-element') === 'dbext.estado';
        const conserva = deEstado ? (p ? 'pais=' + p : '') : (edo ? 'edo=' + edo + '&p=' + p : '');
        if (!conserva) return;
        f.setAttribute('data-mv-keep', conserva);
        if (salir()) salir().setAttribute('href', '../?' + conserva);
    }

    const f = document.getElementById('mv_form');
    if (f) formulario(f);
    else if (document.getElementById('tbl_edoprov')) lista('edoprov');
    else if (document.getElementById('tbl_ciudad')) lista('ciudad');
})(window);
