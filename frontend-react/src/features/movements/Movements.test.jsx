import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import Movements from './Movements.tsx';

describe('reenvio idempotente de movimentações', () => {
  it('reutiliza a chave quando o primeiro resultado se perde na rede', async () => {
    const toast = vi.fn();
    const apiCall = vi.fn(async (path) => {
      if (path === '/api/folders?limit=200') return { folders: [{ id: 8, address: 'D/4', sequence_number: 3031, codes: [{ code: '375465' }] }] };
      if (path.startsWith('/api/plates?')) return { plates: [{ id: 15, plate_code: '30540.01.01', is_available: true, custody: 'in_folder', color: 'Azul' }] };
      if (path === '/api/operations/batch') {
        const attempts = apiCall.mock.calls.filter(([url]) => url === path).length;
        if (attempts === 1) throw Object.assign(new Error('Conexão interrompida.'), { status: 0 });
        return { moved_count: 1, excluded_count: 0, op_number: 'OP-42', replayed: true };
      }
      throw new Error(`Endpoint inesperado: ${path}`);
    });

    render(<Movements apiCall={apiCall} toast={toast} />);
    await screen.findByRole('option', { name: /D\/4/ });
    fireEvent.change(screen.getByLabelText('Pasta / jogo'), { target: { value: '8' } });
    await waitFor(() => expect(apiCall).toHaveBeenCalledWith('/api/plates?folder_id=8&limit=500', expect.objectContaining({ signal: expect.any(AbortSignal) })));
    fireEvent.click(screen.getByRole('button', { name: /confirmar movimentação/i }));
    await screen.findByRole('alert');

    fireEvent.click(screen.getByRole('button', { name: /reenviar mesma movimentação/i }));
    await waitFor(() => expect(apiCall.mock.calls.filter(([url]) => url === '/api/operations/batch')).toHaveLength(2));
    const requests = apiCall.mock.calls.filter(([url]) => url === '/api/operations/batch').map(([, options]) => options.body);
    expect(requests[0].idempotency_key).toBeTruthy();
    expect(requests[1].idempotency_key).toBe(requests[0].idempotency_key);
    expect(toast).toHaveBeenCalledWith(expect.stringContaining('Movimentação já confirmada'));
  });
});
