'use strict';

const byId = id => document.getElementById(id);
const collections = ['clientes', 'pedidos'];
const data = { clientes: [], pedidos: [] };
const available = { clientes: false, pedidos: false };
const selected = { clientes: null, pedidos: null };
const editor = byId('editor');
const form = byId('entry');
const search = byId('search');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const stage = document.querySelector('.stage');
let view = 'clientes';
let saving = false;

function message(text, error = false) {
  byId('feedback').textContent = text;
  byId('feedback').dataset.error = error;
}

async function request(resource, payload) {
  const options = { signal: AbortSignal.timeout(10000) };
  if (payload) {
    options.method = 'POST';
    options.headers = { 'Content-Type': 'application/json' };
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(`/api/v1/${resource}`, options);
  if (!response.ok) {
    const errors = {
      409: 'Ese correo ya está registrado. Busca al cliente o usa otro correo.',
      422: resource === 'clientes' ? 'Revisa el nombre y el formato del correo.' : 'Revisa el valor y la descripción. Si el cliente ya no existe, actualiza la lista.',
      429: 'Se alcanzó el límite de consultas. Espera un momento antes de reintentar.',
      503: 'El servicio no está disponible. Intenta de nuevo en unos instantes.',
    };
    throw new Error(errors[response.status] || 'No se pudo confirmar la operación. Actualiza antes de repetirla.');
  }
  const result = await response.json();
  if (payload ? !Number.isSafeInteger(result?.id) : !Array.isArray(result)) {
    throw new Error('Respuesta inesperada. Actualiza antes de repetir la operación.');
  }
  return result;
}

function node(tag, text, className = '') {
  const item = document.createElement(tag);
  item.className = className;
  item.textContent = text;
  return item;
}

const number = new Intl.NumberFormat('es-CO', { maximumSignificantDigits: 17 });
function customerName(id) {
  return data.clientes.find(item => item.id === id)?.nombre ?? `Cliente #${id}`;
}

function row(resource, item, current = false) {
  const isClient = resource === 'clientes';
  const button = node('button', '', 'row');
  button.type = 'button';
  if (current) button.setAttribute('aria-current', 'true');
  const label = node('span', '');
  label.append(node('strong', isClient ? item.nombre : item.descripcion),
    node('small', isClient ? item.email : `${customerName(item.cliente_id)} · Valor: ${number.format(item.valor)}`));
  button.append(node('span', `#${item.id}`, 'number'), label);
  button.onclick = () => {
    show(resource, item.id);
    byId('detail-title').focus({ preventScroll: true });
    byId('detail').scrollIntoView({ block: 'nearest', behavior: reduced.matches ? 'instant' : 'smooth' });
  };
  return button;
}

function reveal(element, from) {
  if (reduced.matches) return;
  element.animate({ opacity: [0.35, 1], transform: [from, 'none'] }, {
    duration: 180, easing: 'cubic-bezier(.2, .8, .2, 1)',
  });
}

function detail(item) {
  const isClient = view === 'clientes';
  const related = byId('related');
  related.replaceChildren();
  byId('detail').dataset.order = !isClient && !!item;
  const label = byId('parcel-id');
  const code = item ? `${isClient ? 'C' : 'P'} #${item.id}` : 'UNAD';
  if (code !== label.textContent) {
    label.textContent = code;
    reveal(label.parentElement, 'rotate(-4deg) scale(.9)');
    reveal(document.querySelector('.paper'), 'translateY(-8px)');
  }
  byId('kind').textContent = item ? `${isClient ? 'Cliente' : 'Pedido'} #${item.id}` : 'Ficha de registro';
  if (!item) {
    const empty = !data.clientes.length && available.clientes;
    byId('detail-title').textContent = !available[view] ? 'Sin conexión' : search.value.trim() ? 'Sin coincidencias' : empty ? 'Registra tu primer cliente' : 'Crea el primer pedido';
    byId('subtitle').textContent = !available[view] ? 'Pulsa Actualizar para volver a consultar el servicio.' : search.value.trim() ? 'Prueba con otro número o término.' : empty ? 'Con su nombre y correo podrás asociarle pedidos.' : 'Elige un cliente y registra la descripción y el valor.';
    return;
  }
  byId('detail-title').textContent = isClient ? item.nombre : item.descripcion;
  byId('subtitle').textContent = isClient ? item.email : `Valor: ${number.format(item.valor)}`;
  if (isClient) {
    const orders = data.pedidos.filter(order => order.cliente_id === item.id);
    related.append(node('p', !available.pedidos ? 'No se pudieron consultar los pedidos.' : orders.length ? `Pedidos de este cliente (${orders.length})` : 'Este cliente aún no tiene pedidos.'));
    for (const order of orders) related.append(row('pedidos', order));
  } else {
    const client = data.clientes.find(c => c.id === item.cliente_id);
    related.append(node('p', 'Cliente del pedido'));
    related.append(client ? row('clientes', client) : node('span', `No se pudo consultar al cliente #${item.cliente_id}.`));
  }
  const back = node('button', 'Volver a la lista', 'outline-button');
  back.onclick = () => search.focus();
  related.append(back);
}

function render() {
  const isClient = view === 'clientes';
  for (const name of collections) {
    byId(name).setAttribute('aria-pressed', String(view === name));
    byId(name).querySelector('span').textContent = available[name] ? data[name].length : '—';
  }
  byId('search-label').textContent = `Buscar ${view}`;
  search.placeholder = isClient ? 'Nombre, correo o número' : 'Descripción, cliente o número';
  const term = search.value.trim().toLowerCase();
  const records = data[view].filter(item => {
    const fields = isClient ? [item.nombre, item.email] : [item.descripcion, customerName(item.cliente_id)];
    return fields.some(text => text.toLowerCase().includes(term)) || String(item.id) === term.replace(/^#/, '');
  });
  const item = records.find(item => item.id === selected[view]) || records[0];
  selected[view] = item?.id;
  byId('summary').textContent = !available[view] ? `No hay conexión con ${view}. Pulsa Actualizar.` : term ? `${records.length} de ${data[view].length} registros` : records.length ? 'Selecciona un registro para ver su ficha.' : `Todavía no hay ${view}.`;
  byId('records').replaceChildren(...records.map(record => {
    const li = node('li', '');
    li.append(row(view, record, item === record));
    return li;
  }));
  const canOrder = available.clientes && available.pedidos && data.clientes.length > 0;
  byId('create-client').disabled = !available.clientes;
  byId('create-order').disabled = !canOrder;
  byId('create-client').className = canOrder ? 'outline-button' : 'primary';
  byId('create-order').className = canOrder ? 'primary' : 'outline-button';
  detail(item);
}

function show(resource, id) {
  const switching = view !== resource;
  if (switching || id) search.value = '';
  view = resource;
  if (id) selected[view] = id;
  render();
  if (switching) reveal(byId('records'), view === 'clientes' ? 'translateX(-8px)' : 'translateX(8px)');
}

async function load() {
  message('Consultando clientes y pedidos…');
  for (const id of ['reload', 'create-client', 'create-order', 'search', ...collections]) byId(id).disabled = true;
  byId('records').inert = byId('related').inert = true;
  const results = await Promise.allSettled(collections.map(name => request(name)));
  results.forEach((result, index) => {
    const name = collections[index];
    const ok = result.status === 'fulfilled';
    available[name] = ok;
    data[name] = ok ? result.value.reverse() : [];
    const status = byId(`${name}-state`);
    status.dataset.ok = ok;
    status.textContent = `${name === 'clientes' ? 'Clientes' : 'Pedidos'}: ${ok ? 'en línea' : 'sin conexión'}`;
  });
  const failed = collections.filter(name => !available[name]);
  if (failed.length) message(`No se pudo consultar: ${failed.join(', ')}. Pulsa Actualizar para reintentar.`, true);
  else message('');
  for (const id of ['reload', 'search', ...collections]) byId(id).disabled = false;
  byId('records').inert = byId('related').inert = false;
  render();
}

function openForm(order) {
  form.reset();
  byId('form-error').textContent = '';
  byId('form-title').textContent = byId('save').textContent = order ? 'Crear pedido' : 'Registrar cliente';
  byId('client-fields').disabled = byId('client-fields').hidden = order;
  byId('order-fields').disabled = byId('order-fields').hidden = !order;
  if (order) {
    const id = view === 'clientes' ? selected.clientes : data.pedidos.find(p => p.id === selected.pedidos)?.cliente_id;
    byId('client').replaceChildren(new Option('Selecciona un cliente', ''), ...data.clientes.map(c => new Option(`${c.nombre} (#${c.id})`, c.id)));
    byId('client').value = id ?? '';
  }
  editor.showModal();
  byId(order ? 'client' : 'name').focus();
}

form.onsubmit = async event => {
  event.preventDefault();
  if (saving) return;
  const order = !byId('order-fields').disabled;
  const resource = order ? 'pedidos' : 'clientes';
  const payload = Object.fromEntries(new FormData(form));
  if (order) {
    payload.cliente_id = Number(payload.cliente_id);
    payload.descripcion = payload.descripcion.trim();
    payload.valor = Number(payload.valor);
    if (!Number.isFinite(payload.valor) || payload.valor <= 0) {
      byId('form-error').textContent = 'Introduce un valor mayor que cero.';
      byId('value').focus();
      return;
    }
  } else {
    payload.nombre = payload.nombre.trim();
  }
  saving = true;
  byId('form-error').textContent = '';
  byId('save').textContent = order ? 'Guardando pedido…' : 'Guardando cliente…';
  byId('save').disabled = byId('cancel').disabled = true;
  const fields = byId(order ? 'order-fields' : 'client-fields');
  fields.disabled = true;
  try {
    const item = await request(resource, payload);
    data[resource].unshift(item);
    editor.close();
    show(resource, item.id);
    byId('records').scrollTop = 0;
    message(order ? `Pedido #${item.id} creado para ${customerName(item.cliente_id)}.` : `Cliente #${item.id} registrado. Ya puedes crear un pedido.`);
    byId('detail-title').focus();
  } catch (error) {
    byId('form-error').textContent = error.name === 'Error' ? error.message : 'No se pudo confirmar el registro. Actualiza la lista antes de repetirlo.';
  } finally {
    fields.disabled = byId('save').disabled = byId('cancel').disabled = saving = false;
    byId('save').textContent = byId('form-title').textContent;
    if (editor.open) byId(order ? 'client' : 'email').focus();
  }
};
editor.oncancel = event => { if (saving) event.preventDefault(); };
byId('cancel').onclick = () => editor.close();
byId('create-client').onclick = () => openForm(false);
byId('create-order').onclick = () => openForm(true);
for (const name of collections) byId(name).onclick = () => show(name);
search.oninput = render;
byId('reload').onclick = load;

// Medir el fondo fijo evita que el propio giro de la caja desplace el punto de referencia.
let frame;
stage.onpointermove = ({ pointerType, clientX, clientY }) => {
  if (pointerType !== 'mouse' || reduced.matches) return;
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(() => {
    const { left, top, width, height } = stage.getBoundingClientRect();
    stage.style.setProperty('--pointer-x', 2 * (clientX - left) / width - 1);
    stage.style.setProperty('--pointer-y', 2 * (clientY - top) / height - 1);
  });
};
function centerParcel() {
  cancelAnimationFrame(frame);
  stage.style.removeProperty('--pointer-x');
  stage.style.removeProperty('--pointer-y');
}
stage.onpointerleave = stage.onpointercancel = reduced.onchange = centerParcel;
window.addEventListener('blur', centerParcel);
// Color y commit en servicio, para comprobar la conmutación blue-green desde la interfaz.
fetch('/_version', { cache: 'no-store' })
  .then((r) => (r.ok ? r.text() : ''))
  .then((texto) => {
    const [color, sha] = texto.trim().split(' ');
    if (color && sha) document.getElementById('version').textContent = ` · versión ${color} ${sha.slice(0, 7)}`;
  })
  .catch(() => {});
load();
