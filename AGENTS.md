# AGENTS.md — Guia para agentes de IA e colaboradores

> Este arquivo reúne o **contexto mínimo e obrigatório** para trabalhar no projeto AtenaAI com segurança e eficiência. Leia antes de editar código.

## 1. Visão geral em 30 segundos

- **Frontend**: Next.js 16 (App Router) + React 19 + TypeScript + Tailwind + Zustand/SWR — em `frontend/`.
- **Backend**: FastAPI + SQLAlchemy 2 + Pydantic 2 + OpenAI — em `backend/`. Banco: PostgreSQL (prod) / SQLite (dev).
- **Deploy**: backend no Railway, frontend na Vercel. CI no GitHub Actions.
- **Produtos**: chat com IA (streaming SSE), salas de aula, chat de grupo (WebSocket), perfis/avatars, relatórios pedagógicos, notificações, chat público para visitantes.

## 2. Regras de ouro

1. **Nunca exponha segredos** — não imprima, logue ou commite `OPENAI_API_KEY`, `SECRET_KEY`, `DATABASE_URL` (credenciais) ou tokens. O `config.py` já removeu o bloco de DEBUG que vazava chaves.
2. **Sempre use `getenv_railway()`** (em `backend/app/core/config.py`) para ler env vars — o Railway pode salvar chaves com `\n` no final (ex.: `"OPENAI_API_KEY\n"`).
3. **Nunca use `Base.metadata.create_all()` em produção.** O schema é gerenciado por **Alembic** (`backend/alembic/`). Para backfill/seed use **data migrations** em `backend/app/database/data_migrations/` (aplicadas automaticamente no startup).
4. **Mudanças de schema** = migration Alembic **+** (se necessário) data migration. Valide com Postgres, não só SQLite.
5. **Respeite os pinos de versão** — `backend/requirements.txt` é todo pinado (`==`). Atualize DE PROPÓSITO e rode os testes; o CI (pip-audit) avisa sobre CVEs.
6. **Menor correção possível** — o projeto prioriza patches pequenos e localizados. Não refatore sem necessidade.
7. **Código temporário de performance**: arquivo `backend/app/core/perf.py` e blocos `# TEMP-PERF (remover)` são **instrumentação observacional** — NÃO otimize/não altere o comportamento; apenas observe. Kill switch: `PERF_INSTRUMENTATION=0`.

## 3. Onde as coisas moram

### Backend (`backend/app/`)

| Pasta | Conteúdo |
|-------|----------|
| `core/` | `config.py` (config/validação/env), `security.py` (JWT), `middleware.py` (rate limit, CSRF, headers), `prompts.py` + `prompt_security.py` (system prompt), `exceptions.py`, `logger.py`, `perf.py` (**temporário**) |
| `routes/` | Rotas FastAPI — prefixo global `/api/v1` (definido em `main.py`) |
| `models/` | Modelos SQLAlchemy (`users`, `conversations`, `messages`, `classrooms`, `classroom_members`, `group_messages`, `student_reports`, `notifications`, `guest_chat_usage`) |
| `schemas/` | Schemas Pydantic (request/response) |
| `services/` | Lógica de negócio: `ai_service.py`, `chat_service.py`, `memory_service.py`, `report_service.py`, `file_service.py`, `guest_limits.py`, `websocket_manager.py` |
| `database/` | Engine/sessão (`database.py`), `bootstrap.py` (SQL de colunas ausentes), `data_migrations/` |
| `utilities/` | Helpers: `interests.py`, `prompt_builder.py`, `classroom_code.py`, `data_purge.py` |

### Frontend (`frontend/`)

| Pasta | Conteúdo |
|-------|----------|
| `app/` | Páginas (App Router): `(public)/chat`, `(public)/about`, `(protected)/scholar`, `(protected)/teacher` + **route handlers** `/api/*` (proxy para o backend) |
| `features/` | Módulos por domínio (`chat`, `auth`, `classrooms`, `conversations`, `student`, `teacher`, ...) |
| `components/` + `shared/ui/` | Componentes reutilizáveis |
| `lib/` | `api/` (client, `stream-chat.ts`), `server/proxy.ts` (**proxy universal**), `contexts/AuthContext.tsx`, `hooks/` (inclui `useAppUI.ts` = `useUIStore`), `types/`, `utils/` |
| `stores/` | Zustand stores: `useChatStore`, `useToastStore` + re-export de `useUIStore` (de `lib/hooks/useAppUI.ts`) |
| `public/i18n/` | Traduções (`pt-BR.json`) |

## 4. Fluxo de requisição (importante para agentes)

```
Navegador → /api/* (Next.js route handler) → proxy(req, path) → backend /api/v1/*
```

- `frontend/lib/server/proxy.ts` repassa cookies (HttpOnly), Authorization, `X-Forwarded-For` e Set-Cookie.
- Streaming: `proxyStream()` encaminha SSE via `TransformStream` (não use `backendRes.body` direto no `NextResponse` — quebra no runtime Node).
- WebSocket (group-chat) é **direto** ao backend (`NEXT_PUBLIC_WS_URL`), não passa pelo proxy.

## 5. Banco de dados

- **Dev local sem Docker**: SQLite em `backend/database.db` (não commitar alterações de dados).
- **Docker/Produção**: PostgreSQL. A `DATABASE_URL` é resolvida em `config.py` (aceita `postgres://`, monta de `PGHOST/PGUSER/...`/`POSTGRES_URL` do Railway).
- Migrations Alembic: `cd backend && alembic upgrade head`. Data migrations rodam automaticamente no startup (`apply_pending_data_migrations`).

## 6. Comandos essenciais

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
python tests/test_security_changes.py        # suite de segurança (V1-V12)
alembic upgrade head                          # migrations de schema

# Frontend
cd frontend
npm install
npm run dev                                   # http://localhost:3000
npx tsc --noEmit                              # typecheck
npm run build                                 # build de produção

# Docker (raiz)
make setup / make up / make logs / make health / make migrate
# Windows PowerShell: .\docker.ps1 <comando>
```

## 7. Armadilhas conhecidas (leia antes de mexer)

- **`os.getenv()` no lugar de `getenv_railway()`** em produção → variável lida como `None` (bug do `\n` do Railway).
- **`create_all()` em produção** → concorrência multi-worker cria ENUM duplicado (`pg_type_typname_nsp_index`). Usar Alembic.
- **Caminho de avatares**: usar `UPLOAD_DIR` de `config.py` (`backend/uploads/`), NUNCA `BASE_DIR/"backend"/"storage"/"avatars"` (resolve para `/backend/...` no container e dá `PermissionError`).
- **Streaming via proxy**: repassar `backendRes.body` direto lança `Cannot read private member #state` no Node — usar `TransformStream`.
- **CORS**: origens novas (ex.: novo domínio Vercel) precisam entrar em `CORS_ORIGINS` no Railway. Frontend `next.config.js` CSP também referencia `NEXT_PUBLIC_API_URL`.
- **Rate limit por IP atrás de proxy**: o backend só confia em `X-Forwarded-For` se o peer estiver em `TRUSTED_PROXY_IPS`. Para visitantes o limite usa cookie assinado `guest_id` (não IP).
- **Tokens**: refresh token (14 d) > access token (8 h). Logout incrementa `token_version` do usuário → invalida todos os refresh tokens anteriores.
- **Docs da API**: desabilitadas em produção (`docs_url=None`). Em dev, Swagger em `/docs`.

## 8. Checklist antes de finalizar

- [ ] Fiz a menor mudança possível e localizada
- [ ] Não vazei segredos (logs, mensagens de erro, commits)
- [ ] Usei `getenv_railway()` para qualquer env var nova
- [ ] Se mudei schema: criei migration Alembic e/ou data migration, validei em Postgres
- [ ] Se mudei fluxo de auth/avatar/chat/streaming: validei no browser e no backend
- [ ] Backend: `python tests/test_security_changes.py` passando
- [ ] Frontend: `npx tsc --noEmit` e `npm run build` sem erros
- [ ] Atualizei a documentação relevante (`docs/`), se o fluxo mudou

## 9. Leitura recomendada (em ordem)

1. [docs/README.md](docs/README.md)
2. [docs/01-project-overview.md](docs/01-project-overview.md)
3. [docs/02-architecture.md](docs/02-architecture.md)
4. [docs/07-data-model.md](docs/07-data-model.md)
5. [docs/08-ai-chat-pipeline.md](docs/08-ai-chat-pipeline.md)
6. [docs/04-known-issues-and-guidelines.md](docs/04-known-issues-and-guidelines.md)
7. [API_ENDPOINTS.md](API_ENDPOINTS.md)

