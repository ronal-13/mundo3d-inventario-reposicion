import {datos, formato} from '../base.js';

const categoria = document.querySelector('#filtro-categoria');
const estado = document.querySelector('#filtro-estado');
const cuerpo = document.querySelector('#filas-reporte');
const vacio = document.querySelector('#reporte-vacio');
const exportar = document.querySelector('#exportar-reporte');
const filas = datos.filas || [];

function celda(fila, campo, clase = '') {
    const td = document.createElement('td');
    if (clase) td.className = clase;
    td.textContent = fila[campo] == null ? '—' : (typeof fila[campo] === 'number' ? formato(fila[campo]) : String(fila[campo]));
    return td;
}

function actualizar() {
    const visibles = filas.filter(f =>
        (!categoria.value || f.categoria === categoria.value)
        && (!estado.value || f.estado === estado.value)
    );
    cuerpo.replaceChildren();
    for (const fila of visibles) {
        const tr = document.createElement('tr');
        const producto = document.createElement('td');
        const nombre = document.createElement('strong');
        nombre.textContent = fila.nombre;
        const codigo = document.createElement('small');
        codigo.textContent = fila.codigo;
        codigo.style.display = 'block';
        codigo.className = 'muted';
        producto.append(nombre, codigo);
        tr.append(producto, celda(fila, 'categoria'));
        for (const campo of ['stock_fisico', 'unidades_pendientes', 'stock_proyectado', 'promedio_mensual_ventas', 'stock_objetivo', 'unidades_para_pedir']) {
            tr.append(celda(fila, campo, 'num'));
        }
        const tdEstado = document.createElement('td');
        const insignia = document.createElement('span');
        const tono = { 'En camino': 'cyan', 'Disponible': 'green', 'Sin stock': 'red', 'Reponer': 'red', 'Stock bajo': 'amber' };
        insignia.className = `reporte-estado ${tono[fila.estado] || 'amber'}`;
        insignia.textContent = fila.estado;
        tdEstado.append(insignia);
        tr.append(tdEstado);
        cuerpo.append(tr);
    }
    vacio.hidden = visibles.length > 0;
    document.querySelector('#cantidad-visible').textContent = `${visibles.length} ${visibles.length === 1 ? 'producto visible' : 'productos visibles'}`;
    const totales = {
        fisico: visibles.reduce((s, f) => s + f.stock_fisico, 0),
        pendiente: visibles.reduce((s, f) => s + f.unidades_pendientes, 0),
        proyectado: visibles.reduce((s, f) => s + f.stock_proyectado, 0),
        pedir: visibles.reduce((s, f) => s + f.unidades_para_pedir, 0),
    };
    document.querySelector('#pie-fisico').textContent = formato(totales.fisico);
    document.querySelector('#pie-pendiente').textContent = formato(totales.pendiente);
    document.querySelector('#pie-proyectado').textContent = formato(totales.proyectado);
    document.querySelector('#pie-pedir').textContent = formato(totales.pedir);
    exportar.href = '/reporte/exportar?' + new URLSearchParams({categoria: categoria.value, estado: estado.value});
}

categoria.addEventListener('change', actualizar);
estado.addEventListener('change', actualizar);
document.querySelector('#limpiar-filtros').addEventListener('click', () => {
    categoria.value = '';
    estado.value = '';
    actualizar();
});
document.querySelector('#imprimir-reporte').addEventListener('click', () => window.print());
actualizar();
