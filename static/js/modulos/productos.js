import {boton, colores, datos, el, enlace, fechaCorta, formato, parametros, productoVisual, urlCon} from '../base.js';

const {productos, historial} = datos;
const q = document.querySelector('#busqueda');
const categoria = document.querySelector('#categoria');
const estado = document.querySelector('#estado');
const orden = document.querySelector('#orden');
const filas = document.querySelector('#filas-productos');
const paginas = document.querySelector('#paginas');
const dialogo = document.querySelector('#detalle-producto');
const tamano = 8;
let pagina = 1;

for (const nombre of [...new Set(productos.map(p => p.categoria))].sort((a, b) => a.localeCompare(b, 'es'))) {
    categoria.add(new Option(nombre, nombre));
}
for (const nombre of Object.keys(colores)) estado.add(new Option(nombre, nombre));
q.value = parametros.get('q') || '';
document.querySelector('#total-productos').textContent = formato(productos.length) + ' artículos registrados';

function render() {
    const termino = q.value.trim().toLocaleLowerCase('es');
    const lista = productos.filter(p =>
        [p.codigo, p.nombre, p.categoria].some(v => v.toLocaleLowerCase('es').includes(termino))
        && (!categoria.value || p.categoria === categoria.value)
        && (!estado.value || p.estado === estado.value));

    lista.sort((a, b) => {
        if (orden.value === 'nombre') return a.nombre.localeCompare(b.nombre, 'es');
        if (orden.value === 'stock') return a.stock_fisico - b.stock_fisico;
        return b.reposicion_sugerida - a.reposicion_sugerida || a.stock_fisico - b.stock_fisico;
    });

    const total = Math.max(1, Math.ceil(lista.length / tamano));
    pagina = Math.min(pagina, total);
    const desde = (pagina - 1) * tamano;
    const visibles = lista.slice(desde, desde + tamano);
    filas.replaceChildren(...visibles.map(fila));
    document.querySelector('#cantidad-visible').textContent = lista.length
        ? 'Mostrando ' + (desde + 1) + '–' + (desde + visibles.length) + ' de ' + lista.length
        : '0 resultados';
    const vacio = document.querySelector('#sin-productos');
    vacio.hidden = !!lista.length;
    vacio.textContent = productos.length ? 'No se encontraron productos para esos filtros.' : 'Todavía no hay productos registrados.';
    document.querySelector('#pagina-actual').textContent = lista.length ? 'Página ' + pagina + ' de ' + total : '';
    paginas.replaceChildren();
    if (total > 1) dibujarPaginas(total);
}

function dibujarPaginas(total) {
    function ir(n) { pagina = n; render(); }
    const anterior = boton('‹', 'btn', () => ir(pagina - 1), 'Página anterior');
    const siguiente = boton('›', 'btn', () => ir(pagina + 1), 'Página siguiente');
    anterior.disabled = pagina === 1;
    siguiente.disabled = pagina === total;
    const numeros = [...new Set([1, pagina - 1, pagina, pagina + 1, total])]
        .filter(n => n > 0 && n <= total).sort((a, b) => a - b);
    paginas.append(anterior);
    numeros.forEach((n, i) => {
        if (i && numeros[i - 1] + 1 < n) paginas.append(el('span', '', '…'));
        const actual = n === pagina;
        const item = boton(String(n), actual ? 'btn primary' : 'btn', () => ir(n), 'Página ' + n);
        if (actual) item.setAttribute('aria-current', 'page');
        paginas.append(item);
    });
    paginas.append(siguiente);
}

function fila(p) {
    const clase = colores[p.estado];
    const detalle = boton('', 'plain', () => abrirDetalle(p));
    detalle.append(productoVisual(p));
    const medida = el('span', 'meter ' + clase, el('i'));
    medida.firstChild.style.width = Math.min(100, p.stock_fisico / Math.max(1, p.stock_objetivo) * 100) + '%';
    medida.setAttribute('aria-hidden', 'true');
    return el('tr', '',
        el('td', '', detalle), el('td', '', p.categoria),
        el('td', '', formato(p.stock_fisico), medida),
        el('td', '', p.unidades_pendientes ? '+' + formato(p.unidades_pendientes) : '—'),
        el('td', '', formato(p.stock_proyectado)),
        el('td', '', el('span', 'badge ' + clase, p.estado)),
        el('td', '', boton('···', 'plain ellipsis', () => abrirDetalle(p), 'Detalle de ' + p.nombre)));
}

function abrirDetalle(p) {
    const identidad = productoVisual(p, 'detalle-titulo');
    identidad.lastChild.lastChild.textContent = p.codigo + ' · ' + p.categoria;
    identidad.lastChild.append(el('span', 'badge ' + colores[p.estado], p.estado));
    const cierre = boton('×', 'btn', () => dialogo.close(), 'Cerrar detalle');
    const cabecera = el('header', 'drawer-head', identidad, cierre);
    const indicadores = el('div', 'drawer-stats', ...[
        ['Stock físico', formato(p.stock_fisico)],
        ['En camino', '+' + formato(p.unidades_pendientes)],
        ['Proyectado', formato(p.stock_proyectado)],
    ].map(([nombre, valor]) => el('div', '', el('small', '', nombre), el('strong', '', valor))));

    const promedio = formato(p.promedio_mensual_ventas);
    const cobertura = formato(p.meses_cobertura);
    const calculo = el('dl', '', ...[
        ['Ventas promedio', promedio + ' uds / mes'],
        ['Meses de cobertura', cobertura + ' meses'],
        ['Stock objetivo', promedio + ' × ' + cobertura + ' = ' + formato(p.stock_objetivo) + ' uds'],
        ['Stock proyectado', p.stock_fisico + ' + ' + p.unidades_pendientes + ' = ' + p.stock_proyectado + ' uds'],
        ['Reposición sugerida', formato(p.reposicion_sugerida) + ' uds', 'sugerencia'],
    ].map(([nombre, valor, clase]) => el('div', clase, el('dt', '', nombre), el('dd', '', valor))));

    const urlHistorial = urlCon('/movimientos', {historial: p.codigo, periodo: '0'});
    const movimientos = Object.hasOwn(historial, p.codigo) ? historial[p.codigo] : [];
    const recientes = el('section', '', el('header', 'section-top', el('h2', '', 'Últimos movimientos'),
        enlace(urlHistorial, 'text-link', 'Ver todos')));
    if (!movimientos.length) recientes.append(el('p', 'empty', 'Todavía no hay movimientos.'));
    for (const m of movimientos) {
        const entrada = m.tipo === 'entrada';
        recientes.append(el('div', 'drawer-mov', el('span', 'muted',
            (entrada ? 'Entrada' : 'Salida') + ' · ' + fechaCorta(m)),
        el('strong', entrada ? 'success' : 'danger', (entrada ? '+' : '−') + formato(m.cantidad) + ' uds')));
    }
    const acciones = el('footer', 'drawer-actions',
        enlace(urlCon('/movimientos', {producto: p.codigo, tipo: 'entrada'}), 'btn primary', '↓ Registrar entrada'),
        enlace(urlCon('/movimientos', {producto: p.codigo, tipo: 'salida'}), 'btn', '↑ Registrar salida'));
    dialogo.firstElementChild.replaceChildren(cabecera, el('div', 'drawer-body', indicadores,
        el('section', 'card calculo', el('h2', '', '¿Cuánto conviene pedir?'), calculo), recientes), acciones);
    if (!dialogo.open) dialogo.showModal();
    cierre.focus();
}

q.addEventListener('input', () => { pagina = 1; render(); });
for (const control of [categoria, estado, orden]) {
    control.addEventListener('change', () => { pagina = 1; render(); });
}
dialogo.addEventListener('click', evento => { if (evento.target === dialogo) dialogo.close(); });
render();
const inicial = productos.find(p => p.codigo === parametros.get('detalle'));
if (inicial) abrirDetalle(inicial);
