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
    const msg =
      typeof data.detail === 'string'
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((d) => d.msg).join(', ')
          : data.detail?.message || 'Request failed';
    const err = new Error(msg);
    err.detail = data.detail;
    err.status = res.status;
    throw err;
  }
  return data;
}
