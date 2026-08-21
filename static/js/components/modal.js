export function initModals(root = document) {
  root.querySelectorAll('[data-modal-open]').forEach((trigger) => {
    trigger.addEventListener('click', (event) => {
      event.preventDefault();
      const modal = document.getElementById(trigger.dataset.modalOpen);
      if (!modal) return;

      Object.entries(trigger.dataset).forEach(([key, value]) => {
        if (!key.startsWith('fill')) return;
        const target = modal.querySelector(`[data-slot="${key.slice(4).toLowerCase()}"]`);
        if (!target) return;
        if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA') {
          target.value = value;
        } else if (target.tagName === 'FORM') {
          target.action = value;
        } else {
          target.textContent = value;
        }
      });

      if (trigger.dataset.action) {
        const form = modal.querySelector('form');
        if (form) form.action = trigger.dataset.action;
      }

      open(modal);
    });
  });

  root.querySelectorAll('[data-modal-close]').forEach((button) => {
    button.addEventListener('click', (event) => {
      event.preventDefault();
      close(button.closest('.modal-overlay'));
    });
  });

  root.querySelectorAll('.modal-overlay').forEach((overlay) => {
    overlay.addEventListener('click', (event) => {
      if (event.target === overlay) close(overlay);
    });
  });

  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    document.querySelectorAll('.modal-overlay.is-open').forEach(close);
  });
}

export function open(modal) {
  if (!modal) return;
  modal.classList.add('is-open');
  document.body.style.overflow = 'hidden';
}

export function close(modal) {
  if (!modal) return;
  modal.classList.remove('is-open');
  document.body.style.overflow = '';
}
