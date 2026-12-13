/* Small DOM helpers shared by all modules. */

export const $ = (sel) => document.querySelector(sel);
export const $$ = (sel) => document.querySelectorAll(sel);

export function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = String(str);
  return div.innerHTML;
}

/** Toasts are announced by screen readers (container is aria-live); errors stay longer. */
export function showToast(msg, type = 'info') {
  const container = $('#toastContainer');
  const el = document.createElement('div');
  el.className = 'toast ' + type;
  el.setAttribute('role', type === 'error' ? 'alert' : 'status');
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => el.remove(), type === 'error' ? 6000 : 3000);
}

export function showTopLoader() {
  const loader = $('#topLoader');
  if (!loader) return;
  loader.classList.remove('done');
  loader.classList.add('active');
}

export function hideTopLoader() {
  const loader = $('#topLoader');
  if (!loader) return;
  loader.classList.remove('active');
  loader.classList.add('done');
}

/**
 * Roving-tabindex tab list (WAI-ARIA tabs pattern): arrow keys, Home/End, RTL aware.
 * `tabs` is an array of tab buttons; `activate(tab)` is called when one is chosen by keyboard.
 */
export function makeRovingTabs(tabs, activate) {
  tabs.forEach((tab, i) => {
    tab.addEventListener('keydown', (e) => {
      const rtl = getComputedStyle(tab).direction === 'rtl';
      const forward = rtl ? 'ArrowLeft' : 'ArrowRight';
      const backward = rtl ? 'ArrowRight' : 'ArrowLeft';
      let next = null;
      if (e.key === forward) next = (i + 1) % tabs.length;
      else if (e.key === backward) next = (i - 1 + tabs.length) % tabs.length;
      else if (e.key === 'Home') next = 0;
      else if (e.key === 'End') next = tabs.length - 1;
      if (next === null) return;
      e.preventDefault();
      tabs[next].focus();
      activate(tabs[next]);
    });
  });
}

/** Mark exactly one tab as selected/focusable. */
export function selectTab(tabs, selected) {
  tabs.forEach((t) => {
    const on = t === selected;
    t.classList.toggle('active', on);
    t.setAttribute('aria-selected', on ? 'true' : 'false');
    t.tabIndex = on ? 0 : -1;
  });
}
