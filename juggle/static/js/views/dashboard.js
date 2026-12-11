import { api } from '../api.js';
import { formatDate, html, render, todayIso } from '../util.js';

export async function show(root) {
  const data = await api.get('/dashboard');
  const today = todayIso();

  const deadlines = data.upcoming_deadlines.length
    ? html`<div class="table-wrap"><table>
        <thead><tr><th>Project</th><th>Client</th><th>Deadline</th></tr></thead>
        <tbody>${data.upcoming_deadlines.map((p) => html`
          <tr>
            <td><span class="swatch" style="background:${p.color}"></span><a href="#/projects/${p.id}">${p.name}</a></td>
            <td>${p.client_name}</td>
            <td>${formatDate(p.deadline)} ${p.deadline < today ? html`<span class="badge cancelled">Past due</span>` : ''}</td>
          </tr>`)}
        </tbody></table></div>`
    : html`<div class="empty">No upcoming deadlines.</div>`;

  render(root, html`
    <div class="page-header">
      <div><h1>Dashboard</h1><div class="subtitle">Everything you're juggling, at a glance.</div></div>
      <div class="actions">
        <a class="btn" href="#/clients/new">New client</a>
        <a class="btn primary" href="#/projects/new">New project</a>
      </div>
    </div>
    <div class="grid-cards">
      <div class="stat"><div class="value">${data.active_projects}</div><div class="label">Active projects</div></div>
      <div class="stat"><div class="value">${data.open_tasks}</div><div class="label">Open tasks</div></div>
      <div class="stat"><div class="value">${data.active_clients}</div><div class="label">Clients</div></div>
    </div>
    <div class="card">
      <h2>Upcoming deadlines</h2>
      ${deadlines}
    </div>
  `);
}
