import { initDropdowns } from '../components/dropdown.js';
import { initModals } from '../components/modal.js';

function initNavbar() {
  const navbar = document.querySelector('.navbar');
  if (navbar) {
    const onScroll = () => navbar.classList.toggle('is-scrolled', window.scrollY > 20);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  const toggle = document.querySelector('[data-nav-toggle]');
  const mobile = document.querySelector('[data-nav-mobile]');
  if (toggle && mobile) {
    toggle.addEventListener('click', () => {
      const open = mobile.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.querySelector('i').className = open ? 'fas fa-xmark' : 'fas fa-bars';
    });
  }
}

function initAlerts() {
  document.querySelectorAll('[data-alert-close]').forEach((button) => {
    button.addEventListener('click', () => button.closest('.alert')?.remove());
  });
}

function initConfirms() {
  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
}

function initAutoSubmit() {
  document.querySelectorAll('[data-auto-submit]').forEach((element) => {
    element.addEventListener('change', () => element.closest('form')?.submit());
  });
}

export function boot(extras = []) {
  const run = (fn) => {
    try {
      fn();
    } catch (error) {
      console.error('[valorestate] init failed:', fn.name || fn, error);
    }
  };

  const start = () => {
    [initNavbar, initDropdowns, initModals, initAlerts, initConfirms, initAutoSubmit]
      .concat(extras)
      .forEach(run);
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
}
