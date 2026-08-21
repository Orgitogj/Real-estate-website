export function initSidebar() {
  const sidebar = document.querySelector('[data-sidebar]');
  const toggle = document.querySelector('[data-sidebar-toggle]');
  const overlay = document.querySelector('[data-sidebar-overlay]');
  if (!sidebar || !toggle) return;

  const setOpen = (open) => {
    sidebar.classList.toggle('is-open', open);
    overlay?.classList.toggle('is-open', open);
    document.body.style.overflow = open ? 'hidden' : '';
  };

  toggle.addEventListener('click', () => setOpen(!sidebar.classList.contains('is-open')));
  overlay?.addEventListener('click', () => setOpen(false));

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') setOpen(false);
  });
}

export function initReadonlyGuards() {
  document.querySelectorAll('.read-only-action').forEach((element) => {
    element.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
    });
  });
}

const STORAGE_KEY = 'valorestate:nav-groups';

function readState() {
  try {
    return JSON.parse(window.localStorage.getItem(STORAGE_KEY)) || {};
  } catch (error) {
    return {};
  }
}

function writeState(state) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (error) {
  }
}

export function initNavGroups() {
  const groups = document.querySelectorAll('[data-nav-group]');
  if (!groups.length) return;

  const state = readState();

  groups.forEach((group) => {
    const key = group.dataset.navGroup;
    const hasActiveChild = Boolean(group.querySelector('.dash-nav-link.is-active'));

    if (!hasActiveChild && Object.prototype.hasOwnProperty.call(state, key)) {
      group.open = Boolean(state[key]);
    }

    group.addEventListener('toggle', () => {
      state[key] = group.open;
      writeState(state);
    });
  });
}
