import { api, ApiError } from '../api.js';
import {
  formatDate, formatMinutes, formatMoney, html, label, minutesToHoursInput,
  parseHoursToMinutes, render, toast,
} from '../util.js';
import { progressBar } from './projects.js';

const TASK_STATUSES = ['todo', 'in_progress', 'done'];
const PRIORITIES = ['low', 'normal', 'high'];

function taskRow(task, editing) {
  if (editing) {
    return html`
      <tr data-id="${task.id}" class="editing">
        <td></td>
        <td><input class="inline-input" name="title" value="${task.title}" aria-label="Title"></td>
        <td><select name="priority" aria-label="Priority">${PRIORITIES.map((p) => html`<option value="${p}" ${p === task.priority ? 'selected' : ''}>${label(p)}</option>`)}</select></td>
        <td><select name="status" aria-label="Status">${TASK_STATUSES.map((s) => html`<option value="${s}" ${s === task.status ? 'selected' : ''}>${label(s)}</option>`)}</select></td>
        <td class="num"><input class="inline-input" name="estimate" inputmode="decimal" value="${minutesToHoursInput(task.estimate_minutes)}" aria-label="Estimate in hours" style="max-width:80px"></td>
        <td class="num">
          <button class="btn small primary" data-action="save">Save</button>
          <button class="btn small" data-action="cancel">Cancel</button>
        </td>
      </tr>`;
  }
  return html`
    <tr data-id="${task.id}" class="${task.status === 'done' ? 'task-done' : ''}">
      <td style="width:36px"><input type="checkbox" data-action="toggle" ${task.status === 'done' ? 'checked' : ''} aria-label="Mark done"></td>
      <td class="task-title">${task.title}</td>
      <td><span class="badge ${task.priority}">${label(task.priority)}</span></td>
      <td><span class="badge ${task.status}">${label(task.status)}</span></td>
      <td class="num">${task.estimate_minutes ? formatMinutes(task.estimate_minutes) : html`<span class="muted">—</span>`}</td>
      <td class="num">
        <button class="btn small" data-action="edit">Edit</button>
        <button class="btn small danger" data-action="delete">Delete</button>
      </td>
    </tr>`;
}

export async function show(root, params) {
  const [project, tasks] = await Promise.all([
    api.get(`/projects/${params.id}`),
    api.get(`/projects/${params.id}/tasks`),
  ]);
  let editingId = null;

  const draw = () => {
    const done = tasks.filter((t) => t.status === 'done').length;
    const estimate = tasks.reduce((sum, t) => sum + (t.estimate_minutes || 0), 0);
    render(root, html`
      <div class="page-header">
        <div>
          <h1><span class="swatch" style="background:${project.color}"></span>${project.name}</h1>
          <div class="subtitle"><a href="#/clients/${project.client_id}">${project.client_name}</a> · <span class="badge ${project.status}">${label(project.status)}</span></div>
        </div>
        <div class="actions"><a class="btn" href="#/projects/${project.id}/edit">Edit project</a></div>
      </div>
      <div class="card">
        <dl class="meta-list">
          <div><dt>Start</dt><dd>${formatDate(project.start_date)}</dd></div>
          <div><dt>Deadline</dt><dd>${formatDate(project.deadline)}</dd></div>
          <div><dt>Hourly rate</dt><dd>${formatMoney(project.effective_rate_cents, project.currency)}${project.rate_cents === null ? html` <span class="muted">(client default)</span>` : ''}</dd></div>
          <div><dt>Budget</dt><dd>${project.budget_minutes ? formatMinutes(project.budget_minutes) : '—'}</dd></div>
          <div><dt>Estimated</dt><dd>${formatMinutes(estimate)}</dd></div>
          <div><dt>Progress</dt><dd>${done}/${tasks.length} tasks ${progressBar(done, tasks.length)}</dd></div>
        </dl>
        ${project.description ? html`<p class="muted" style="margin-bottom:0;white-space:pre-wrap">${project.description}</p>` : ''}
      </div>
      <div class="card">
        <h2>Tasks</h2>
        ${tasks.length ? html`<div class="table-wrap"><table>
          <thead><tr><th></th><th>Title</th><th>Priority</th><th>Status</th><th class="num">Estimate</th><th></th></tr></thead>
          <tbody>${tasks.map((t) => taskRow(t, t.id === editingId))}</tbody>
        </table></div>` : html`<div class="empty">No tasks yet. Add the first one below.</div>`}
        <form class="task-add" id="task-add" novalidate>
          <input name="title" placeholder="New task title" aria-label="New task title">
          <select name="priority" aria-label="Priority">${PRIORITIES.map((p) => html`<option value="${p}" ${p === 'normal' ? 'selected' : ''}>${label(p)}</option>`)}</select>
          <input name="estimate" placeholder="Estimate (h)" inputmode="decimal" aria-label="Estimate in hours">
          <button class="btn primary" type="submit">Add task</button>
        </form>
      </div>
    `);
    bind();
  };

  const replaceTask = (updated) => {
    const index = tasks.findIndex((t) => t.id === updated.id);
    if (index >= 0) tasks[index] = updated;
  };

  const bind = () => {
    const addForm = root.querySelector('#task-add');
    addForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      const title = addForm.elements.title.value.trim();
      const estimate = parseHoursToMinutes(addForm.elements.estimate.value);
      if (!title) { addForm.elements.title.focus(); return; }
      if (Number.isNaN(estimate)) { toast('Estimate must be a number of hours, like 1.5.', 'error'); return; }
      try {
        const task = await api.post(`/projects/${project.id}/tasks`, {
          title, priority: addForm.elements.priority.value, estimate_minutes: estimate,
        });
        tasks.push(task);
        draw();
        root.querySelector('#task-add input[name="title"]').focus();
      } catch (error) {
        toast(error.message, 'error');
      }
    });

    root.querySelectorAll('tr[data-id]').forEach((row) => {
      const id = Number(row.dataset.id);
      const task = tasks.find((t) => t.id === id);
      row.addEventListener('click', async (event) => {
        const action = event.target.dataset.action;
        if (!action) return;
        try {
          if (action === 'toggle') {
            replaceTask(await api.put(`/tasks/${id}`, { status: event.target.checked ? 'done' : 'todo' }));
            draw();
          } else if (action === 'edit') {
            editingId = id;
            draw();
            root.querySelector(`tr[data-id="${id}"] input[name="title"]`).focus();
          } else if (action === 'cancel') {
            editingId = null;
            draw();
          } else if (action === 'save') {
            const estimate = parseHoursToMinutes(row.querySelector('[name="estimate"]').value);
            if (Number.isNaN(estimate)) { toast('Estimate must be a number of hours, like 1.5.', 'error'); return; }
            replaceTask(await api.put(`/tasks/${id}`, {
              title: row.querySelector('[name="title"]').value,
              priority: row.querySelector('[name="priority"]').value,
              status: row.querySelector('[name="status"]').value,
              estimate_minutes: estimate,
            }));
            editingId = null;
            draw();
          } else if (action === 'delete') {
            if (!window.confirm(`Delete task "${task.title}"?`)) return;
            await api.del(`/tasks/${id}`);
            tasks.splice(tasks.indexOf(task), 1);
            draw();
          }
        } catch (error) {
          const message = error instanceof ApiError && error.fields
            ? Object.values(error.fields)[0] || error.message
            : error.message;
          toast(message, 'error');
        }
      });
    });
  };

  draw();
}
