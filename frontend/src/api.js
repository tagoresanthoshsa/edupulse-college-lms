const API_BASE = '/api';

export function getToken() {
  return localStorage.getItem('edupulse_token') || '';
}

export function setToken(token) {
  if (token) localStorage.setItem('edupulse_token', token);
  else localStorage.removeItem('edupulse_token');
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const isForm = options.body instanceof FormData;
  const headers = {
    ...(isForm ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let errMsg = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      errMsg = errData.detail || errData.message || errMsg;
    } catch {
      // ignore non-json error body
    }
    const err = new Error(errMsg);
    err.status = res.status;
    throw err;
  }

  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) return res.json();
  return res;
}

export const api = {
  get: (path) => apiRequest(path),
  post: (path, body) =>
    apiRequest(path, {
      method: 'POST',
      body: body instanceof FormData ? body : JSON.stringify(body),
    }),
  patch: (path, body) =>
    apiRequest(path, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }),
  delete: (path) => apiRequest(path, { method: 'DELETE' }),
};
