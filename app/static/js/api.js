export function getCookie(name) {
  return document.cookie.split('; ').find(row => row.startsWith(name + '='))?.split('=').slice(1).join('=') || '';
}
export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const method = (options.method || 'GET').toUpperCase();
  if (!['GET','HEAD','OPTIONS'].includes(method) && path !== '/api/auth/login') headers.set('X-CSRF-Token', decodeURIComponent(getCookie('ccn_csrf')));
  const response = await fetch(path, {...options, headers, credentials:'same-origin'});
  const contentType = response.headers.get('content-type') || '';
  if (!response.ok) {
    let message = `Erro ${response.status}`;
    try {
      const data = contentType.includes('json') ? await response.json() : await response.text();
      if (typeof data === 'string' && data.trim()) message = data;
      else if (Array.isArray(data?.detail)) message = data.detail.map(d => d?.msg || JSON.stringify(d)).join('; ');
      else if (typeof data?.detail === 'string' && data.detail) message = data.detail;
    } catch {}
    if (response.status === 401) window.dispatchEvent(new CustomEvent('auth:expired'));
    throw new Error(message);
  }
  if (contentType.includes('application/json')) return response.json();
  return response;
}
export const post = (path, body) => api(path, {method:'POST', body:JSON.stringify(body)});
export const patch = (path, body) => api(path, {method:'PATCH', body:JSON.stringify(body)});
export const fmtDate = value => {
  if (!value) return '—';
  let text = value instanceof Date ? value.toISOString() : String(value);
  if (!/(?:Z|[+-]\d{2}:?\d{2})$/i.test(text)) text = `${text.replace(' ', 'T')}Z`;
  return new Intl.DateTimeFormat('pt-BR',{dateStyle:'short',timeStyle:'short'}).format(new Date(text));
};
export const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
