# Arquitetura do sistema

## Arquitetura geral

A aplicação segue uma separação clara entre:
- frontend: renderização, estado de UI e integração com a API (Next.js)
- backend: autenticação, regras de negócio, IA e persistência (FastAPI)
- storage: arquivos de avatar em `backend/uploads/` (servidos em `/uploads`)

Toda chamada HTTP do navegador passa por **route handlers do Next.js** (`frontend/app/api/*`) que fazem proxy para o backend (`/api/v1/*`). WebSocket (group-chat) e avatares usam o backend diretamente.

## Frontend

### Padrões principais
- App Router do Next.js com rotas em `frontend/app`: `(public)/chat`, `(public)/about`, `(protected)/scholar`, `(protected)/teacher`
- componentes em TypeScript, organizados por feature em `frontend/features/`
- UI base reutilizável em `frontend/shared/ui/` e `frontend/components/`
- estado global com Zustand em `frontend/stores/` (1 domínio = 1 store)
- data fetching com SWR + actions centralizadas (`features/conversations/actions/conversationActions.ts`)
- autenticação via `AuthContext` (`frontend/lib/contexts/AuthContext.tsx`) e cookies HttpOnly
- i18n em `frontend/public/i18n/pt-BR.json`

### Integração com o backend (proxy)
- `frontend/lib/server/proxy.ts` — `proxy(req, path)` repassa cookies, `Authorization`, `X-Forwarded-For` e `Set-Cookie`; trata redirects 307/308 com segurança (mesmo origin)
- `frontend/lib/server/proxy.ts::proxyStream` — encaminha SSE via `TransformStream` (necessário no runtime Node)
- `frontend/lib/api/stream-chat.ts` — `consumeStreamChat()` para consumir o streaming no navegador

## Backend

### Camadas (`backend/app/`)
- `routes/` — rotas FastAPI (prefixo global `/api/v1` definido em `main.py`): `auth`, `chat`, `conversations`, `classrooms`, `teacher`, `admin`, `notifications`, `group-chat`, `users`
- `core/` — `config.py` (config/validação/env com `getenv_railway`), `security.py` (JWT), `middleware.py` (logging, rate limit, security headers, CSRF), `prompts.py`/`prompt_security.py`, `exceptions.py`, `logger.py`, `perf.py` (**temporário — TEMP-PERF**)
- `models/` — modelos SQLAlchemy (`users`, `conversations`, `messages`, `classrooms`, `classroom_members`, `group_messages`, `student_reports`, `notifications`, `guest_chat_usage`)
- `schemas/` — schemas Pydantic
- `services/` — `ai_service.py`, `chat_service.py`, `memory_service.py`, `report_service.py`, `file_service.py`, `guest_limits.py`, `websocket_manager.py`
- `database/` — engine/sessão (`database.py`), `bootstrap.py` (SQL idempotente para colunas ausentes), `data_migrations/` (aplicadas no startup)
- `utilities/` — `interests.py`, `prompt_builder.py`, `classroom_code.py`, `data_purge.py`

### Banco de dados
- Schema versionado por **Alembic** (`backend/alembic/versions/`). Em produção **não** usar `create_all()` — concorrência multi-worker quebra com ENUM duplicado.
- `DATABASE_URL` resolvida em `config.py` (aceita `postgres://`→`postgresql://`, monta de `PGHOST/PGUSER/...`/`POSTGRES_URL` do Railway).
- Data migrations (`data_migrations/`) rodam automaticamente no startup (`apply_pending_data_migrations`).
- Dev local sem Docker: SQLite em `backend/database.db`.

### Middlewares (ordem de execução em `main.py`)
1. `CORSMiddleware` (mais externo)
2. `GZipMiddleware`
3. `LoggingMiddleware`
4. `RateLimitMiddleware` (100 req/min; limite diário de visitantes via `guest_chat_usage`)
5. `SecurityHeadersMiddleware`
6. `CSRFProtectionMiddleware` (mais interno — bloqueia mutação antes do endpoint)
7. `PerfMiddleware` (**temporário — TEMP-PERF**)

### Fluxo de avatar
- upload: `POST /api/v1/users/upload-avatar` → salva em `UPLOAD_DIR` (`backend/uploads/avatars`) → `profile_image` atualizado
- servir: arquivos montados em `/uploads` (`StaticFiles`) e também via `GET /api/v1/users/avatar/{filename}`
- o frontend consome a URL relativa ao `NEXT_PUBLIC_API_URL` (nunca `BASE_DIR/"backend"/"storage"`)

## Integração frontend/backend

- variáveis de ambiente `NEXT_PUBLIC_API_URL` (backend) e `NEXT_PUBLIC_WS_URL` (websocket)
- endpoints internos via Next.js route handlers (`/api/*`) que chamam `proxy()`
- streaming SSE (chat) e WebSocket (group-chat) para tempo real
- CSP no `next.config.js` permite `connect-src` para o backend (`ws:/wss:` incluídos)

## Boas práticas de arquitetura

- manter lógica de negócio no backend (services)
- evitar acoplamento entre features diferentes (módulos por domínio)
- preferir componentes pequenos e reutilizáveis (`shared/ui`)
- usar stores Zustand por domínio (ver [STORE_GROWTH_RULES.md](../STORE_GROWTH_RULES.md))
- documentar mudanças que alterem o fluxo de autenticação, avatar, chat ou banco

## Referências complementares

- Modelo de dados: [07-data-model.md](07-data-model.md)
- Fluxo do chat com IA: [08-ai-chat-pipeline.md](08-ai-chat-pipeline.md)
- Endpoints: [API_ENDPOINTS.md](../API_ENDPOINTS.md)
- Stores: [stores/README.md](../frontend/stores/README.md)

