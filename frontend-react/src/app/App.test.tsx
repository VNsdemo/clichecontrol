import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from './App.tsx';

const fakeUser = { id: 7, username: 'operador.teste', full_name: 'Operador Teste', role: 'operator' as const };
const fakePrefs = {
  theme: 'industrial-command', animation_intensity: 'subtle', glass_effects: false,
  accent_color: '#ffb020', primary_color: '#f97316', density: 'normal', visual_intensity: 'standard',
  gradients: false, motion_flair: false, background_effects: false,
};
const response = (body: unknown, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: { 'content-type': 'application/json' },
});

describe('fluxo de sessão e navegação React', () => {
  beforeEach(() => {
    window.history.replaceState({}, '', '/react#/dashboard');
    document.cookie = 'ccn_csrf=csrf-test; path=/';
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const path = String(input);
      if (path === '/api/csrf') return response({ ok: true });
      if (path === '/api/auth/me') return response({ detail: 'Sem sessão.' }, 401);
      if (path === '/api/auth/login') return response({ user: fakeUser, preferences: fakePrefs });
      if (path === '/api/auth/logout') return response({ ok: true });
      if (path === '/api/me/preferences' && init?.method === 'PUT') return response(JSON.parse(String(init.body || '{}')));
      if (path === '/api/dashboard') return response({ totals: {
        items: 1, cobols: 1, folders: 1, plates: 0, available: 0, unverified_plates: 0,
        review_plates: 0, open_defects: 0, item_states: {}, in_folder: 0, with_clicheria: 0, damaged: 0,
      }, recent_item_events: [], recent_movements: [] });
      return response({ items: [], total: 0, events: [], folders: [], plates: [] });
    }));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    document.cookie = 'ccn_csrf=; Max-Age=0; path=/';
  });

  it('entra, abre consulta e mantém a rota profunda no navegador', async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('heading', { name: 'Entrar' });
    await user.type(screen.getByLabelText('Usuário'), 'operador.teste');
    await user.type(screen.getByLabelText('Senha'), 'senha-isolada-de-teste');
    await user.click(screen.getByRole('button', { name: /entrar no clichê control/i }));
    await screen.findByRole('heading', { name: 'Visão geral' });

    await user.click(screen.getByRole('button', { name: 'Consulta operacional' }));
    await screen.findByText('Pesquisa por identidade técnica');
    expect(window.location.hash).toBe('#/consult');
  });

  it('limpa drawers e preferências da sessão quando a API informa expiração', async () => {
    render(<App />);
    await screen.findByRole('heading', { name: 'Entrar' });
    const user = userEvent.setup();
    await user.type(screen.getByLabelText('Usuário'), 'operador.teste');
    await user.type(screen.getByLabelText('Senha'), 'senha-isolada-de-teste');
    await user.click(screen.getByRole('button', { name: /entrar no clichê control/i }));
    await screen.findByRole('heading', { name: 'Visão geral' });
    window.dispatchEvent(new CustomEvent('cc:auth-expired'));
    await screen.findByRole('heading', { name: 'Entrar' });
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe('industrial-command'));
  });

  it('aplica a prévia do tema, permite cancelar e salva a escolha pelo endpoint da conta', async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('heading', { name: 'Entrar' });
    await user.type(screen.getByLabelText('Usuário'), 'operador.teste');
    await user.type(screen.getByLabelText('Senha'), 'senha-isolada-de-teste');
    await user.click(screen.getByRole('button', { name: /entrar no clichê control/i }));
    await screen.findByRole('heading', { name: 'Visão geral' });

    await user.click(screen.getByRole('button', { name: 'Preferências de Operador Teste' }));
    await screen.findByRole('heading', { name: 'Galeria de temas' });
    await user.click(screen.getByRole('button', { name: 'Clean Light' }));
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe('precision-light'));
    await user.click(screen.getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe('industrial-command'));

    await user.click(screen.getByRole('button', { name: 'Clean Light' }));
    await user.click(screen.getByRole('button', { name: 'Salvar preferências' }));
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe('precision-light'));
    const saveCall = vi.mocked(fetch).mock.calls.find(([url, init]) => String(url) === '/api/me/preferences' && init?.method === 'PUT');
    expect(JSON.parse(String(saveCall?.[1]?.body)).theme).toBe('precision-light');
  });
  it('recolhe a navegação no desktop sem desmontar o painel lateral', async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('heading', { name: 'Entrar' });
    await user.type(screen.getByLabelText('Usuário'), 'operador.teste');
    await user.type(screen.getByLabelText('Senha'), 'senha-isolada-de-teste');
    await user.click(screen.getByRole('button', { name: /entrar no clichê control/i }));
    await screen.findByRole('heading', { name: 'Visão geral' });

    const panel = document.querySelector('.cc-sidebar-panel');
    expect(panel).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Recolher menu' }));
    expect(document.querySelector('.cc-app')).toHaveClass('is-collapsed');
    expect(panel).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Expandir menu' }));
    expect(document.querySelector('.cc-app')).not.toHaveClass('is-collapsed');
  });

});
