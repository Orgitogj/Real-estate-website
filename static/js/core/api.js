import { getCsrfToken } from './csrf.js';

async function parse(response) {
  const type = response.headers.get('content-type') || '';
  if (type.includes('application/json')) {
    return response.json();
  }
  return response.text();
}

export async function request(url, { method = 'GET', body = null, headers = {} } = {}) {
  const options = {
    method,
    credentials: 'same-origin',
    headers: {
      'X-Requested-With': 'XMLHttpRequest',
      ...headers,
    },
  };

  if (method !== 'GET' && method !== 'HEAD') {
    options.headers['X-CSRFToken'] = getCsrfToken();
  }

  if (body !== null) {
    if (body instanceof FormData) {
      options.body = body;
    } else {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }
  }

  const response = await fetch(url, options);
  const data = await parse(response);

  if (!response.ok) {
    const error = new Error(
      (data && data.message) || `Kërkesa dështoi (${response.status})`
    );
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

export const api = {
  get: (url) => request(url),
  post: (url, body) => request(url, { method: 'POST', body }),
  delete: (url) => request(url, { method: 'DELETE' }),
};
