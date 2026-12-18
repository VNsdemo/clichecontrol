import React, { useEffect, useRef, useState } from 'react';
import { fmtCode } from '../../services/api.ts';
import { Button, Empty, PageTitle, Panel } from '../../components/ui/index.tsx';

function newIdempotencyKey() {
  return globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export default function Movements({ apiCall, toast }) {
  const [q, setQ] = useState('');
  const [folders, setFolders] = useState([]);
  const [folderId, setFolderId] = useState('');
  const [action, setAction] = useState('withdrawal');
  const [mode, setMode] = useState('all');
  const [op, setOp] = useState('');
  const [notes, setNotes] = useState('');
  const [plates, setPlates] = useState([]);
  const [selected, setSelected] = useState([]);
  const [busy, setBusy] = useState(false);
  const [retryPending, setRetryPending] = useState(false);
  const idempotencyKey = useRef('');
  const pendingFingerprint = useRef('');

  useEffect(() => {
    const controller = new AbortController();
    apiCall('/api/folders?limit=200', { signal: controller.signal })
      .then(data => setFolders(data.folders || []))
      .catch(error => { if (error.name !== 'AbortError') toast(error.message, 'error'); });
    return () => controller.abort();
  }, [apiCall, toast]);

  useEffect(() => {
    if (!folderId) {
      setPlates([]);
      setSelected([]);
      return undefined;
    }
    const controller = new AbortController();
    apiCall(`/api/plates?folder_id=${folderId}&limit=500`, { signal: controller.signal })
      .then(data => {
        setPlates(data.plates || []);
        setSelected([]);
      })
      .catch(error => { if (error.name !== 'AbortError') toast(error.message, 'error'); });
    return () => controller.abort();
  }, [apiCall, folderId, toast]);

  const eligible = plates.filter(plate => plate.is_available && plate.custody === (action === 'withdrawal' ? 'in_folder' : 'with_clicheria'));

  async function submit(event) {
    event.preventDefault();
    if (!folderId) {
      toast('Selecione uma pasta.', 'error');
      return;
    }

    const payload = {
      folder_id: Number(folderId),
      action,
      op_number: op || null,
      selection_mode: mode,
      plate_ids: mode === 'selected' ? selected : [],
      notes: notes || null,
    };
    const fingerprint = JSON.stringify(payload);
    if (retryPending && fingerprint !== pendingFingerprint.current) {
      toast('A tentativa anterior ainda não foi confirmada. Reenvie sem alterar os campos para consultar o mesmo resultado; confira o histórico antes de iniciar outra movimentação.', 'error');
      return;
    }

    if (!idempotencyKey.current) idempotencyKey.current = newIdempotencyKey();
    setBusy(true);
    try {
      let result;
      try {
        result = await apiCall('/api/operations/batch', {
          method: 'POST',
          body: { ...payload, idempotency_key: idempotencyKey.current },
        });
      } catch (error) {
        const status = Number(error?.status || 0);
        if (status === 0 || status >= 500) {
          pendingFingerprint.current = fingerprint;
          setRetryPending(true);
        } else {
          idempotencyKey.current = '';
          pendingFingerprint.current = '';
          setRetryPending(false);
        }
        toast(error.message || 'Não foi possível confirmar a movimentação.', 'error');
        return;
      }

      idempotencyKey.current = '';
      pendingFingerprint.current = '';
      setRetryPending(false);
      toast(result.replayed
        ? `Movimentação já confirmada: ${result.moved_count} placa(s). OP ${result.op_number || '—'}.`
        : `${result.moved_count} placa(s) movimentada(s); ${result.excluded_count} fora do critério. OP ${result.op_number || '—'}.`);
      setOp('');
      setNotes('');
      setMode('all');
      setSelected([]);

      try {
        const refreshed = await apiCall(`/api/plates?folder_id=${folderId}&limit=500`);
        setPlates(refreshed.plates || []);
      } catch (error) {
        toast(`Movimentação registrada, mas a lista não foi atualizada: ${error.message}`, 'error');
      }
    } finally {
      setBusy(false);
    }
  }

  return <>
    <PageTitle view="movements" />
    <div className="cc-two-col">
      <Panel title="Registrar operação" sub="Identifique o jogo e registre a OP quando necessário.">
        <form className="cc-form-stack" onSubmit={submit}>
          {retryPending && <div className="cc-banner warning" role="alert">
            A resposta da tentativa anterior não chegou. Os campos estão bloqueados para preservar a mesma solicitação. Reenvie para obter a confirmação sem duplicar o lote.
          </div>}
          <fieldset className="cc-movement-controls" disabled={busy || retryPending}>
            <label className="cc-field">
              <span>Localizar pasta por código ou endereço</span>
              <input value={q} onChange={event => setQ(event.target.value)} placeholder="Ex.: código de item, 3031, D/4" />
            </label>
            <label className="cc-field">
              <span>Pasta / jogo</span>
              <select required value={folderId} onChange={event => setFolderId(event.target.value)}>
                <option value="">Selecione a pasta</option>
                {folders.filter(folder => !q || `${folder.address} ${folder.sequence_number} ${folder.codes.map(code => code.code).join(' ')}`.toLowerCase().includes(q.toLowerCase())).map(folder => (
                  <option key={folder.id} value={folder.id}>{folder.address} · {folder.codes.map(code => fmtCode(code.code)).join(', ')}</option>
                ))}
              </select>
            </label>
            <div className="cc-form-grid">
              <label className="cc-field"><span>Operação</span>
                <select value={action} onChange={event => setAction(event.target.value)}>
                  <option value="withdrawal">Retirada → Clicheria</option>
                  <option value="return">Retorno → pasta</option>
                </select>
              </label>
              <label className="cc-field"><span>OP (opcional)</span><input value={op} onChange={event => setOp(event.target.value)} maxLength={40} placeholder="Ordem de produção" /></label>
            </div>
            <label className="cc-field"><span>Seleção de placas</span>
              <select value={mode} onChange={event => setMode(event.target.value)}>
                <option value="all">Tudo de uma vez (padrão)</option>
                <option value="selected">Selecionar placas específicas</option>
              </select>
            </label>
            {mode === 'selected' && <div className="cc-select-list">
              <div className="cc-check-head"><strong>{eligible.length} placa(s) elegível(is)</strong><Button size="small" onClick={() => setSelected(eligible.map(plate => plate.id))}>Selecionar todas</Button></div>
              {eligible.map(plate => <label key={plate.id}>
                <input type="checkbox" checked={selected.includes(plate.id)} onChange={event => setSelected(current => event.target.checked ? [...current, plate.id] : current.filter(id => id !== plate.id))} />
                <span><b className="cc-mono">{plate.plate_code}</b><small>{plate.color} · {plate.folder_address || '—'}</small></span>
              </label>)}
              {!eligible.length && <Empty title="Nenhuma placa elegível" />}
            </div>}
            <label className="cc-field"><span>Observação (opcional)</span><textarea rows={3} value={notes} onChange={event => setNotes(event.target.value)} placeholder="Informações complementares da operação" /></label>
          </fieldset>
          <Button type="submit" variant="primary" disabled={busy}>{busy ? 'Registrando…' : retryPending ? 'Reenviar mesma movimentação →' : 'Confirmar movimentação →'}</Button>
        </form>
      </Panel>
      <Panel title="Regras operacionais" sub="Ação registrada e auditada pelo backend">
        <div className="cc-rule-list">
          <div><span>Retirada</span><strong>Na pasta → Clicheria</strong></div>
          <div><span>Retorno</span><strong>Clicheria → pasta</strong></div>
          <div><span>Disponibilidade</span><strong>Não muda com a movimentação</strong></div>
          <div><span>Seleção padrão</span><strong>Todas as placas elegíveis</strong></div>
          <div><span>OP</span><strong>Vinculada ao lote e histórico</strong></div>
        </div>
        <div className="cc-note"><b>!</b><span>Dano é tratado separadamente e torna a placa indisponível. Retirada e retorno alteram somente a custódia.</span></div>
      </Panel>
    </div>
  </>;
}
