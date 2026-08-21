const ICONS = {
  success: 'fa-circle-check',
  error: 'fa-circle-exclamation',
  info: 'fa-circle-info',
};

function stack() {
  let element = document.querySelector('.toast-stack');
  if (!element) {
    element = document.createElement('div');
    element.className = 'toast-stack';
    document.body.appendChild(element);
  }
  return element;
}

export function toast(message, variant = 'info', duration = 3600) {
  const node = document.createElement('div');
  node.className = `toast toast--${variant}`;
  node.setAttribute('role', 'status');
  node.innerHTML = `<i class="fas ${ICONS[variant] || ICONS.info}"></i><span></span>`;
  node.querySelector('span').textContent = message;

  stack().appendChild(node);

  window.setTimeout(() => {
    node.style.opacity = '0';
    window.setTimeout(() => node.remove(), 220);
  }, duration);
}
