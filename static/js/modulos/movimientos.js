import {boton, datos, el, erroresFormulario, fechaCorta, formato, guardar, parametros, productoVisual} from '../base.js';

const form = document.querySelector('#registro-movimiento');
const {codigo_producto, cantidad, motivo, nota, fecha} = form.elements;
const usarStock = document.querySelector('#usar-stock');
const guardarBoton = document.querySelector('#guardar-movimiento');
const resultado = document.querySelector('#resultado-movimiento');
const periodo = document.querySelector('#periodo');
const productos = new Map(datos.productos.map(p => [p.codigo, p]));
const motivos = {entrada: ['Compra', 'Devolución', 'Ajuste'], salida: ['Venta', 'Merma', 'Ajuste']};
const movil = window.matchMedia('(max-width: 720px)');
let tipo = parametros.get('tipo') === 'salida' ? 'salida' : 'entrada';
let filtroTipo = 'todos';
let filtroProducto = parametros.get('historial') || '';
let guardando = false;

codigo_producto.value = parametros.get('producto') || filtroProducto || '';
if (['7', '30', '0'].includes(parametros.get('periodo'))) periodo.value = parametros.get('periodo');

function configurarTipo(valor) {
    tipo = valor;
    form.querySelectorAll('[data-tipo]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tipo === tipo)));
    motivo.replaceChildren(...motivos[tipo].map(nombre => new Option(nombre, nombre)));
    guardarBoton.textContent = 'Guardar ' + tipo;
    actualizarTitulo();
    actualizarVista();
}

function actualizarTitulo() {
    document.querySelector('#titulo-movimientos').textContent = movil.matches ? 'Registrar ' + tipo : 'Movimientos';
}

function actualizarVista() {
    const p = productos.get(codigo_producto.value);
    const saldo = p?.stock_fisico;
    const unidades = Number(cantidad.value);
    const exceso = tipo === 'salida' && p && unidades > saldo;
    const valida = Number.isSafeInteger(unidades) && unidades > 0;
    document.querySelector('#stock-disponible').textContent = p ? 'En almacén ahora: ' + formato(saldo) + ' uds' : '';
    usarStock.hidden = !exceso || !saldo;
    usarStock.textContent = 'Usar ' + formato(saldo || 0);
    const destino = valida && !exceso ? saldo + (tipo === 'entrada' ? unidades : -unidades) : saldo;
    document.querySelector('#vista-saldo').textContent = p ? formato(saldo) + ' → ' + formato(destino) : '—';
    guardarBoton.disabled = guardando || !p || exceso;
    const campos = exceso ? {cantidad: 'No puedes sacar ' + unidades + ': en almacén solo hay ' + saldo + ' unidades.'} : {};
    erroresFormulario(form, campos);
    return campos;
}

function renderHistorial() {
    const dias = Number(periodo.value);
    const inicio = new Date(datos.hoy + 'T12:00:00Z');
    inicio.setUTCDate(inicio.getUTCDate() - dias + 1);
    const desde = inicio.toISOString().slice(0, 10);
    const base = datos.historial.filter(m => (!dias || m.fecha >= desde)
        && (!filtroProducto || m.codigo === filtroProducto));
    for (const b of document.querySelectorAll('[data-historial]')) {
        const modo = b.dataset.historial;
        b.setAttribute('aria-pressed', String(modo === filtroTipo));
        b.querySelector('small').textContent = base.filter(m => modo === 'todos' || m.tipo === modo).length;
    }
    const filtro = document.querySelector('#filtro-producto');
    filtro.hidden = !filtroProducto;
    if (filtroProducto) filtro.replaceChildren('Producto: ' + (productos.get(filtroProducto)?.nombre || filtroProducto),
        boton('Quitar filtro', 'plain text-link', () => { filtroProducto = ''; renderHistorial(); }));
    const filas = base.filter(m => filtroTipo === 'todos' || m.tipo === filtroTipo);
    document.querySelector('#sin-movimientos').hidden = !!filas.length;
    document.querySelector('#filas-movimientos').replaceChildren(...filas.map(m => {
        const entrada = m.tipo === 'entrada';
        const registro = el('tr', '',
            el('td', '', el('span', 'movement-type ' + m.tipo, el('i', '', entrada ? '↓' : '↑'), entrada ? 'Entrada' : 'Salida')),
            el('td', '', productoVisual(m)),
            el('td', '', (entrada ? '+' : '−') + formato(m.cantidad) + ' uds'),
            el('td', '', m.motivo),
            el('td', '', fechaCorta(m)));
        if (m.nota) registro.cells[3].append(el('small', 'muted', ' · ' + m.nota));
        return registro;
    }));
}

usarStock.addEventListener('click', () => {
    cantidad.value = productos.get(codigo_producto.value).stock_fisico;
    actualizarVista();
    cantidad.focus();
});
form.querySelectorAll('[data-paso]').forEach(b => b.addEventListener('click', () => {
    cantidad.value = Math.max(1, (Number(cantidad.value) || 0) + Number(b.dataset.paso));
    actualizarVista();
}));
form.querySelectorAll('[data-tipo]').forEach(b => b.addEventListener('click', () => configurarTipo(b.dataset.tipo)));
movil.addEventListener('change', actualizarTitulo);
form.addEventListener('input', () => { resultado.hidden = true; actualizarVista(); });
periodo.addEventListener('change', renderHistorial);
document.querySelectorAll('[data-historial]').forEach(b => b.addEventListener('click', () => {
    filtroTipo = b.dataset.historial;
    renderHistorial();
}));

form.addEventListener('submit', async evento => {
    evento.preventDefault();
    if (guardando) return;
    resultado.hidden = true;
    const campos = actualizarVista();
    const unidades = Number(cantidad.value);
    if (!Number.isSafeInteger(unidades) || unidades <= 0) campos.cantidad = 'Ingresa una cantidad entera mayor que cero.';
    if (!codigo_producto.value) campos.codigo_producto = 'Selecciona un producto.';
    if (!fecha.value || fecha.value > datos.hoy) campos.fecha = 'Ingresa una fecha válida hasta el día de hoy.';
    if (Object.keys(campos).length) {
        erroresFormulario(form, campos);
        form.elements.namedItem(Object.keys(campos)[0]).focus();
        return;
    }
    guardando = true;
    actualizarVista();
    try {
        await guardar('/api/movimientos', {
            codigo_producto: codigo_producto.value, tipo, cantidad: unidades, motivo: motivo.value,
            fecha: fecha.value, nota: nota.value,
        });
        const actual = new URL(location.href);
        actual.searchParams.set('guardado', '1');
        actual.searchParams.set('producto', codigo_producto.value);
        actual.searchParams.set('tipo', tipo);
        location.replace(actual);
    } catch (error) {
        guardando = false;
        actualizarVista();
        if (error.campo && form.elements.namedItem(error.campo)) {
            erroresFormulario(form, {[error.campo]: error.message});
            form.elements.namedItem(error.campo).focus();
        } else {
            resultado.textContent = error.message;
            resultado.className = 'danger';
            resultado.hidden = false;
        }
    }
});

configurarTipo(tipo);
renderHistorial();
if (parametros.has('guardado')) {
    resultado.textContent = 'Movimiento registrado correctamente.';
    resultado.className = 'success';
    resultado.hidden = false;
    const actual = new URL(location.href);
    actual.searchParams.delete('guardado');
    history.replaceState({}, '', actual);
}
