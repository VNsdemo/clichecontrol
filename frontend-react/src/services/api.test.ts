import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, api, fmtCode, qs } from './api.ts';

const jsonResponse = (body: unknown, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: { 'content-type': 'application/json' },
});

afterEach(() => {
  vi.unstubAllGlobals();
  document.cookie = 'ccn_csrf=; Max-Age=0; path=/';
});

describe('cliente HTTP same-origin', () => {
  it('envia cookie de sessão, CSRF e serializa JSON sem guardar credenciais no navegador', async () => {
    document.cookie = 'ccn_csrf=csrf%2Btoken; path=/';
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(api('/api/me/preferences', { method: 'PUT', body: { theme: 'industrial-command' } })).resolves.toEqual({ ok: true });

    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/me/preferences');
    expect(options.credentials).toBe('same-origin');
    expect(options.headers.get('X-CSRF-Token')).toBe('csrf+token');
    expect(options.headers.get('Content-Type')).toMatch(/application\/json/);
    expect(options.body).toBe('{"theme":"industrial-command"}');
  });

  it('emite conectividade e separa sessão expirada de falha de rede', async () => {
    const online = vi.fn();
    const expired = vi.fn();
    window.addEventListener('cc:api-online', online);
    window.addEventListener('cc:auth-expired', expired);
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: 'Sessão expirada.' }, 401)));

    await expect(api('/api/auth/me')).rejects.toMatchObject({ status: 401, message: 'Sessão expirada.' });
    expect(online).toHaveBeenCalledOnce();
    expect(expired).toHaveBeenCalledOnce();
    window.removeEventListener('cc:api-online', online);
    window.removeEventListener('cc:auth-expired', expired);
  });

  it('marca falha de conexão e preserva cancelamento como AbortError', async () => {
    const offline = vi.fn();
    window.addEventListener('cc:api-offline', offline);
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('offline')));
    await expect(api('/api/dashboard')).rejects.toBeInstanceOf(ApiError);
    expect(offline).toHaveBeenCalledOnce();

    const abortError = new DOMException('cancelled', 'AbortError');
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(abortError));
    await expect(api('/api/catalog/lookup', { signal: new AbortController().signal })).rejects.toBe(abortError);
    window.removeEventListener('cc:api-offline', offline);
  });
});

describe('utilitários operacionais', () => {
  it('formata códigos e consultas sem transformar IDs técnicos', () => {
    expect(fmtCode('375465')).toBe('37.546.5');
    expect(fmtCode('COBOL-123')).toBe('COBOL-123');
    expect(qs({ q: '37.546.5', offset: 0, empty: '', absent: null })).toBe('q=37.546.5&offset=0');
  });
});
