import { datos, el, formato, productoVisual } from '../base.js';

const oficiales = Array.isArray(datos.productos) ? datos.productos : [];
const seleccionados = new Set();

const inputCobertura = document.querySelector('#cobertura-global');
const checkEnCamino = document.querySelector('#contar-en-camino');
const badgeSimulacion = document.querySelector('#etiqueta-simulacion');
const metricProductos = document.querySelector('#metric-productos');
const metricUnidades = document.querySelector('#metric-unidades');
const metricSinCamino = document.querySelector('#metric-sin-camino');
const tbody = document.querySelector('#filas-reposicion');
const vacio = document.querySelector('#sin-reposicion');
const checkTodos = document.querySelector('#seleccionar-todos');
const resumenSeleccion = document.querySelector('#resumen-seleccion');
const btnLimpiar = document.querySelector('#limpiar-seleccion');
const btnCrearTop = document.querySelector('#crear-pedido-top');
const btnCrearBottom = document.querySelector('#crear-pedido-bottom');
const mensaje = document.querySelector('#mensaje-reposicion');

let enviando = false;

function esSimulacion() {
    const cobertura = Number(inputCobertura.value || 2);
    return cobertura !== 2 || !checkEnCamino.checked;
}

function filasActuales() {
    if (!esSimulacion()) {
        return oficiales;
    }
    const cobertura = Math.max(1, Math.floor(Number(inputCobertura.value) || 2));
    const contarCamino = checkEnCamino.checked;
    return oficiales
        .map((p) => {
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

function actualizarBarra(filas) {
    const sim = esSimulacion();
    badgeSimulacion.hidden = !sim;

    let totalProductos = 0;
    let totalUnidades = 0;
    for (const fila of filas) {
        if (seleccionados.has(fila.codigo)) {
            totalProductos += 1;
            totalUnidades += fila.unidades_para_pedir;
        }
    }

    resumenSeleccion.textContent = `${totalProductos} productos y ${formato(totalUnidades)} unidades`;
    btnLimpiar.disabled = totalProductos === 0 || enviando;

    const deshabilitarCrear = sim || totalProductos === 0 || enviando;
    btnCrearTop.disabled = deshabilitarCrear;
    btnCrearBottom.disabled = deshabilitarCrear;
    btnCrearTop.textContent = totalProductos > 0 ? `Crear pedido (${totalProductos})` : 'Crear pedido';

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
            el('td', '', productoVisual(fila)),
            el('td', 'num', formato(fila.stock_fisico)),
            el('td', 'num', fila.unidades_pendientes > 0 ? `+${formato(fila.unidades_pendientes)}` : '—'),
            el('td', 'num', formato(fila.stock_proyectado)),
            el('td', 'num', formato(fila.promedio_mensual_ventas)),
            el('td', 'num', formato(fila.stock_objetivo)),
            el('td', 'num', el('span', 'pedir-pill', `${formato(fila.unidades_para_pedir)} uds`)),
        );

        checkbox.addEventListener('change', () => {
            if (checkbox.checked) {
                seleccionados.add(fila.codigo);
            } else {
                seleccionados.delete(fila.codigo);
            }
            tr.classList.toggle('is-selected', checkbox.checked);
            actualizarBarra(filas);
        });

        tbody.append(tr);
    }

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
        const respuesta = await fetch('/api/reposicion/pedidos', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ items }),
        });
        const cuerpo = await respuesta.json();
        if (!respuesta.ok) {
            mostrarMensaje(cuerpo.error || 'No se pudo crear el pedido.', true);
            enviando = false;
            actualizarBarra(filasActuales());
            return;
        }
        const numeros = (cuerpo.pedidos || []).map((p) => `PED-${String(p.numero).padStart(4, '0')}`).join(', ');
        mostrarMensaje(`Pedidos creados correctamente: ${numeros}. Actualizando vista...`, false);
        setTimeout(() => location.reload(), 600);
    } catch {
        mostrarMensaje('Error de conexión con el servidor local.', true);
        enviando = false;
        actualizarBarra(filasActuales());
    }
}

inputCobertura.addEventListener('input', renderizar);
checkEnCamino.addEventListener('change', renderizar);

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