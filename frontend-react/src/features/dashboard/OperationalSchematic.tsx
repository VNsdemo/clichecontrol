import React from 'react';

type Totals = Record<string, unknown>;

type Stage = {
  key: string;
  index: string;
  label: string;
  detail: string;
};

const stages: Stage[] = [
  { key: 'items', index: '01', label: 'CÓDIGO DO ITEM', detail: 'Código e COBOL no catálogo' },
  { key: 'folders', index: '02', label: 'PASTA / ENDEREÇO', detail: 'Jogos e localizações cadastradas' },
  { key: 'plates', index: '03', label: 'PLACA FÍSICA', detail: 'Unidades identificadas no sistema' },
  { key: 'unverified_plates', index: '04', label: 'CONFERÊNCIA', detail: 'Placas aguardando validação física' },
  { key: 'review_plates', index: '05', label: 'REVISÃO', detail: 'Placas com pendência de análise' },
];

const numberFormat = new Intl.NumberFormat('pt-BR');

function formatTotal(value: unknown): string {
  const parsed = Number(value ?? 0);
  return numberFormat.format(Number.isFinite(parsed) ? parsed : 0);
}

/**
 * Data-driven operational map.
 * Values come directly from /api/dashboard; this component intentionally
 * contains no simulated counters, timers, or assumptions about presses.
 */
export default function OperationalSchematic({ totals }: { totals: Totals }) {
  return (
    <section className="cld-blueprint-map" aria-labelledby="cld-blueprint-title">
      <header className="cld-blueprint-head">
        <div>
          <span className="cld-blueprint-kicker">DESENHO OPERACIONAL · PP PRINT</span>
          <h2 id="cld-blueprint-title">Mapa do controle físico</h2>
          <p>Relação entre identidade do item, localização, placas e validações.</p>
        </div>
        <span className="cld-blueprint-revision">LEITURA DA API</span>
      </header>

      <div className="cld-blueprint-grid">
        {stages.map((stage) => (
          <article className="cld-blueprint-node" key={stage.key}>
            <div className="cld-blueprint-node-head">
              <span className="cld-blueprint-index">{stage.index}</span>
              <span>{stage.label}</span>
            </div>
            <strong>{formatTotal(totals[stage.key])}</strong>
            <p>{stage.detail}</p>
          </article>
        ))}
      </div>

      <footer className="cld-blueprint-foot">
        <span className="cld-blueprint-foot-mark" aria-hidden="true">ⓘ</span>
        <p>
          Endereço cadastrado é uma referência operacional. A presença física da placa
          só é confirmada após a conferência.
        </p>
        <span className="cld-blueprint-foot-source">FONTE · ESTOQUE ATUAL</span>
      </footer>
    </section>
  );
}
