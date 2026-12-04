import {erroresFormulario, guardar, urlCon} from '../base.js';
import './pendientes-recepcion.js';

const abrir = document.querySelector('#abrir-anotar-pedido');
const dialogo = document.querySelector('#anotar-pedido');
const formulario = document.querySelector('#form-anotar-pedido');
let guardando = false;

abrir.addEventListener('click', () => dialogo.showModal());
dialogo.querySelectorAll('[data-cerrar-alta]').forEach(boton => {
    boton.addEventListener('click', () => { if (!guardando) dialogo.close(); });
});
dialogo.addEventListener('cancel', evento => {
    if (guardando) evento.preventDefault();
});
dialogo.addEventListener('close', () => {
    if (formulario) {
        formulario.reset();
        erroresFormulario(formulario, {});
        document.querySelector('#error-alta-pedido').hidden = true;
    }
    abrir.focus();
});

if (formulario) {
    const enviar = formulario.querySelector('button[type="submit"]');
    const errorGeneral = document.querySelector('#error-alta-pedido');

    formulario.addEventListener('submit', async evento => {
        evento.preventDefault();
        if (guardando) return;

        const {codigo_producto, cantidad, proveedor, llegada} = formulario.elements;
        const unidades = Number(cantidad.value);
        const errores = {};
        errorGeneral.hidden = true;

        if (!codigo_producto.value) errores.codigo_producto = 'Selecciona un producto.';
        if (!/^\d+$/.test(cantidad.value) || !Number.isSafeInteger(unidades) || unidades < 1) {
            errores.cantidad = 'Ingresa un número entero mayor que cero.';
        }
        if (llegada.validity.badInput) errores.llegada = 'Ingresa una fecha válida.';
        erroresFormulario(formulario, errores);

        const primerError = Object.keys(errores)[0];
        if (primerError) {
            formulario.elements.namedItem(primerError).focus();
            return;
        }

        guardando = true;
        enviar.disabled = true;
        try {
            const resultado = await guardar('/api/pedidos', {
                codigo_producto: codigo_producto.value,
                cantidad: unidades,
                proveedor: proveedor.value.trim(),
                llegada: llegada.value || null,
            });
            location.assign(urlCon('/pendientes', {anotado: resultado.numero}));
        } catch (error) {
            const campo = error.campo && formulario.elements.namedItem(error.campo);
            if (campo) {
                erroresFormulario(formulario, {[error.campo]: error.message});
                campo.focus();
            } else {
                errorGeneral.textContent = error.message;
                errorGeneral.hidden = false;
            }
            guardando = false;
            enviar.disabled = false;
        }
    });
}

window.addEventListener('pedido:recibido', evento => {
    evento.preventDefault();
    const destino = new URL(location.href);
    destino.searchParams.delete('anotado');
    destino.searchParams.set('recibido', evento.detail.pedido.numero);
    location.replace(destino);
});
