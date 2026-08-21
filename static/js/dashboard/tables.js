export function initTables() {
  initInlineForms();
  initSearchDebounce();
}

function initInlineForms() {
  document.querySelectorAll('[data-inline-select]').forEach((select) => {
    select.addEventListener('change', () => {
      const form = select.closest('form');
      if (form) form.submit();
    });
  });
}

function initSearchDebounce() {
  document.querySelectorAll('[data-search-input]').forEach((input) => {
    let timer = null;
    input.addEventListener('input', () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => input.closest('form')?.submit(), 550);
    });
  });
}
