import {datos, erroresFormulario, formato, guardar, productoVisual} from '../base.js';

const modal = document.querySelector('#modal-recepcion');
const form = document.querySelector('#form-recepcion');
const entradaCantidad = document.querySelector('#cantidad-recepcion');
const botonConfirmar = document.querySelector('#confirmar-recepcion-btn');
const errorGeneral = document.querySelector('#error-general-recepcion');

let pedidoActual = null;
let productoActual = null;
let callbackConfirmacion = null;
let disparadorActual = null;
let guardando = false;

function esVisible(elemento) {
    if (!elemento || elemento.hidden) return false;
    if (elemento.closest('[hidden]')) return false;
    const estilo = getComputedStyle(elemento);
    if (estilo.display === 'none' || estilo.visibility === 'hidden') return false;
    return elemento.getClientRects().length > 0;
}

function elementosEnfocables() {
    if (!modal) return [];
    const selectores = [
        'button:not([disabled])',
        '[href]',
        'input:not([disabled]):not([type="hidden"])',
        'select:not([disabled])',
        'textarea:not([disabled])',
        '[tabindex]:not([tabindex="-1"])',
    ].join(',');
    return Array.from(modal.querySelectorAll(selectores)).filter(esVisible);
}

function devolverFocoADisparador() {
    const objetivo = disparadorActual;
    disparadorActual = null;
    if (objetivo && objetivo.isConnected && typeof objetivo.focus === 'function') {
        requestAnimationFrame(() => objetivo.focus());
    }
}

function codigoPedido(numero) {
    return 'PED-' + String(numero).padStart(4, '0');
}

function buscarProducto(codigo) {
    return (datos.productos || []).find(p => p.codigo === codigo) || null;
}

function buscarPedido(numero) {
    return (datos.pedidos || []).find(p => p.numero === Number(numero)) || null;
}

function leerCantidadEntera() {
    const valorTexto = entradaCantidad.value.trim();
    if (!valorTexto || /[.,eE]/.test(valorTexto)) {
        return {valida: false, unidades: Number.NaN};
    }
    const unidades = Number(valorTexto);
    return {
        valida: Number.isSafeInteger(unidades) && unidades > 0,
        unidades,
    };
}

function actualizarVistaPrevia() {
    if (!pedidoActual || !form) return {};

    const pendiente = pedidoActual.cantidad_pendiente;
    const stockFisico = productoActual ? productoActual.stock_fisico : (pedidoActual.stock_fisico ?? 0);
    const totalEnCamino = productoActual
        ? productoActual.unidades_pendientes
        : (datos.pedidos || [])
            .filter(p => p.codigo_producto === pedidoActual.codigo_producto)
            .reduce((acc, p) => acc + p.cantidad_pendiente, 0);
    const proyectado = stockFisico + totalEnCamino;

    const {valida, unidades} = leerCantidadEntera();
    const campos = {};

    if (pendiente <= 0) {
        campos.cantidad_recibida = 'El pedido ya fue recibido completamente.';
    } else if (entradaCantidad.value !== '' && !valida) {
        campos.cantidad_recibida = 'Ingresa una cantidad entera mayor que cero.';
    } else if (valida && unidades > pendiente) {
        campos.cantidad_recibida = `La cantidad supera las ${formato(pendiente)} unidades pendientes.`;
    }

    const aplicable = valida && unidades <= pendiente && pendiente > 0;
    const nuevoFisico = aplicable ? stockFisico + unidades : stockFisico;
    const nuevoPendiente = aplicable ? pendiente - unidades : pendiente;

    document.querySelector('#previa-fisico').textContent = `${formato(stockFisico)} → ${formato(nuevoFisico)} uds`;
    document.querySelector('#previa-pendiente').textContent = `${formato(pendiente)} → ${formato(nuevoPendiente)} uds`;
    document.querySelector('#previa-proyectado').textContent = `${formato(proyectado)} uds`;
    const estadoPrevisto = document.querySelector('#previa-estado-pedido');
    estadoPrevisto.textContent = aplicable
        ? (nuevoPendiente === 0 ? 'Se marcará como recibido' : 'Seguirá pendiente')
        : pedidoActual.estado;

    erroresFormulario(form, campos);
    botonConfirmar.disabled = guardando || !aplicable;
    return campos;
}

export async function abrirModalRecepcion(pedidoONumero, alConfirmar = null, disparador = null) {
    if (!modal || !form) return;

    const activoPrevio = document.activeElement;
    disparadorActual = disparador || (activoPrevio && !modal.contains(activoPrevio) ? activoPrevio : null);

    let pedido = typeof pedidoONumero === 'object' && pedidoONumero !== null
        ? pedidoONumero
        : buscarPedido(pedidoONumero);

    if (!pedido) {
        const respuesta = await fetch('/api/pedidos', {headers: {Accept: 'application/json'}});
        if (respuesta.ok) {
            const fresco = await respuesta.json();
            datos.pedidos = fresco.pedidos;
            datos.productos = fresco.productos;
            pedido = buscarPedido(pedidoONumero);
        }
    }
    if (!pedido) {
        devolverFocoADisparador();
        return;
    }

    pedidoActual = pedido;
    productoActual = buscarProducto(pedido.codigo_producto);
    callbackConfirmacion = alConfirmar;
    guardando = false;

    const detalleProveedor = pedido.proveedor ? ` · ${pedido.proveedor}` : '';
    document.querySelector('#subtitulo-modal-recepcion').textContent = `${codigoPedido(pedido.numero)}${detalleProveedor}`;

    const fichaProducto = productoActual || {
        codigo: pedido.codigo_producto,
        nombre: pedido.nombre || pedido.codigo_producto,
        categoria: pedido.categoria || 'Accesorios',
    };
    document.querySelector('#recepcion-producto').replaceChildren(productoVisual(fichaProducto));

    document.querySelector('#recepcion-solicitadas').textContent = `${formato(pedido.cantidad_total)} uds`;
    document.querySelector('#recepcion-recibidas').textContent = `${formato(pedido.cantidad_recibida)} uds`;
    document.querySelector('#recepcion-faltantes').textContent = `${formato(pedido.cantidad_pendiente)} uds`;

    errorGeneral.hidden = true;
    errorGeneral.textContent = '';
    entradaCantidad.max = String(Math.max(1, pedido.cantidad_pendiente));
    entradaCantidad.value = pedido.cantidad_pendiente > 0 ? String(pedido.cantidad_pendiente) : '1';
    erroresFormulario(form, {});
    actualizarVistaPrevia();

    modal.hidden = false;
    entradaCantidad.focus();
    entradaCantidad.select();
}

export function cerrarModalRecepcion() {
    if (!modal || guardando) return;
    modal.hidden = true;
    pedidoActual = null;
    productoActual = null;
    if (form) erroresFormulario(form, {});
    if (errorGeneral) errorGeneral.hidden = true;
    devolverFocoADisparador();
}

if (modal && form) {
    document.querySelector('#cerrar-modal-recepcion').addEventListener('click', cerrarModalRecepcion);
    document.querySelector('#cancelar-recepcion').addEventListener('click', cerrarModalRecepcion);

    modal.addEventListener('click', evento => {
        if (evento.target === modal) cerrarModalRecepcion();
    });

    document.addEventListener('keydown', evento => {
        if (modal.hidden) return;

        if (evento.key === 'Escape') {
            evento.preventDefault();
            cerrarModalRecepcion();
            return;
        }

        if (evento.key === 'Tab') {
            const focables = elementosEnfocables();
            if (focables.length === 0) return;

            const primero = focables[0];
            const ultimo = focables[focables.length - 1];

            if (!modal.contains(document.activeElement)) {
                evento.preventDefault();
                (evento.shiftKey ? ultimo : primero).focus();
                return;
            }

            if (evento.shiftKey && document.activeElement === primero) {
                evento.preventDefault();
                ultimo.focus();
            } else if (!evento.shiftKey && document.activeElement === ultimo) {
                evento.preventDefault();
                primero.focus();
            }
        }
    });

    document.querySelector('#usar-pendiente').addEventListener('click', () => {
        if (!pedidoActual) return;
        entradaCantidad.value = String(pedidoActual.cantidad_pendiente);
        actualizarVistaPrevia();
        entradaCantidad.focus();
    });

    form.querySelectorAll('[data-paso]').forEach(botonPaso => {
        botonPaso.addEventListener('click', () => {
            if (!pedidoActual) return;
            const actual = Number(entradaCantidad.value) || 0;
            const siguiente = actual + Number(botonPaso.dataset.paso);
            const tope = Math.max(1, pedidoActual.cantidad_pendiente);
            entradaCantidad.value = String(Math.min(tope, Math.max(1, siguiente)));
            actualizarVistaPrevia();
        });
    });

    entradaCantidad.addEventListener('input', () => {
        errorGeneral.hidden = true;
        actualizarVistaPrevia();
    });

    form.addEventListener('submit', async evento => {
        evento.preventDefault();
        if (guardando || !pedidoActual) return;

        errorGeneral.hidden = true;
        const {valida, unidades} = leerCantidadEntera();
        const campos = actualizarVistaPrevia();
        if (!valida) {
            campos.cantidad_recibida = 'Ingresa una cantidad entera mayor que cero.';
        }
        if (Object.keys(campos).length) {
            erroresFormulario(form, campos);
            entradaCantidad.focus();
            return;
        }

        guardando = true;
        botonConfirmar.disabled = true;

        try {
            const resultado = await guardar(`/api/pedidos/${pedidoActual.numero}/recepciones`, {
                cantidad_recibida: unidades,
            });

            Object.assign(pedidoActual, resultado.pedido);
            if (productoActual) {
                productoActual.stock_fisico = resultado.stock_fisico;
                productoActual.unidades_pendientes = Math.max(0, productoActual.unidades_pendientes - unidades);
            }

            guardando = false;
            cerrarModalRecepcion();

            if (typeof callbackConfirmacion === 'function') {
                await callbackConfirmacion(resultado);
                return;
            }

            const aviso = new CustomEvent('pedido:recibido', {detail: resultado, cancelable: true});
            window.dispatchEvent(aviso);
            if (!aviso.defaultPrevented) {
                location.reload();
            }
        } catch (error) {
            guardando = false;
            actualizarVistaPrevia();
            if (error.campo === 'cantidad_recibida') {
                erroresFormulario(form, {cantidad_recibida: error.message});
            } else {
                errorGeneral.textContent = error.message;
                errorGeneral.hidden = false;
            }
            entradaCantidad.focus();
        }
    });

    document.addEventListener('click', evento => {
        const disparador = evento.target.closest('[data-recibir], [data-recibir-pedido]');
        if (!disparador) return;
        const numero = disparador.dataset.recibir || disparador.dataset.recibirPedido;
        if (numero) abrirModalRecepcion(Number(numero), null, disparador);
    });
}
