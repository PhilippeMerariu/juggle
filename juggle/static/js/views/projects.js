import { api, ApiError } from '../api.js';
import {
  centsToInput, formValues, formatDate, formatMinutes, html, label, minutesToHoursInput,
  navigate, parseHoursToMinutes, parseMoneyToCents, render, showFormErrors, toast,
} from '../util.js';

const STATUSES = ['planned', 'active', 'on_hold', 'completed', 'cancelled'];

export function progressBar(done, total) {
  const percent = total ? Math.round((done / total) * 100) : 0;
  return html`<div class="progress" title="${done}/${total} tasks done"><span style="width:${percent}%"></span></div>`;
}

export async function showList(root, params, query) {
  const clientId = query.get('client_id');
  const status = query.get('status') || '';
  const search = new URLSearchParams();
  if (clientId) search.set('client_id', clientId);
  if (status) search.set('status', status);
  const [projects, clients] = await Promise.all([
    api.get(`/projects${search.toString() ? '?' + search : ''}`),
    api.get('/clients?archived=1'),
  ]);

  const body = projects.length
    ? html`<div class="table-wrap"><table>
        <thead><tr><th>Project</th><th>Client</th><th>Status</th><th>Deadline</th><th>Progress</th><th class="num">Estimate</th></tr></thead>
        <tbody>${projects.map((p) => html`
          <tr>
            <td><span class="swatch" style="background:${p.color}"></span><a href="#/projects/${p.id}">${p.name}</a></td>
            <td>${p.client_name}</td>
            <td><span class="badge ${p.status}">${label(p.status)}</span></td>
            <td>${formatDate(p.deadline)}</td>
            <td>${progressBar(p.done_count, p.task_count)}</td>
            <td class="num">${formatMinutes(p.estimate_minutes)}</td>
          </tr>`)}
        </tbody></table></div>`
    : html`<div class="card empty">No projects match. <a href="#/projects/new">Create a project</a>.</div>`;

  render(root, html`
    <div class="page-header">
      <div><h1>Projects</h1><div class="subtitle">${projects.length} shown</div></div>
      <div class="actions">
        <select id="filter-client" aria-label="Filter by client">
          <option value="">All clients</option>
          ${clients.map((c) => html`<option value="${c.id}" ${String(c.id) === clientId ? 'selected' : ''}>${c.name}</option>`)}
        </select>
        <select id="filter-status" aria-label="Filter by status">
          <option value="">All statuses</option>
          ${STATUSES.map((s) => html`<option value="${s}" ${s === status ? 'selected' : ''}>${label(s)}</option>`)}
        </select>
        <a class="btn primary" href="#/projects/new">New project</a>
      </div>
    </div>
    ${body}
  `);

  const applyFilters = () => {
    const next = new URLSearchParams();
    const c = root.querySelector('#filter-client').value;
    const s = root.querySelector('#filter-status').value;
    if (c) next.set('client_id', c);
    if (s) next.set('status', s);
    navigate('/projects' + (next.toString() ? '?' + next : ''));
  };
  root.querySelector('#filter-client').addEventListener('change', applyFilters);
  root.querySelector('#filter-status').addEventListener('change', applyFilters);
}

export async function showForm(root, params, query) {
  const isNew = !params.id;
  const clients = await api.get('/clients');
  if (isNew && clients.length === 0) {
    render(root, html`<div class="card empty">Projects belong to a client. <a href="#/clients/new">Create a client first</a>.</div>`);
    return;
  }
  const project = isNew
    ? { client_id: Number(query.get('client_id')) || clients[0].id, name: '', description: '', status: 'active', rate_cents: null, budget_minutes: null, start_date: '', deadline: '', color: '#4f7cff' }
    : await api.get(`/projects/${params.id}`);

  // Keep an archived client selectable when editing a project that uses it.
  if (!clients.some((c) => c.id === project.client_id)) {
    clients.push({ id: project.client_id, name: project.client_name || 'Archived client' });
  }

  render(root, html`
    <div class="page-header"><div><h1>${isNew ? 'New project' : `Edit ${project.name}`}</h1></div></div>
    <div class="card">
      <form class="form" id="project-form" novalidate>
        <div class="field"><label for="name">Name</label><input id="name" name="name" value="${project.name}" required></div>
        <div class="field"><label for="client_id">Client</label>
          <select id="client_id" name="client_id">${clients.map((c) => html`<option value="${c.id}" ${c.id === project.client_id ? 'selected' : ''}>${c.name}</option>`)}</select>
        </div>
        <div class="field"><label for="status">Status</label>
          <select id="status" name="status">${STATUSES.map((s) => html`<option value="${s}" ${s === project.status ? 'selected' : ''}>${label(s)}</option>`)}</select>
        </div>
        <div class="field"><label for="color">Color</label><input id="color" name="color" type="color" value="${project.color}"></div>
        <div class="field"><label for="rate">Hourly rate</label><input id="rate" name="rate" inputmode="decimal" value="${centsToInput(project.rate_cents)}"><span class="hint">Leave empty to use the client's default rate.</span></div>
        <div class="field"><label for="budget">Budget (hours)</label><input id="budget" name="budget" inputmode="decimal" value="${minutesToHoursInput(project.budget_minutes)}"></div>
        <div class="field"><label for="start_date">Start date</label><input id="start_date" name="start_date" type="date" value="${project.start_date || ''}"></div>
        <div class="field"><label for="deadline">Deadline</label><input id="deadline" name="deadline" type="date" value="${project.deadline || ''}"></div>
        <div class="field full"><label for="description">Description</label><textarea id="description" name="description">${project.description || ''}</textarea></div>
        <div class="form-actions">
          ${isNew ? '' : html`<button type="button" class="btn danger" id="delete-btn" style="margin-right:auto">Delete project</button>`}
          <a class="btn" href="${isNew ? '#/projects' : `#/projects/${params.id}`}">Cancel</a>
          <button class="btn primary" type="submit">${isNew ? 'Create project' : 'Save changes'}</button>
        </div>
      </form>
    </div>
  `);

  const form = root.querySelector('#project-form');
  const fieldMap = { rate_cents: 'rate', budget_minutes: 'budget' };

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const values = formValues(form);
    const rate = parseMoneyToCents(values.rate);
    const budget = parseHoursToMinutes(values.budget);
    const localErrors = {};
    if (Number.isNaN(rate)) localErrors.rate = 'Enter an amount like 150.00.';
    if (Number.isNaN(budget)) localErrors.budget = 'Enter hours like 12 or 7.5.';
    if (Object.keys(localErrors).length) {
      showFormErrors(form, localErrors);
      return;
    }
    const payload = {
      name: values.name,
      client_id: Number(values.client_id),
      status: values.status,
      color: values.color,
      rate_cents: rate,
      budget_minutes: budget,
      start_date: values.start_date || null,
      deadline: values.deadline || null,
      description: values.description || null,
    };
    try {
      const saved = isNew
        ? await api.post('/projects', payload)
        : await api.put(`/projects/${params.id}`, payload);
      toast(isNew ? 'Project created.' : 'Project saved.');
      navigate(`/projects/${saved.id}`);
    } catch (error) {
      if (error instanceof ApiError && error.status === 400) {
        showFormErrors(form, error.fields, fieldMap);
      } else {
        toast(error.message, 'error');
      }
    }
  });

  if (!isNew) {
    root.querySelector('#delete-btn').addEventListener('click', async () => {
      if (!window.confirm(`Delete ${project.name} and all its tasks? This cannot be undone.`)) return;
      await api.del(`/projects/${params.id}`);
      toast('Project deleted.');
      navigate('/projects');
    });
  }
}
