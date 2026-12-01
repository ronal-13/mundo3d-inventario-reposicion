const payload = document.querySelector('#datos-vista');
export const datos = payload ? JSON.parse(payload.textContent) : {};
export const parametros = new URLSearchParams(location.search);
const numero = new Intl.NumberFormat('es-PE', {maximumFractionDigits: 2});
export const formato = valor => numero.format(valor);

export function el(etiqueta, clase, ...hijos) {
    const nodo = document.createElement(etiqueta);
    if (clase) nodo.className = clase;
    nodo.append(...hijos);
    return nodo;
}

export const colores = {
    'En camino': 'cyan', 'Stock bajo': 'amber', 'Reponer': 'red',
    'Disponible': 'green', 'Sin stock': 'red',
};

export function iconoProducto(categoria) {
    const iconos = {Filamentos: '◉', Resinas: '▣', Impresoras: '▤', Accesorios: '◆', Repuestos: '◇'};
    const nodo = el('span', 'product-icon', iconos[categoria] || '◇');
    nodo.setAttribute('aria-hidden', 'true');
    return nodo;
}

export function productoVisual(p, id) {
    const nombre = el('strong', '', p.nombre);
    if (id) nombre.id = id;
    return el('span', 'product-item', iconoProducto(p.categoria),
        el('span', '', nombre, el('small', '', p.codigo)));
}

export function enlace(url, clase, texto) {
    const nodo = el('a', clase, texto);
    nodo.href = url;
    return nodo;
}

export function boton(texto, clase, accion, etiqueta) {
    const nodo = el('button', clase, texto);
    nodo.type = 'button';
    nodo.addEventListener('click', accion);
    if (etiqueta) nodo.setAttribute('aria-label', etiqueta);
    return nodo;
}

export function urlCon(ruta, valores) {
    return ruta + '?' + new URLSearchParams(valores);
}

export function fechaCorta(movimiento) {
    const fecha = new Date(movimiento.fecha + 'T12:00:00');
    const dia = new Intl.DateTimeFormat('es-PE', {day: 'numeric', month: 'short'}).format(fecha);
    return dia + (movimiento.hora ? ' · ' + movimiento.hora.slice(0, 5) : '');
}

export function erroresFormulario(formulario, errores) {
    for (const mensaje of formulario.querySelectorAll('[data-error]')) {
        const campo = mensaje.dataset.error;
        const entrada = formulario.elements.namedItem(campo);
        const texto = errores[campo] || '';
        if (!mensaje.id) mensaje.id = formulario.id + '-' + campo + '-error';
        mensaje.textContent = texto;
        if (texto) {
            entrada.setAttribute('aria-invalid', 'true');
            entrada.setAttribute('aria-describedby', mensaje.id);
        } else {
            entrada.removeAttribute('aria-invalid');
            entrada.removeAttribute('aria-describedby');
        }
    }
}

export async function guardar(url, valores) {
    const respuesta = await fetch(url, {
        method: 'POST',
        headers: {'Content-Type': 'application/json', Accept: 'application/json'},
        body: JSON.stringify(valores),
    });
    const resultado = respuesta.headers.get('Content-Type')?.includes('application/json')
        ? await respuesta.json() : {};
    if (!respuesta.ok) {
        const error = new Error(resultado.error || 'No se pudo guardar. Vuelve a intentarlo.');
        error.campo = resultado.campo;
        throw error;
    }
    return resultado;
}

document.addEventListener('keydown', evento => {
    if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === 'k') {
        evento.preventDefault();
        document.querySelector('.top-search input')?.focus();
    }
});
