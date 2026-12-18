# Liquid Glass Dual 3.1.0 — relatório técnico

## Entrega
- Alternância entre duas interpretações: `ios26` e `tahoe`.
- Seletor na tela Preferências > Aparência.
- Persistência local por navegador (`localStorage`, chave `cc-liquid-glass-style`).
- `data-glass-style` no elemento raiz para troca imediata dos tokens e superfícies.
- Mantida a camada de refração SVG/Canvas existente, incluindo três passagens RGB e brilho especular.
- Estilos próprios para fundo, superfícies de navegação, botões, campos, painéis e previews do seletor.

## Segurança e escopo
- Sem alterações em backend, endpoints, modelos, banco de dados ou dados de produção.
- O instalador aceita exclusivamente backend `4.8.2` e frontend `3.0.0`.
- Backup dos arquivos substituídos e do bundle `app/static/react-comparativo`.
- Rollback automático se typecheck, testes ou build falharem.

## Verificação
O pacote deve ser validado no ambiente de destino pelo instalador. Não declarar typecheck, testes ou build como aprovados antes de sua execução no projeto local com as dependências instaladas.
