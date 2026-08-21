export function initSearch() {
  initAdvancedToggle();
  initTransactionTabs();
  initSortSelect();
  initFilterReset();
}

function initAdvancedToggle() {
  document.querySelectorAll('[data-search-toggle]').forEach((toggle) => {
    const panel = document.querySelector(toggle.dataset.searchToggle);
    if (!panel) return;

    if (panel.dataset.openOnLoad === 'true') {
      panel.classList.add('is-open');
      toggle.classList.add('is-open');
    }

    toggle.addEventListener('click', (event) => {
      event.preventDefault();
      const open = panel.classList.toggle('is-open');
      toggle.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', String(open));
    });
  });
}

function initTransactionTabs() {
  document.querySelectorAll('[data-transaction-tabs]').forEach((group) => {
    const input = group.querySelector('input[name="transaction"]');
    group.querySelectorAll('[data-transaction]').forEach((tab) => {
      tab.addEventListener('click', (event) => {
        event.preventDefault();
        group.querySelectorAll('[data-transaction]').forEach((other) => {
          other.classList.toggle('is-active', other === tab);
        });
        if (input) input.value = tab.dataset.transaction;
      });
    });
  });
}

function initSortSelect() {
  document.querySelectorAll('[data-sort-select]').forEach((select) => {
    select.addEventListener('change', () => {
      const url = new URL(window.location.href);
      url.searchParams.set('sort', select.value);
      url.searchParams.delete('page');
      window.location.href = url.toString();
    });
  });
}

function initFilterReset() {
  document.querySelectorAll('[data-filter-reset]').forEach((button) => {
    button.addEventListener('click', (event) => {
      event.preventDefault();
      const form = button.closest('form');
      if (!form) return;
      form.querySelectorAll('input, select').forEach((element) => {
        if (element.type === 'checkbox' || element.type === 'radio') {
          element.checked = false;
        } else if (element.type !== 'hidden' && element.name !== 'csrfmiddlewaretoken') {
          element.value = '';
        }
      });
      form.submit();
    });
  });
}
