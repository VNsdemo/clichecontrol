# Clichê Control — React Experience 2.0

O documento de arquitetura, cobertura, instalação, segurança e homologação da experiência atual está em [REACT_EXPERIENCE_2_0.md](REACT_EXPERIENCE_2_0.md). A auditoria técnica está em [AUDITORIA_TECNICA_REACT_2_0.md](AUDITORIA_TECNICA_REACT_2_0.md).

A interface React é servida em `/react`, com assets em `/react-assets/`. A SPA vanilla permanece em `/`; o backend segue na versão `4.8.2`. Não houve promoção automática nem migração de banco.

O instalador incremental atual é `UPGRADE_REACT_EXPERIENCE_2_0.ps1`. Execute-o de uma pasta temporária com `-ProjectRoot` apontando para uma instalação `4.8.2`. Ele cria snapshot da fonte e do bundle anteriores, copia o manifesto React, compila e verifica os assets. Consulte o documento da experiência 2.0 para o rollback e as limitações.

## Histórico

A experiência React 1.0/1.1 foi uma etapa de comparação paralela. Os scripts e instruções antigos dessa fase não representam o pacote 2.0. Use somente o atualizador React 2.0 descrito acima.