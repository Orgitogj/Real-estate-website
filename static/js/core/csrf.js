export function getCookie(name) {
  const match = document.cookie.match(new RegExp('(^|;\\s*)' + name + '=([^;]*)'));
  return match ? decodeURIComponent(match[2]) : null;
}

export function getCsrfToken() {
  const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
  if (input) return input.value;

  const meta = document.querySelector('meta[name="csrf-token"]');
  if (meta) return meta.content;

  return getCookie('csrftoken') || '';
}
