# Migração do Clichê Control 2.3.2

## O que pode ser migrado com confiança

A análise do banco recebido mostrou um catálogo técnico grande (itens, placas e relações código–placa), mas as tabelas de pastas, grupos e custódias físicas estavam vazias. Por isso, a migração automatizada importa apenas:

- códigos e metadados técnicos de item;
- identificadores técnicos de placas;
- relações entre placas e códigos, com posição, cor e Pantone quando disponíveis;
- indicação de localização externa que já venha registrada nas referências antigas.

## O que não é migrado como verdade física

- número de pasta, armário e gaveta;
- custódia atual na Clicheria;
- disponibilidade confirmada por inspeção;
- histórico de movimentação físico não existente/confirmado na origem.

Esses dados devem ser levantados e confirmados com as placas físicas. O sistema marca referências com cor ausente/divergente como pendência de revisão. O processo não cria endereços ou estados fictícios.

## Comando

```powershell
python -m app.cli import-legacy-catalog --source "C:\backup\ClicheControl-2.3.2\cliche_control.db"
```

A fonte é aberta em modo somente leitura. A operação pode ser repetida sem duplicar códigos, placas ou vínculos existentes. Placas técnicas migradas ficam `Sem conferência` (`unverified`), mesmo que aparecessem como disponíveis no banco antigo; o cadastro anterior não comprova condição/localização física atual. Faça backup do banco destino antes de executar.
