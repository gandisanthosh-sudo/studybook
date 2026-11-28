const API_BASE = '/api';

export async function apiRequest(path, { method = 'GET', body = null, isFormData = false } = {}) {
  const token = localStorage.getItem('studymate_token');
  const headers = {};
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (!isFormData && body !== null) headers['Content-Type'] = 'application/json';

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: isFormData ? body : body !== null ? JSON.stringify(body) : null,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(
      typeof data.detail === 'string'
        ? data.detail
        : data.detail?.message || 'Request failed'
    );
    err.detail = data.detail;
    err.status = res.status;
    throw err;
  }
  return data;
}
