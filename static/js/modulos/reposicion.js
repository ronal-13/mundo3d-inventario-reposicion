import {datos, el, formato, guardar, productoVisual} from '../base.js';

const catalogo = Array.isArray(datos.productos) ? datos.productos : [];
const oficiales = catalogo.filter(p => p.reposicion_sugerida > 0);
const seleccionados = new Set();
const coberturas = new Set(catalogo.map(p => p.meses_cobertura));
const coberturaOficial = coberturas.size === 1 ? catalogo[0].meses_cobertura : null;

const inputCobertura = document.querySelector('#cobertura-global');
const restarCobertura = document.querySelector('#restar-cobertura');
const sumarCobertura = document.querySelector('#sumar-cobertura');
const unidadCobertura = document.querySelector('#unidad-cobertura');
const checkEnCamino = document.querySelector('#contar-en-camino');
const badgeSimulacion = document.querySelector('#etiqueta-simulacion');
const controlesSimulacion = document.querySelector('#controles-simulacion');
const ayudaSimulacion = document.querySelector('#ayuda-simulacion');
const btnVolverOficial = document.querySelector('#volver-a-cobertura-oficial');
const metricProductos = document.querySelector('#metric-productos');
const metricUnidades = document.querySelector('#metric-unidades');
const metricSinCamino = document.querySelector('#metric-sin-camino');
const tbody = document.querySelector('#filas-reposicion');
const vacio = document.querySelector('#sin-reposicion');
const checkTodos = document.querySelector('#seleccionar-todos');
const seleccionCantidad = document.querySelector('#seleccion-cantidad');
const seleccionDetalle = document.querySelector('#seleccion-detalle');
const btnLimpiar = document.querySelector('#limpiar-seleccion');
const btnCrearTop = document.querySelector('#crear-pedido-top');
const btnCrearBottom = document.querySelector('#crear-pedido-bottom');
const textoCrearPedido = document.querySelector('#texto-crear-pedido');
const mensaje = document.querySelector('#mensaje-reposicion');

let enviando = false;

inputCobertura.placeholder = coberturaOficial === null
    ? 'Por producto'
    : `${formato(coberturaOficial)} ${coberturaOficial === 1 ? 'mes' : 'meses'}`;

function esSimulacion() {
    return inputCobertura.value !== '' || inputCobertura.validity.badInput || !checkEnCamino.checked;
}

function coberturaInvalida() {
    return !inputCobertura.validity.valid
        || (inputCobertura.value !== '' && !(inputCobertura.valueAsNumber > 0));
}

function coberturaVisible() {
    if (inputCobertura.value !== '' && !coberturaInvalida()) return inputCobertura.valueAsNumber;
    return coberturaOficial ?? 2;
}

function filasActuales() {
    if (!esSimulacion()) {
        return oficiales;
    }
    const coberturaGlobal = !coberturaInvalida() && inputCobertura.value !== ''
        ? inputCobertura.valueAsNumber : null;
    const contarCamino = checkEnCamino.checked;
    return catalogo
        .map((p) => {
            const cobertura = coberturaGlobal ?? p.meses_cobertura;
            const enCamino = contarCamino ? p.unidades_pendientes : 0;
            const proyectado = p.stock_fisico + enCamino;
            const objetivo = p.promedio_mensual_ventas * cobertura;
            const sugerida = Math.max(0, objetivo - proyectado);
            const pedir = Math.ceil(sugerida);
            return {
                ...p,
                meses_cobertura: cobertura,
                stock_proyectado: proyectado,
                stock_objetivo: objetivo,
                reposicion_sugerida: sugerida,
                unidades_para_pedir: pedir,
            };
        })
        .filter((p) => p.reposicion_sugerida > 0);
}

function mostrarMensaje(texto, esError = false) {
    mensaje.textContent = texto;
    mensaje.classList.toggle('is-error', esError);
    mensaje.hidden = false;
}

function ocultarMensaje() {
    mensaje.hidden = true;
}

function visualProducto(fila) {
    const producto = productoVisual(fila);
    const icono = producto.firstElementChild;
    const palabras = fila.nombre.toLowerCase().split(/\s+/);
    const colores = ['azul', 'verde', 'rojo', 'blanco', 'gris'];
    let estilo = [];
    if (fila.categoria === 'Filamentos') {
        const color = colores.find(valor => palabras.includes(valor));
        estilo = color ? ['rollo', 'rollo-' + color] : ['rollo'];
    } else if (fila.categoria === 'Resinas') {
        estilo = palabras.includes('transparente') ? ['resina', 'resina-azul'] : ['resina'];
    } else if (fila.categoria === 'Accesorios' && palabras.includes('boquilla')) {
        estilo = ['boquilla'];
    } else if (fila.categoria === 'Accesorios' && palabras.includes('correa')) {
        estilo = ['correa'];
    }
    if (estilo.length) {
        icono.classList.add(...estilo);
        icono.replaceChildren();
    }
    return producto;
}

function ordenarTabla() {
    const filas = Array.from(tbody.rows);
    const ordenadas = [...filas].sort((a, b) =>
        Number(b.classList.contains('is-selected')) - Number(a.classList.contains('is-selected'))
        || Number(b.dataset.unidades) - Number(a.dataset.unidades)
    );
    if (filas.every((fila, indice) => fila === ordenadas[indice])) return;

    const foco = document.activeElement;
    const recuperarFoco = tbody.contains(foco);
    tbody.append(...ordenadas);
    if (recuperarFoco) foco.focus({preventScroll: true});
}

function actualizarBarra(filas) {
    const sim = esSimulacion();
    badgeSimulacion.hidden = !sim;
    controlesSimulacion.hidden = !sim;
    const invalida = coberturaInvalida();
    inputCobertura.setAttribute('aria-invalid', String(invalida));
    unidadCobertura.hidden = inputCobertura.value === '';
    unidadCobertura.textContent = inputCobertura.valueAsNumber === 1 ? 'mes' : 'meses';
    restarCobertura.disabled = coberturaVisible() <= 1;
    sumarCobertura.disabled = coberturaVisible() >= Number(inputCobertura.max);
    ayudaSimulacion.textContent = invalida
        ? 'Ingresa un número de meses válido y mayor que cero.'
        : 'La simulación no cambia el inventario. Vuelve a los valores oficiales para crear un pedido.';

    let totalProductos = 0;
    let totalUnidades = 0;
    for (const fila of filas) {
        if (seleccionados.has(fila.codigo)) {
            totalProductos += 1;
            totalUnidades += fila.unidades_para_pedir;
        }
    }

    seleccionCantidad.textContent = formato(totalProductos);
    const seleccion = totalProductos === 1 ? 'producto seleccionado' : 'productos seleccionados';
    const unidad = totalUnidades === 1 ? 'unidad' : 'unidades';
    seleccionDetalle.textContent = `${seleccion} · ${formato(totalUnidades)} ${unidad} en total`;
    btnLimpiar.disabled = totalProductos === 0 || enviando;

    const deshabilitarCrear = sim || totalProductos === 0 || enviando;
    btnCrearTop.disabled = deshabilitarCrear;
    btnCrearBottom.disabled = deshabilitarCrear;
    textoCrearPedido.textContent = totalProductos > 0 ? `Crear pedido (${totalProductos})` : 'Crear pedido';

    checkTodos.checked = filas.length > 0 && filas.every((f) => seleccionados.has(f.codigo));
    checkTodos.indeterminate = totalProductos > 0 && totalProductos < filas.length;
}

function renderizar() {
    const filas = filasActuales();
    const codigosVisibles = new Set(filas.map((f) => f.codigo));
    for (const codigo of [...seleccionados]) {
        if (!codigosVisibles.has(codigo)) {
            seleccionados.delete(codigo);
        }
    }

    metricProductos.textContent = formato(filas.length);
    metricUnidades.textContent = formato(filas.reduce((acc, f) => acc + f.unidades_para_pedir, 0));
    metricSinCamino.textContent = formato(filas.filter((f) => f.unidades_pendientes === 0).length);

    tbody.innerHTML = '';
    vacio.hidden = filas.length > 0;

    for (const fila of filas) {
        const marcada = seleccionados.has(fila.codigo);
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.checked = marcada;
        checkbox.value = fila.codigo;
        checkbox.setAttribute('aria-label', `Seleccionar ${fila.nombre}`);

        const tr = el(
            'tr',
            marcada ? 'is-selected' : '',
            el('td', '', checkbox),
            el('td', '', visualProducto(fila)),
            el('td', 'num', formato(fila.stock_fisico)),
            el('td', 'num', fila.unidades_pendientes > 0 ? `+${formato(fila.unidades_pendientes)}` : '—'),
            el('td', 'num', formato(fila.stock_proyectado)),
            el('td', 'num', formato(fila.promedio_mensual_ventas)),
            el('td', 'num', formato(fila.stock_objetivo)),
            el('td', '', el('span', 'pedir-pill', `${formato(fila.unidades_para_pedir)} `, el('small', '', 'uds'))),
        );
        tr.dataset.unidades = fila.unidades_para_pedir;

        checkbox.addEventListener('change', () => {
            if (checkbox.checked) {
                seleccionados.add(fila.codigo);
            } else {
                seleccionados.delete(fila.codigo);
            }
            tr.classList.toggle('is-selected', checkbox.checked);
            ordenarTabla();
            actualizarBarra(filas);
        });

        tbody.append(tr);
    }

    ordenarTabla();
    actualizarBarra(filas);
}

async function enviarPedido() {
    if (enviando || esSimulacion()) return;
    const items = oficiales
        .filter((f) => seleccionados.has(f.codigo))
        .map((f) => ({ codigo_producto: f.codigo, cantidad: f.unidades_para_pedir }));

    if (items.length === 0) return;

    enviando = true;
    ocultarMensaje();
    actualizarBarra(filasActuales());

    try {
        const cuerpo = await guardar('/api/reposicion/pedidos', {items});
        const numeros = (cuerpo.pedidos || []).map((p) => `PED-${String(p.numero).padStart(4, '0')}`).join(', ');
        mostrarMensaje(`Pedidos creados correctamente: ${numeros}. Actualizando vista...`, false);
        setTimeout(() => location.reload(), 600);
    } catch (error) {
        mostrarMensaje(error instanceof TypeError ? 'Error de conexión con el servidor local.' : error.message, true);
        enviando = false;
        actualizarBarra(filasActuales());
    }
}

inputCobertura.addEventListener('input', renderizar);
document.querySelectorAll('[data-paso-cobertura]').forEach(boton => {
    boton.addEventListener('click', () => {
        const siguiente = coberturaVisible() + Number(boton.dataset.pasoCobertura);
        if (siguiente <= 0 || siguiente > Number(inputCobertura.max)) return;
        inputCobertura.value = String(siguiente);
        renderizar();
    });
});
checkEnCamino.addEventListener('change', renderizar);
btnVolverOficial.addEventListener('click', () => {
    inputCobertura.value = '';
    checkEnCamino.checked = true;
    renderizar();
    inputCobertura.focus();
});

checkTodos.addEventListener('change', () => {
    const filas = filasActuales();
    if (checkTodos.checked) {
        filas.forEach((f) => seleccionados.add(f.codigo));
    } else {
        seleccionados.clear();
    }
    renderizar();
});

btnLimpiar.addEventListener('click', () => {
    seleccionados.clear();
    ocultarMensaje();
    renderizar();
});

btnCrearTop.addEventListener('click', enviarPedido);
btnCrearBottom.addEventListener('click', enviarPedido);

renderizar();
