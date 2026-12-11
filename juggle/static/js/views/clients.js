import { api, ApiError } from '../api.js';
import {
  centsToInput, formValues, formatMoney, html, navigate, parseMoneyToCents, render,
  showFormErrors, toast,
} from '../util.js';

const CURRENCIES = ['BRL', 'USD', 'EUR', 'CAD', 'GBP'];

export async function showList(root, params, query) {
  const showArchived = query.get('archived') === '1';
  const clients = await api.get(`/clients${showArchived ? '?archived=1' : ''}`);

  const body = clients.length
    ? html`<div class="table-wrap"><table>
        <thead><tr>
          <th>Name</th><th>Email</th><th class="num">Default rate</th><th class="num">Terms</th><th class="num">Projects</th><th></th>
        </tr></thead>
        <tbody>${clients.map((c) => html`
          <tr>
            <td><a href="#/clients/${c.id}">${c.name}</a> ${c.archived ? html`<span class="badge">Archived</span>` : ''}</td>
            <td>${c.email || html`<span class="muted">—</span>`}</td>
            <td class="num">${formatMoney(c.default_rate_cents, c.currency)}/h</td>
            <td class="num">${c.payment_terms_days} days</td>
            <td class="num"><a href="#/projects?client_id=${c.id}">${c.project_count}</a></td>
            <td class="num"><a class="btn small" href="#/clients/${c.id}">Edit</a></td>
          </tr>`)}
        </tbody></table></div>`
    : html`<div class="card empty">No clients yet. <a href="#/clients/new">Add your first client</a>.</div>`;

  render(root, html`
    <div class="page-header">
      <div><h1>Clients</h1><div class="subtitle">${clients.length} ${clients.length === 1 ? 'client' : 'clients'}</div></div>
      <div class="actions">
        <a class="btn" href="#/clients${showArchived ? '' : '?archived=1'}">${showArchived ? 'Hide archived' : 'Show archived'}</a>
        <a class="btn primary" href="#/clients/new">New client</a>
      </div>
    </div>
    ${body}
  `);
}

export async function showForm(root, params) {
  const isNew = !params.id;
  const client = isNew
    ? { name: '', email: '', phone: '', address: '', currency: 'BRL', default_rate_cents: 0, payment_terms_days: 30, notes: '', archived: false }
    : await api.get(`/clients/${params.id}`);

  render(root, html`
    <div class="page-header">
      <div><h1>${isNew ? 'New client' : client.name}</h1></div>
      <div class="actions">
        ${isNew ? '' : html`
          <button class="btn" id="archive-btn">${client.archived ? 'Unarchive' : 'Archive'}</button>
          <button class="btn danger" id="delete-btn">Delete</button>`}
      </div>
    </div>
    <div class="card">
      <form class="form" id="client-form" novalidate>
        <div class="field"><label for="name">Name</label><input id="name" name="name" value="${client.name}" required></div>
        <div class="field"><label for="email">Email</label><input id="email" name="email" type="email" value="${client.email || ''}"></div>
        <div class="field"><label for="phone">Phone</label><input id="phone" name="phone" value="${client.phone || ''}"></div>
        <div class="field"><label for="currency">Currency</label>
          <select id="currency" name="currency">${CURRENCIES.map((c) => html`<option ${c === client.currency ? 'selected' : ''}>${c}</option>`)}</select>
        </div>
        <div class="field"><label for="rate">Default hourly rate</label><input id="rate" name="rate" inputmode="decimal" value="${centsToInput(client.default_rate_cents)}"><span class="hint">Used by projects without their own rate.</span></div>
        <div class="field"><label for="terms">Payment terms (days)</label><input id="terms" name="terms" type="number" min="0" max="365" value="${client.payment_terms_days}"></div>
        <div class="field full"><label for="address">Address</label><textarea id="address" name="address">${client.address || ''}</textarea></div>
        <div class="field full"><label for="notes">Notes</label><textarea id="notes" name="notes">${client.notes || ''}</textarea></div>
        <div class="form-actions">
          <a class="btn" href="#/clients">Cancel</a>
          <button class="btn primary" type="submit">${isNew ? 'Create client' : 'Save changes'}</button>
        </div>
      </form>
    </div>
  `);

  const form = root.querySelector('#client-form');
  const fieldMap = { default_rate_cents: 'rate', payment_terms_days: 'terms' };

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const values = formValues(form);
    const rate = parseMoneyToCents(values.rate);
    if (Number.isNaN(rate)) {
      showFormErrors(form, { rate: 'Enter an amount like 150.00.' });
      return;
    }
    const payload = {
      name: values.name,
      email: values.email || null,
      phone: values.phone || null,
      address: values.address || null,
      currency: values.currency,
      default_rate_cents: rate ?? 0,
      payment_terms_days: values.terms === '' ? 30 : Number(values.terms),
      notes: values.notes || null,
    };
    try {
      if (isNew) {
        await api.post('/clients', payload);
        toast('Client created.');
      } else {
        await api.put(`/clients/${params.id}`, payload);
        toast('Client saved.');
      }
      navigate('/clients');
    } catch (error) {
      if (error instanceof ApiError && error.status === 400) {
        showFormErrors(form, error.fields, fieldMap);
      } else {
        toast(error.message, 'error');
      }
    }
  });

  if (!isNew) {
    root.querySelector('#archive-btn').addEventListener('click', async () => {
      await api.put(`/clients/${params.id}`, { archived: !client.archived });
      toast(client.archived ? 'Client restored.' : 'Client archived.');
      navigate('/clients');
    });
    root.querySelector('#delete-btn').addEventListener('click', async () => {
      if (!window.confirm(`Delete ${client.name}? This cannot be undone.`)) return;
      try {
        await api.del(`/clients/${params.id}`);
        toast('Client deleted.');
        navigate('/clients');
      } catch (error) {
        toast(error.message, 'error');
      }
    });
  }
}
