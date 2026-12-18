import type { ApiRequestOptions } from '../types/index.ts';

function cookie(name: string): string {
  if (typeof document === 'undefined') return '';
  const value = document.cookie.split('; ').find(row => row.startsWith(`${name}=`))?.split('=').slice(1).join('=') || '';
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

export class ApiError extends Error {
  status: number;
  data: unknown;

  constructor(message: string, status = 0, data: unknown = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

function dispatch(name: 'cc:api-online' | 'cc:api-offline' | 'cc:auth-expired'): void {
  if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent(name));
}

export async function api<T = unknown>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const method = String(options.method || 'GET').toUpperCase();
  const headers = new Headers(options.headers || {});
  let body = options.body as BodyInit | null | undefined;
  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData;
  if (options.body !== undefined && options.body !== null && !isFormData && typeof options.body !== 'string' && !(options.body instanceof Blob) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
    body = JSON.stringify(options.body);
  }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && path !== '/api/auth/login') {
    const csrf = cookie('ccn_csrf');
    if (csrf) headers.set('X-CSRF-Token', csrf);
  }

  let response: Response;
  try {
    response = await fetch(path, { ...options, method, body, headers, credentials: 'same-origin' });
    dispatch('cc:api-online');
  } catch (error) {
    if ((error as { name?: string })?.name === 'AbortError') throw error;
    dispatch('cc:api-offline');
    throw new ApiError('Não foi possível conectar ao Clichê Control. Verifique se o servidor está iniciado.');
  }

  const type = response.headers.get('content-type') || '';
  let data: unknown = null;
  if (type.includes('application/json')) {
    try { data = await response.json(); } catch { data = null; }
  } else if (!response.ok) {
    try { data = await response.text(); } catch { data = null; }
  }
  if (!response.ok) {
    let message = `Erro ${response.status}`;
    if (typeof data === 'string' && data.trim()) message = data;
    else if (Array.isArray((data as { detail?: unknown[] } | null)?.detail)) {
      message = ((data as { detail: Array<{ msg?: string }> }).detail).map(item => item?.msg || JSON.stringify(item)).join('; ');
    } else if (typeof (data as { detail?: unknown } | null)?.detail === 'string') {
      message = (data as { detail: string }).detail;
    }
    if (response.status === 401) dispatch('cc:auth-expired');
    throw new ApiError(message, response.status, data);
  }
  return (type.includes('application/json') ? data : response) as T;
}

export async function download(path: string, body: ApiRequestOptions['body'], filenameFallback = 'download.bin', headers: HeadersInit = {}) {
  const response = await api<Response>(path, { method: 'POST', body, headers });
  const blob = await response.blob();
  const disposition = response.headers.get('content-disposition') || '';
  const utf8 = disposition.match(/filename\*=UTF-8''([^;]+)/i)?.[1];
  const ascii = disposition.match(/filename="?([^";]+)"?/i)?.[1];
  const filename = utf8 ? decodeURIComponent(utf8) : ascii || filenameFallback;
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 30_000);
  return { filename, blob };
}

export function fmtDate(value: unknown): string {
  if (!value) return '—';
  const date = new Date(/(?:Z|[+-]\d{2}:?\d{2})$/i.test(String(value)) ? String(value) : `${String(value).replace(' ', 'T')}Z`);
  return Number.isNaN(date.getTime()) ? '—' : new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' }).format(date);
}

export function fmtCode(value: unknown): string {
  const code = String(value ?? '').trim().toUpperCase();
  if (/^\d{6}[A-Z]?$/.test(code) || /^\d{6}\/[A-Z]$/.test(code)) return `${code.slice(0, 2)}.${code.slice(2, 5)}.${code.slice(5)}`;
  if (/^\d{5}[A-Z]$/.test(code)) return `${code.slice(0, 2)}.${code.slice(2, 5)}.${code.slice(5)}`;
  return code || '—';
}

export const qs = (values: Record<string, unknown>): string => new URLSearchParams(
  Object.entries(values)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => [key, String(value)]),
).toString();
