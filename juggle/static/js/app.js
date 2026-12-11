// Hash-based router and app bootstrap.

import { api } from './api.js';
import { html, render, toast } from './util.js';
import * as dashboard from './views/dashboard.js';
import * as clients from './views/clients.js';
import * as projects from './views/projects.js';
import * as project from './views/project.js';

const routes = [
  { pattern: '/', view: dashboard.show, nav: 'dashboard' },
  { pattern: '/clients', view: clients.showList, nav: 'clients' },
  { pattern: '/clients/new', view: clients.showForm, nav: 'clients' },
  { pattern: '/clients/:id', view: clients.showForm, nav: 'clients' },
  { pattern: '/projects', view: projects.showList, nav: 'projects' },
  { pattern: '/projects/new', view: projects.showForm, nav: 'projects' },
  { pattern: '/projects/:id/edit', view: projects.showForm, nav: 'projects' },
  { pattern: '/projects/:id', view: project.show, nav: 'projects' },
];

function matchRoute(path) {
  for (const route of routes) {
    const names = [];
    const regex = new RegExp('^' + route.pattern.replace(/:(\w+)/g, (_, name) => {
      names.push(name);
      return '(\\d+)';
    }) + '$');
    const m = path.match(regex);
    if (m) {
      const params = {};
      names.forEach((name, i) => { params[name] = Number(m[i + 1]); });
      return { route, params };
    }
  }
  return null;
}

function currentPath() {
  const hash = window.location.hash.replace(/^#/, '');
  const [path, query = ''] = hash.split('?');
  return { path: path || '/', query: new URLSearchParams(query) };
}

async function onRouteChange() {
  const root = document.getElementById('view');
  const { path, query } = currentPath();
  const found = matchRoute(path);

  document.querySelectorAll('[data-nav]').forEach((link) => {
    link.classList.toggle('active', found && link.dataset.nav === found.route.nav);
  });

  if (!found) {
    render(root, html`<div class="empty">Page not found. <a href="#/">Go to the dashboard</a>.</div>`);
    return;
  }
  render(root, html`<div class="loading">Loading…</div>`);
  try {
    await found.route.view(root, found.params, query);
  } catch (error) {
    console.error(error);
    const message = error.status === 404 ? 'That item no longer exists.' : error.message;
    render(root, html`<div class="empty">${message} <a href="#/">Back to the dashboard</a>.</div>`);
    if (error.status !== 404) toast(message, 'error');
  }
  root.focus();
}

async function loadUser() {
  try {
    const user = await api.get('/me');
    document.getElementById('user-badge').textContent = `Signed in as ${user.username}`;
  } catch (e) {
    document.getElementById('user-badge').textContent = '';
  }
}

window.addEventListener('hashchange', onRouteChange);
loadUser();
onRouteChange();
