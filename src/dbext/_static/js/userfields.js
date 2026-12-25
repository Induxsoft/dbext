/*
	Campos adicionales de V12 (sys_user_fields, D118). Lo carga dbr.userfields.section.

	La sección tiene un control por campo, sin name (no viaja), y un campo oculto sys_user_fields, que es lo único que se
	envía: {"color": "R", "garantia": "12", "urgente": true}. El oculto se mantiene al día en cada cambio, así que da igual
	cómo se envíe el formulario (botón, form.submit(), new FormData(form) o leer form.elements).

	Un campo que nadie tocó se devuelve como estaba guardado (data-uf-saved), o no se envía si no había nada: lo que el
	control no puede mostrar (un salto de línea en una caja de texto, un texto en un campo que hoy es numérico) no se pierde.
	Un campo que se dejó vacío va como null: el servidor lo borra. Los valores los valida y convierte el servidor.
*/
(function (global) {
	'use strict';
	if (global.UserFields) { global.UserFields.init(); return; }

	const listas = new WeakMap();   // sección → { nombre: valor con el que abrió }

	const controles = (seccion) => Array.from(seccion.querySelectorAll('[data-uf]'));
	const valor = (c) => (c.type === 'checkbox') ? c.checked : c.value;

	// Lo que mostraba el control al abrir, aunque el navegador haya restaurado otra cosa al recargar
	function inicial(c) {
		if (c.type === 'checkbox') return c.defaultChecked;
		if (c.tagName === 'SELECT') {
			const o = Array.from(c.options).find((x) => x.defaultSelected) || c.options[0];
			return o ? o.value : '';
		}
		// un control igual con el valor del HTML: así queda como lo limpia el navegador («abc» en un número es vacío)
		const x = document.createElement(c.tagName);
		if (c.tagName !== 'TEXTAREA') x.type = c.type;
		x.value = c.defaultValue;
		return x.value;
	}

	const leer = (texto) => { try { return JSON.parse(texto || '{}') || {}; } catch (e) { return {}; } };

	// Forma corta de una sección
	function datos(seccion) {
		const oculto = seccion.querySelector('[data-uf-target]');
		const guardado = leer(oculto && oculto.getAttribute('data-uf-saved'));
		const nuevo = !!oculto && oculto.getAttribute('data-uf-new') === '1';
		const antes = listas.get(seccion) || {};
		const d = {};
		controles(seccion).forEach((c) => {
			const n = c.getAttribute('data-uf');
			const v = valor(c);
			if (v === antes[n]) {
				if (Object.prototype.hasOwnProperty.call(guardado, n)) { d[n] = guardado[n]; return; }
				if (!nuevo || v === '') return;
			}
			d[n] = (v === '') ? null : v;
		});
		return d;
	}

	function sincroniza(seccion) {
		const oculto = seccion.querySelector('[data-uf-target]');
		if (oculto) oculto.value = JSON.stringify(datos(seccion));
	}

	// Prepara las secciones de la página que aún no lo están; se puede llamar otra vez si se agregan después
	function init(raiz) {
		(raiz || document).querySelectorAll('[data-uf-section]').forEach((seccion) => {
			if (listas.has(seccion)) return;
			const antes = {};
			controles(seccion).forEach((c) => { antes[c.getAttribute('data-uf')] = inicial(c); });
			listas.set(seccion, antes);
			if (!seccion.querySelector('[data-uf-target]')) return;   // solo ver
			const al = () => sincroniza(seccion);
			seccion.addEventListener('input', al);
			seccion.addEventListener('change', al);
			// Un formulario que bloquea Enter (producto) no debe impedir el salto de línea en un texto largo
			seccion.addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.tagName === 'TEXTAREA') e.stopPropagation(); });
			const form = seccion.closest('form');
			if (form) {
				// por si otro código puso un valor sin avisar; formdata ocurre en todo envío
				form.addEventListener('formdata', (e) => { al(); e.formData.set('sys_user_fields', seccion.querySelector('[data-uf-target]').value); });
				form.addEventListener('reset', () => setTimeout(al, 0));
			}
			al();
		});
	}

	global.UserFields = { init, data: datos, sync: sincroniza };
	init();
	// el navegador restaura los valores al recargar o al volver atrás después de este punto
	const todas = () => document.querySelectorAll('[data-uf-section]').forEach(sincroniza);
	document.addEventListener('DOMContentLoaded', () => { init(); todas(); });
	global.addEventListener('pageshow', todas);
})(window);
