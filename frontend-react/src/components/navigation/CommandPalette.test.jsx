import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import CommandPalette from './CommandPalette.tsx';

const groups = [{ group: 'OPERAÇÃO', items: [
  { id: 'folders', label: 'Pastas e jogos', icon: '▤' },
  { id: 'consult', label: 'Consulta operacional', icon: '⌕' },
] }];

describe('paleta de comandos', () => {
  it('navega por teclado e executa uma seção selecionada', () => {
    const onNavigate = vi.fn();
    render(<CommandPalette open groups={groups} onClose={vi.fn()} onNavigate={onNavigate} onSearch={vi.fn()} />);
    const dialog = screen.getByRole('dialog');
    fireEvent.keyDown(dialog, { key: 'ArrowDown' });
    fireEvent.keyDown(dialog, { key: 'Enter' });
    expect(onNavigate).toHaveBeenCalledWith('consult');
  });

  it('encaminha um código digitado para a consulta operacional', () => {
    const onSearch = vi.fn();
    render(<CommandPalette open groups={groups} onClose={vi.fn()} onNavigate={vi.fn()} onSearch={onSearch} />);
    fireEvent.change(screen.getByRole('textbox'), { target: { value: '37.546.5' } });
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Enter' });
    expect(onSearch).toHaveBeenCalledWith('37.546.5');
  });
});
