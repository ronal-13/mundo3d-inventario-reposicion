import {colores, datos, el, formato, productoVisual} from '../base.js';

const formulario = document.querySelector('#filtros-reporte');
const cuerpo = document.querySelector('#filas-reporte');

for (const fila of datos.filas) {
    const pendientes = fila.unidades_pendientes;
    const pedir = fila.unidades_para_pedir;
    const estado = el('span', 'badge ' + colores[fila.estado], fila.estado);
    cuerpo.append(el('tr', '',
        el('td', '', productoVisual(fila)),
        el('td', 'num', formato(fila.stock_fisico)),
        el('td', 'num', pendientes ? '+' + formato(pendientes) : '—'),
        el('td', 'num', formato(fila.stock_proyectado)),
        el('td', 'num', formato(fila.promedio_mensual_ventas)),
        el('td', 'num', formato(fila.stock_objetivo)),
        el('td', pedir ? 'num reporte-pedir' : 'num', pedir ? formato(pedir) + ' uds' : '—'),
        el('td', '', estado),
    ));
}

formulario.addEventListener('change', () => formulario.requestSubmit());
document.querySelector('#imprimir-reporte').addEventListener('click', () => window.print());
