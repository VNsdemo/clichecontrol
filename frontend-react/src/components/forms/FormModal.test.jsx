import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import FormModal from './FormModal.tsx';

describe('formulário controlado', () => {
  it('exibe falha de gravação dentro do diálogo e avisa o operador', async () => {
    const onToast = vi.fn();
    const onSubmit = vi.fn().mockRejectedValue(new Error('A API recusou a correção.'));
    render(<FormModal
      config={{ title: 'Corrigir item', fields: [{ name: 'reason', label: 'Justificativa', required: true }], initial: { reason: 'Revisão técnica' }, onSubmit }}
      onClose={vi.fn()}
      onToast={onToast}
    />);

    fireEvent.click(screen.getByRole('button', { name: 'Confirmar' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('A API recusou a correção.');
    expect(onToast).toHaveBeenCalledWith('A API recusou a correção.', 'error');
    expect(onSubmit).toHaveBeenCalledWith({ reason: 'Revisão técnica' });
  });
});
