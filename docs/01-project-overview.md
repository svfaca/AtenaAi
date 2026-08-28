# Visão geral do projeto

## O que é o AtenaAI Suporte

O AtenaAI Suporte é uma aplicação web de **educação com IA** composta por:
- frontend em Next.js 16 com React e TypeScript
- backend em FastAPI com Python (OpenAI)
- autenticação JWT (access + refresh), perfis, avatar, salas de aula, chat 1:1 e em grupo, notificações, relatórios pedagógicos e chat público para visitantes

## Stack principal

### Frontend — [frontend](../frontend)
- Next.js 16 (App Router), React 19, TypeScript
- Tailwind CSS 3
- SWR (data fetching), Zustand 5 (estado global), Sonner (toasts)
- react-markdown + remark-gfm + rehype-sanitize (markdown seguro)
- Streaming SSE via route handlers (`app/api/*`) que fazem proxy para o backend

### Backend — [backend](../backend)
- FastAPI + Uvicorn
- SQLAlchemy 2 + Pydantic 2
- PostgreSQL (produção/Docker), SQLite (dev local)
- Alembic (migrations de schema) + data migrations no startup
- OpenAI SDK (modelo padrão: `gpt-4o-mini`)
- WebSockets (group-chat) e SSE (streaming)

### Infra
- Docker Compose dev/prod ([Makefile](../Makefile), [docker.ps1](../docker.ps1))
- CI GitHub Actions ([.github/workflows/ci.yml](../.github/workflows/ci.yml))
- Deploy: backend no Railway ([Procfile](../backend/Procfile)), frontend na Vercel ([vercel.json](../vercel.json))

## Estrutura de diretórios importantes

### Frontend
- [frontend/app](../frontend/app) — rotas e páginas do App Router + route handlers `/api/*` (proxy)
- [frontend/components](../frontend/components) — componentes compartilhados
- [frontend/features](../frontend/features) — módulos por domínio (chat, auth, classrooms, student, teacher, ...)
- [frontend/lib](../frontend/lib) — API client, `server/proxy.ts`, contexts, hooks, types e utils
- [frontend/shared](../frontend/shared) — UI, hooks, layout e types reutilizáveis
- [frontend/stores](../frontend/stores) — Zustand stores por domínio (chat, UI, toast)
- [frontend/public/i18n](../frontend/public/i18n) — traduções

### Backend
- [backend/app](../backend/app) — aplicação FastAPI
- [backend/app/routes](../backend/app/routes) — rotas da API (prefixo `/api/v1`)
- [backend/app/models](../backend/app/models) — modelos SQLAlchemy
- [backend/app/schemas](../backend/app/schemas) — schemas Pydantic
- [backend/app/services](../backend/app/services) — lógica de negócio (IA, chat, memória, relatórios, guest limits, websocket)
- [backend/app/core](../backend/app/core) — config, security, middlewares, prompts, perf
- [backend/app/database](../backend/app/database) — engine/sessão, bootstrap e data migrations
- [backend/app/utilities](../backend/app/utilities) — helpers (interesses, prompts, códigos de sala)
- [backend/alembic](../backend/alembic) — migrations de schema
- [backend/tests](../backend/tests) — testes de segurança (V1–V12)

## Fluxos centrais

- autenticação (login, signup, refresh, logout com token versioning) e perfil do usuário
- upload/serviço de avatar (`/api/v1/users/upload-avatar`)
- chat com IA (streaming SSE) e memória de conversa (resumos automáticos)
- chat de sala em tempo real via WebSocket com menção `@atenaai`
- gerenciamento de classrooms/salas (código de convite, aprovação, roles)
- relatórios pedagógicos gerados por IA (com cache)
- notificações (join request, aprovação, remoção, exclusão)
- chat público para visitantes com limite diário (cookie `guest_id` assinado)

## Observação importante

O projeto possui documentação histórica em arquivos na raiz do repositório (`ARCHITECTURE_*.md`, `SIDEBAR_*.md`, `STORE_GROWTH_RULES.md`, `DOCKER.md`, etc.) — mantidos para contexto, mas **podem estar desatualizados**. Para referência atual use esta pasta `docs/`, o [README](../README.md) e o [AGENTS.md](../AGENTS.md).

