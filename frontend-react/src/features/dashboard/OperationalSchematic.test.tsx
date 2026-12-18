import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import OperationalSchematic from './OperationalSchematic.tsx';

describe('OperationalSchematic', () => {
  it('renders only the operational totals supplied by the dashboard API', () => {
    render(<OperationalSchematic totals={{
      items: 13568,
      folders: 1294,
      plates: 30581,
      unverified_plates: 12,
      review_plates: 4,
    }} />);

    expect(screen.getByRole('heading', { name: 'Mapa do controle físico' })).toBeInTheDocument();
    expect(screen.getByText('13.568')).toBeInTheDocument();
    expect(screen.getByText('1.294')).toBeInTheDocument();
    expect(screen.getByText('30.581')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('4')).toBeInTheDocument();
    expect(screen.getByText(/presença física da placa só é confirmada após a conferência/i)).toBeInTheDocument();
  });

  it('renders safe zero values when an API metric is absent', () => {
    render(<OperationalSchematic totals={{}} />);
    expect(screen.getAllByText('0')).toHaveLength(5);
  });
});
