# Visual Experience 3.1.1 — Hotfix de distribuição

A versão 3.1.1 corrige o pacote incremental 3.1, que omitiu `src/motion/context.tsx`. O arquivo exporta `MotionExperienceContext`, `MotionExperienceProfile` e `useMotionExperience`, importados pelo App, Dashboard e Appearance.

O atualizador inclui esse arquivo no manifesto, cria snapshot antes de substituí-lo e valida sua presença no pacote antes de copiar qualquer conteúdo. Em seguida executa typecheck, testes React e build Vite. Em falha, restaura o código e bundle anteriores.

Não há alteração de backend, banco, endpoints, migrações ou frontend vanilla.
