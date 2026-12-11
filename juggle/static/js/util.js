// Shared helpers: safe HTML templating, formatting and small UI utilities.

export class SafeHtml {
  constructor(value) { this.value = value; }
  toString() { return this.value; }
}

export function escapeHtml(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function renderValue(value) {
  if (value === null || value === undefined || value === false) return '';
  if (value instanceof SafeHtml) return value.value;
  if (Array.isArray(value)) return value.map(renderValue).join('');
  return escapeHtml(value);
}

// Tagged template: every interpolated value is escaped unless it is itself html`...`.
export function html(strings, ...values) {
  let out = '';
  strings.forEach((part, i) => {
    out += part;
    if (i < values.length) out += renderValue(values[i]);
  });
  return new SafeHtml(out);
}

export function render(root, template) {
  root.innerHTML = template.toString();
}

export function formatMoney(cents, currency = 'BRL') {
  if (cents === null || cents === undefined) return '—';
  try {
    return new Intl.NumberFormat(undefined, { style: 'currency', currency }).format(cents / 100);
  } catch (e) {
    return `${currency} ${(cents / 100).toFixed(2)}`;
  }
}

// Parses "1234.5", "1,234.50" or "1234,50" into integer cents without float math.
// Returns null for an empty string and NaN for invalid input.
export function parseMoneyToCents(text) {
  const value = String(text ?? '').trim().replace(/\s/g, '');
  if (value === '') return null;
  const match = value.match(/^(\d{1,3}(?:[.,]\d{3})*|\d+)(?:[.,](\d{1,2}))?$/);
  if (!match) return NaN;
  const whole = match[1].replace(/[.,]/g, '');
  const fraction = (match[2] || '').padEnd(2, '0');
  return parseInt(whole, 10) * 100 + parseInt(fraction || '0', 10);
}

export function centsToInput(cents) {
  if (cents === null || cents === undefined) return '';
  const whole = Math.floor(cents / 100);
  const fraction = String(cents % 100).padStart(2, '0');
  return `${whole}.${fraction}`;
}

export function formatMinutes(minutes) {
  if (!minutes) return '0h';
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return `${m}m`;
  return m ? `${h}h ${m}m` : `${h}h`;
}

// "1.5" or "1,5" hours -> 90 minutes. Empty -> null, invalid -> NaN.
export function parseHoursToMinutes(text) {
  const value = String(text ?? '').trim().replace(',', '.');
  if (value === '') return null;
  if (!/^\d+(\.\d+)?$/.test(value)) return NaN;
  return Math.round(parseFloat(value) * 60);
}

export function minutesToHoursInput(minutes) {
  if (minutes === null || minutes === undefined) return '';
  return String(Math.round((minutes / 60) * 100) / 100);
}

export function formatDate(iso) {
  if (!iso) return '—';
  const [y, m, d] = iso.split('-').map(Number);
  // Build the date in local time; new Date('YYYY-MM-DD') would be UTC midnight.
  return new Date(y, m - 1, d).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
}

export function todayIso() {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

export const STATUS_LABELS = {
  planned: 'Planned', active: 'Active', on_hold: 'On hold', completed: 'Completed', cancelled: 'Cancelled',
  todo: 'To do', in_progress: 'In progress', done: 'Done',
  low: 'Low', normal: 'Normal', high: 'High',
};

export function label(key) {
  return STATUS_LABELS[key] || key;
}

export function navigate(path) {
  window.location.hash = '#' + path;
}

export function toast(message, type = 'info') {
  const container = document.getElementById('toasts');
  const item = document.createElement('div');
  item.className = `toast ${type === 'error' ? 'error' : ''}`;
  item.textContent = message;
  container.appendChild(item);
  setTimeout(() => item.remove(), 3500);
}

export function formValues(form) {
  const data = {};
  new FormData(form).forEach((value, key) => { data[key] = typeof value === 'string' ? value.trim() : value; });
  return data;
}

export function clearFormErrors(form) {
  form.querySelectorAll('.error').forEach((el) => el.remove());
  form.querySelectorAll('.invalid').forEach((el) => el.classList.remove('invalid'));
}

// Shows field errors next to inputs. `fieldMap` maps API field names to input names.
export function showFormErrors(form, fields = {}, fieldMap = {}) {
  clearFormErrors(form);
  Object.entries(fields).forEach(([apiField, message]) => {
    const name = fieldMap[apiField] || apiField;
    const input = form.elements[name];
    if (!input) return;
    input.classList.add('invalid');
    const err = document.createElement('span');
    err.className = 'error';
    err.textContent = message;
    input.closest('.field')?.appendChild(err);
  });
  const first = form.querySelector('.invalid');
  if (first) first.focus();
}
