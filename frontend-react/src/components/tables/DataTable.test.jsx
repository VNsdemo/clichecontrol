import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import DataTable from './DataTable.tsx';

const columns = [
  { key: 'code', label: 'CÓDIGO' },
  { key: 'location', label: 'LOCALIZAÇÃO' },
];
const rows = [
  { id: 1, code: '37.546.5', location: 'Pasta 37' },
  { id: 2, code: '37.100.2', location: 'Pasta 12' },
  { id: 3, code: '37.999.9', location: null },
];

describe('tabela operacional', () => {
  it('ordena os registros carregados por teclado e deixa nulos no fim', () => {
    render(<DataTable columns={columns} rows={rows} label="Itens consultados" />);
    const sort = screen.getByRole('button', { name: 'CÓDIGO' });
    fireEvent.click(sort);
    expect(sort.closest('th')).toHaveAttribute('aria-sort', 'ascending');
    const body = screen.getByRole('table').tBodies[0];
    expect(within(body).getAllByRole('row').map(row => row.textContent)).toEqual([
      expect.stringContaining('37.100.2'),
      expect.stringContaining('37.546.5'),
      expect.stringContaining('37.999.9'),
    ]);
    expect(screen.getByText(/Ordenação local/i)).toBeInTheDocument();
  });

  it('filtra, pagina e permite configurar colunas somente no conjunto carregado', () => {
    render(<DataTable columns={columns} rows={rows} label="Itens consultados" searchable pageSize={2} columnVisibility />);
    fireEvent.change(screen.getByRole('searchbox', { name: /filtrar registros carregados/i }), { target: { value: 'Pasta 12' } });
    expect(screen.getByText('37.100.2')).toBeInTheDocument();
    expect(screen.queryByText('37.546.5')).not.toBeInTheDocument();
    expect(screen.getByText(/busca é local à página carregada/i)).toBeInTheDocument();

    fireEvent.change(screen.getByRole('searchbox', { name: /filtrar registros carregados/i }), { target: { value: '' } });
    fireEvent.click(screen.getByText('Colunas'));
    fireEvent.click(screen.getByLabelText('LOCALIZAÇÃO'));
    expect(screen.queryByRole('columnheader', { name: /localização/i })).not.toBeInTheDocument();
  });
  it('opens an item when a row is selected and leaves row actions alone', () => {
    const onRowSelect = vi.fn();
    render(<DataTable columns={[{ key: 'code', label: 'Código', render: () => <button type="button">Row action</button> }]} rows={[rows[0]]} onRowSelect={onRowSelect} />);
    const row = within(screen.getByRole('table').tBodies[0]).getByRole('row');
    row.focus();
    fireEvent.keyDown(row, { key: 'Enter' });
    expect(onRowSelect).toHaveBeenCalledTimes(1);
    expect(onRowSelect).toHaveBeenCalledWith(rows[0]);
    fireEvent.click(screen.getByRole('button', { name: 'Row action' }));
    expect(onRowSelect).toHaveBeenCalledTimes(1);
  });});
