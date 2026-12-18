import React, { useMemo, useState } from 'react';
import { motion } from 'motion/react';
import { transitionFor } from '../../motion/system.ts';

const collator = new Intl.Collator('pt-BR', { numeric: true, sensitivity: 'base' });

function compareValues(a, b, key = '') {
  if (a == null && b == null) return 0;
  if (a == null) return 1;
  if (b == null) return -1;
  if (typeof a === 'number' && typeof b === 'number') return a - b;

  if (/(?:created|updated|date|_at)$/i.test(String(key))) {
    const aDate = Date.parse(a);
    const bDate = Date.parse(b);
    if (Number.isFinite(aDate) && Number.isFinite(bDate)) return aDate - bDate;
  }

  return collator.compare(String(a), String(b));
}

/**
 * Data table shared by all operational screens.
 * Sorting is intentionally limited to the rows currently loaded by the API.
 * It never claims to sort the entire server-side catalog.
 */
export default function DataTable({
  columns = [],
  rows = [],
  empty = 'Nenhum registro encontrado.',
  rowKey = 'id',
  label = 'Tabela de dados',
  initialSort = null,
  searchable = false,
  pageSize = 0,
  columnVisibility = false,
  onRowSelect = null,
}) {
  const [sort, setSort] = useState(initialSort);
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(0);
  const [hiddenColumns, setHiddenColumns] = useState(() => new Set());
  const [selectedRowKey, setSelectedRowKey] = useState(null);
  const visibleColumns = useMemo(
    () => columns.filter(column => column.visible !== false && !hiddenColumns.has(column.key)),
    [columns, hiddenColumns],
  );

  const filteredRows = useMemo(() => {
    const normalized = query.trim().toLocaleLowerCase('pt-BR');
    if (!normalized) return rows;
    return rows.filter(row => visibleColumns.some(column => {
      const value = row?.[column.key];
      return value !== null && value !== undefined && String(value).toLocaleLowerCase('pt-BR').includes(normalized);
    }));
  }, [rows, visibleColumns, query]);

  const sortedRows = useMemo(() => {
    if (!sort?.key) return filteredRows;
    const column = columns.find(item => item.key === sort.key);
    if (!column || column.sortable === false) return filteredRows;

    return filteredRows
      .map((row, index) => ({ row, index }))
      .sort((left, right) => {
        const leftValue = left.row?.[sort.key];
        const rightValue = right.row?.[sort.key];
        if (leftValue == null || rightValue == null) {
          if (leftValue == null && rightValue == null) return left.index - right.index;
          return leftValue == null ? 1 : -1;
        }
        const compared = compareValues(leftValue, rightValue, sort.key);
        return (sort.direction === 'desc' ? -compared : compared) || left.index - right.index;
      })
      .map(entry => entry.row);
  }, [filteredRows, columns, sort]);

  const effectivePageSize = Number.isFinite(pageSize) && pageSize > 0 ? Math.floor(pageSize) : 0;
  const pageCount = effectivePageSize ? Math.max(1, Math.ceil(sortedRows.length / effectivePageSize)) : 1;
  const currentPage = Math.min(page, pageCount - 1);
  const visibleRows = effectivePageSize
    ? sortedRows.slice(currentPage * effectivePageSize, (currentPage + 1) * effectivePageSize)
    : sortedRows;

  if (!rows?.length) {
    return (
      <div className="cc-empty" role="status">
        <span aria-hidden="true">∅</span>
        <strong>{empty}</strong>
        <p>Ajuste os filtros ou execute uma consulta para atualizar os resultados.</p>
      </div>
    );
  }

  function toggleSort(column) {
    if (column.sortable === false || !column.key) return;
    setSort(current => current?.key === column.key
      ? { key: column.key, direction: current.direction === 'asc' ? 'desc' : 'asc' }
      : { key: column.key, direction: 'asc' });
  }

  function toggleColumn(key) {
    setHiddenColumns(current => {
      const next = new Set(current);
      if (next.has(key)) next.delete(key);
      else if (visibleColumns.length > 1) next.add(key);
      return next;
    });
  }

  return (
    <div className="cc-table-region">
      {(searchable || columnVisibility) && <div className="cc-table-tools">
        {searchable && <label className="cc-table-filter">Filtrar registros carregados
          <input type="search" value={query} onChange={event => { setQuery(event.target.value); setPage(0); }} placeholder="Filtrar nesta página…" aria-label={`Filtrar registros carregados em ${label}`} />
        </label>}
        {columnVisibility && <details className="cc-column-visibility">
          <summary>Colunas</summary>
          <div role="group" aria-label={`Colunas visíveis em ${label}`}>
            {columns.map(column => <label key={column.key}>
              <input type="checkbox" checked={column.visible !== false && !hiddenColumns.has(column.key)} disabled={column.visible === false || (visibleColumns.length === 1 && !hiddenColumns.has(column.key))} onChange={() => toggleColumn(column.key)} />
              {column.label}
            </label>)}
          </div>
        </details>}
      </div>}
      {rows.length > 0 && !filteredRows.length && <div className="cc-empty" role="status"><span aria-hidden="true">⌕</span><strong>Nenhum registro corresponde ao filtro.</strong><p>O filtro considera somente os registros atualmente carregados.</p></div>}
      {!!filteredRows.length && <div className="cc-table-wrap" role="region" aria-label={label} tabIndex={0}>
      <table className="cc-table">
        <caption className="cc-sr-only">{label}. A ordenação, quando disponível, afeta somente os registros carregados nesta página.</caption>
        <thead>
          <tr>
            {visibleColumns.map(column => {
              const sample = rows.find(row => row?.[column.key] !== null && row?.[column.key] !== undefined)?.[column.key];
              const primitiveValue = ['string', 'number'].includes(typeof sample);
              const defaultSortable = primitiveValue && !['actions', 'action', 'details'].includes(String(column.key).toLowerCase());
              const canSort = column.sortable ?? defaultSortable;
              const active = sort?.key === column.key;
              const ariaSort = active ? (sort.direction === 'asc' ? 'ascending' : 'descending') : 'none';
              return (
                <th key={column.key} scope="col" aria-sort={canSort ? ariaSort : undefined}>
                  {canSort ? (
                    <button
                      type="button"
                      className={`cc-sort-button${active ? ' active' : ''}`}
                      onClick={() => toggleSort(column)}
                      title={`Ordenar ${column.label} nesta página`}
                    >
                      <span>{column.label}</span>
                      <span className="cc-sort-indicator" aria-hidden="true">{active ? (sort.direction === 'asc' ? '↑' : '↓') : '↕'}</span>
                    </button>
                  ) : column.label}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {visibleRows.map((row, index) => {
            const key = row[rowKey] ?? row.id ?? `${index}`;
            const selected = selectedRowKey === key;
            const cells = visibleColumns.map(column => (
              <td key={column.key} data-label={column.label}>
                {column.render ? column.render(row) : (row[column.key] ?? '—')}
              </td>
            ));
            const selectRow = event => {
              if (!onRowSelect || (event.target as HTMLElement | null)?.closest('button, a, input, select, textarea')) return;
              setSelectedRowKey(key);
              onRowSelect(row);
            };
            const keyboardSelect = event => {
              if (event.target === event.currentTarget && (event.key === 'Enter' || event.key === ' ') && onRowSelect) {
                event.preventDefault();
                setSelectedRowKey(key);
                onRowSelect(row);
              }
            };
            const rowProps = {
              key,
              tabIndex: onRowSelect ? 0 : undefined,
              'aria-selected': onRowSelect ? selected : undefined,
              'data-selected': selected,
              onClick: onRowSelect ? selectRow : undefined,
              onKeyDown: onRowSelect ? keyboardSelect : undefined,
            };
            return visibleRows.length <= 40
              ? <motion.tr {...rowProps} layout="position" transition={transitionFor('subtle')}>{cells}</motion.tr>
              : <tr {...rowProps}>{cells}</tr>;
          })}
        </tbody>
      </table>
      {!!(sort?.key || searchable || effectivePageSize) && <div className="cc-table-footnote">{sort?.key && 'Ordenação local dos registros carregados.'}{effectivePageSize > 0 && ` Página ${currentPage + 1} de ${pageCount} · ${sortedRows.length} registro(s) carregado(s).`}{searchable && ' A busca é local à página carregada.'}</div>}
      </div>}
      {effectivePageSize > 0 && filteredRows.length > effectivePageSize && <nav className="cc-pager" aria-label={`Paginação de ${label}`}>
        <span>{(currentPage * effectivePageSize + 1).toLocaleString('pt-BR')}–{Math.min((currentPage + 1) * effectivePageSize, filteredRows.length).toLocaleString('pt-BR')} de {filteredRows.length.toLocaleString('pt-BR')} carregados</span>
        <div>
          <button type="button" className="cc-btn secondary small" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>Anterior</button>
          <button type="button" className="cc-btn secondary small" disabled={currentPage >= pageCount - 1} onClick={() => setPage(currentPage + 1)}>Próxima</button>
        </div>
      </nav>}
    </div>
  );
}
