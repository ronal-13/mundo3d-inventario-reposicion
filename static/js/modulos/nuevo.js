import {datos, erroresFormulario, guardar, iconoProducto, urlCon} from '../base.js';

const form = document.querySelector('#alta');
const errores = document.querySelector('#errores-alta');
const exito = document.querySelector('#alta-exito');
const conocidos = new Set(datos.codigos);
const botones = document.querySelectorAll('#alta button, [form="alta"]');

function vistaPrevia() {
    const {codigo, nombre, categoria} = form.elements;
    document.querySelector('#vista-nombre').textContent = nombre.value.trim() || 'Sin nombre todavía';
    document.querySelector('#vista-codigo').textContent =
        (codigo.value.trim() || 'Código') + ' · ' + (categoria.value || 'Categoría');
    const icono = iconoProducto(categoria.value);
    icono.id = 'vista-icono';
    document.querySelector('#vista-icono').replaceWith(icono);
}

function mostrarErrores(detalles, general) {
    erroresFormulario(form, detalles);
    const mensajes = Object.values(detalles);
    errores.hidden = !general && !mensajes.length;
    errores.textContent = general || (mensajes.length ? 'Revisa antes de guardar. ' + mensajes.join(' ') : '');
}

form.addEventListener('input', vistaPrevia);
form.addEventListener('submit', async evento => {
    evento.preventDefault();
    exito.hidden = true;
    const valores = Object.fromEntries(new FormData(form));
    for (const k of ['codigo', 'nombre', 'categoria']) valores[k] = valores[k].trim();
    const campos = {};
    if (!valores.codigo) campos.codigo = 'El código es obligatorio.';
    else if (conocidos.has(valores.codigo)) campos.codigo = 'Ya existe un producto con ese código.';
    if (!valores.nombre) campos.nombre = 'El nombre es obligatorio.';
    if (!valores.categoria) campos.categoria = 'Selecciona una categoría.';
    const stock = Number(valores.stock_inicial);
    const cobertura = Number(valores.meses_cobertura);
    if (!valores.stock_inicial || !Number.isSafeInteger(stock) || stock < 0) campos.stock_inicial = 'Ingresa un entero mayor o igual a cero.';
    if (!Number.isFinite(cobertura) || cobertura <= 0) campos.meses_cobertura = 'Ingresa una cobertura mayor que cero.';
    mostrarErrores(campos);
    if (Object.keys(campos).length) {
        form.elements.namedItem(Object.keys(campos)[0]).focus();
        return;
    }

    botones.forEach(b => { b.disabled = true; });
    try {
        const resultado = await guardar('/api/productos', {...valores, stock_inicial: stock, meses_cobertura: cobertura});
        if (evento.submitter?.value !== 'seguir') {
            location.assign(urlCon('/productos', {detalle: resultado.codigo}));
            return;
        }
        conocidos.add(resultado.codigo);
        form.reset();
        vistaPrevia();
        exito.textContent = 'Producto guardado: ' + resultado.codigo + '.';
        exito.hidden = false;
        form.elements.codigo.focus();
    } catch (error) {
        mostrarErrores(error.campo ? {[error.campo]: error.message} : {}, error.campo ? '' : error.message);
        if (error.campo) form.elements.namedItem(error.campo)?.focus();
    } finally {
        botones.forEach(b => { b.disabled = false; });
    }
});
