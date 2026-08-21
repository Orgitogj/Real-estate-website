export function initDropdowns(root = document) {
  const dropdowns = root.querySelectorAll('[data-dropdown]');
  if (!dropdowns.length) return;

  dropdowns.forEach((dropdown) => {
    const toggle = dropdown.querySelector('[data-dropdown-toggle]');
    if (!toggle) return;

    toggle.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
      const wasOpen = dropdown.classList.contains('is-open');
      closeAll();
      dropdown.classList.toggle('is-open', !wasOpen);
      toggle.setAttribute('aria-expanded', String(!wasOpen));
    });
  });

  document.addEventListener('click', (event) => {
    if (event.target.closest('[data-dropdown] .dropdown__menu')) return;
    closeAll();
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') closeAll();
  });

  function closeAll() {
    dropdowns.forEach((dropdown) => {
      dropdown.classList.remove('is-open');
      const toggle = dropdown.querySelector('[data-dropdown-toggle]');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    });
  }
}
