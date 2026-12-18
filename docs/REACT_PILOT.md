# Piloto React — Clichê Control 4.8.2

## Objetivo

Adicionar uma segunda interface, experimental e isolada, sem substituir a SPA vanilla atual. A página original continua em `/`; o piloto fica em `/react-pilot` após a compilação.

## Arquitetura

- **Backend:** FastAPI atual, sem alteração de regras de negócio.
- **Sessão:** os mesmos cookies `ccn_session` e `ccn_csrf`; não há login paralelo.
- **Dados:** endpoints existentes e somente leitura para o piloto:
  - `GET /api/csrf`
  - `GET /api/auth/me`
  - `POST /api/auth/login` e `POST /api/auth/logout` (somente autenticação)
  - `GET /api/dashboard`
  - `GET /api/catalog/lookup`
  - `GET /api/items/{code}/movements`
- **Frontend:** React + Vite + Motion for React, fontes em `frontend-react/`.
- **Build:** `BUILD_REACT_PILOT.ps1` gera os arquivos em `app/static/react-pilot/`; assets são servidos em `/react-pilot-assets/assets/`; o FastAPI monta a raiz do build para preservar o caminho gerado pelo Vite.
- **Persistência:** nenhuma tabela, coluna ou migração nova. A interface não chama endpoints de escrita de itens, pastas, placas ou movimentações.

## Requisitos de build

Vite 8 requer Node.js 20.19+ ou 22.12+. A estação precisa de acesso ao npm registry durante a primeira instalação das dependências. Depois da compilação, o navegador carrega assets locais do próprio FastAPI; não há CDN ou dependência de serviços externos em tempo de operação.

Na raiz do projeto:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\BUILD_REACT_PILOT.ps1
```

Após a conclusão, reinicie o Clichê Control e acesse:

- Interface estável: `http://127.0.0.1:8000/`
- Piloto React: `http://127.0.0.1:8000/react-pilot`

O servidor Vite de desenvolvimento pode ser iniciado dentro de `frontend-react/` com `npm install` e `npm run dev`. O proxy local encaminha `/api`, `/static` e `/health` para `http://127.0.0.1:8000`.

## Escopo funcional do piloto 0.1

- Login e logout pela sessão FastAPI existente.
- Preferências visuais aplicadas a partir de `/api/auth/me`.
- Dashboard com indicadores e movimentações recentes.
- Consulta operacional por código do item, COBOL, impressão, GAR, descrição e pasta.
- Paginação dos resultados.
- Ficha de leitura com referências técnicas, localização e histórico de movimentações.
- Navegação mobile, busca rápida por `Ctrl+K`, Escape e foco controlado no painel de detalhes.

Pastas, placas, movimentações e administração permanecem na interface estável. O piloto não deve ser considerado substituto integral nem colocado como tela padrão antes da homologação dos operadores.

## Roteiro de homologação

1. Acessar `/react-pilot` com uma conta de operador e outra administrativa.
2. Conferir se ambos respeitam exatamente as permissões do backend.
3. Pesquisar um código de item conhecido e comparar descrição, COBOL, impressão, GAR, pasta e localização com a interface estável.
4. Abrir o histórico de um item com movimentações conhecidas e comparar datas, OP, estado e responsável.
5. Testar termo sem resultado, código parcial, paginação, erro de API e sessão expirada.
6. Testar viewport desktop, tablet e celular; conferir navegação, rolagem, sidebar e painel de detalhes.
7. Confirmar que login/logout funcionam e que o piloto não oferece botões de gravação operacional.
8. Repetir em ambiente de homologação com cópia de banco e sem abrir o banco de produção para testes automatizados.

## Estratégia de migração

Migrar somente uma área por vez. Para cada módulo: mapear endpoints e permissões existentes, reproduzir os fluxos de leitura, implementar operações de escrita apenas depois de auditoria da API, testar com banco isolado e homologar com operadores. A interface estável continua disponível como fallback até todos os módulos serem homologados.
