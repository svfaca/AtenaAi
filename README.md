# AtenaAI — Plataforma de Educação com IA

![Views](https://visitor-badge.laobi.icu/badge?page_id=svfaca.AtenaAi&left_text=Views)

> Mentora educacional inteligente para salas de aula: chat com IA personalizada, salas de aula virtuais (classrooms), perfil do aluno, relatórios pedagógicos e notificações — com autenticação segura e streaming em tempo real.

## ✨ Funcionalidades

- **Chat com IA (AtenaAI)** — mentoria educacional personalizada usando o perfil do aluno (nome, idade, interesses), em PT/EN.
- **Streaming (SSE)** — respostas geradas token a token no navegador.
- **Salas de aula (Classrooms)** — criação de salas, código/convite de entrada, aprovação e rejeição de alunos, papéis (aluno/professor/admin).
- **Chat de sala em tempo real (WebSocket)** — mensagens em grupo e menção `@atenaai` com resposta da IA transmitida para todos os membros.
- **Perfil e avatar** — upload de imagem (JPEG/PNG/WebP, até 10 MB).
- **Relatórios pedagógicos** — geração automática por IA com cache inteligente (24 h).
- **Notificações** — lista, contagem de não-lidas, marcar como lida.
- **Memória de conversa** — resumos automáticos de conversas longas (reduz uso de tokens).
- **Visitantes (guest)** — chat público sem login, com limite diário (10 mensagens) via cookie assinado.
- **Segurança** — JWT (access 8 h + refresh 14 d), token versioning (logout invalida refresh tokens), CSRF, rate limiting, security headers, proteção contra prompt injection.

## 🧱 Stack

### Frontend — `frontend/`

| Camada | Tecnologia |
|--------|------------|
| Framework | Next.js 16 (App Router) |
| UI | React 19, TypeScript, Tailwind CSS 3 |
| Estado global | Zustand 5 (stores por domínio) |
| Data fetching | SWR |
| Markdown | react-markdown + remark-gfm + rehype-sanitize |
| Feedback | Sonner (toasts) |

### Backend — `backend/`

| Camada | Tecnologia |
|--------|------------|
| API | FastAPI + Uvicorn |
| ORM / Validação | SQLAlchemy 2, Pydantic 2 |
| Banco | PostgreSQL (produção/Docker), SQLite (dev local) |
| Migrations | Alembic + data migrations executadas no startup |
| IA | OpenAI SDK (modelo padrão: `gpt-4o-mini`) |
| Realtime | WebSockets (group-chat) + SSE (streaming) |

### Infra / Deploy

- **Docker Compose** dev/prod — gerenciado por [`Makefile`](Makefile) e [`docker.ps1`](docker.ps1) (Windows).
- **CI** — GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)): testes de segurança, `pip-audit`, typecheck, build e `npm audit`.
- **Deploy** — Backend no Railway ([`backend/Procfile`](backend/Procfile)), Frontend na Vercel ([`vercel.json`](vercel.json)).

---

## 🚀 Início rápido

### Opção 1 — Docker Compose (recomendado)

Pré-requisitos: Docker + Docker Compose. **O backend exige `OPENAI_API_KEY` válida para iniciar.**

```bash
# 1. Copiar variáveis de ambiente de exemplo
cp .env.docker .env          # Linux/macOS
Copy-Item .env.docker .env   # Windows PowerShell

# 2. Preencher OPENAI_API_KEY no .env

# 3. Subir tudo (db + backend + frontend)
make setup                   # ou: docker compose up --build
```

Após subir:

- Frontend: <http://localhost:3000>
- Backend / Swagger: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

No Windows também existe o helper [`docker.ps1`](docker.ps1) (ex.: `.\docker.ps1 up`, `.\docker.ps1 logs-backend`).

### Opção 2 — Desenvolvimento local (sem Docker)

**Backend:**

```bash
cd backend
python -m venv .venv
# ativar o venv (Windows: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
cp .env.example .env          # preencher OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```

> Em dev, sem `DATABASE_URL`, o backend usa **SQLite** (`backend/database.db`). Para rodar as migrations: `alembic upgrade head` (dentro de `backend/`).

**Frontend:**

```bash
cd frontend
npm install
cp .env.local.example .env.local   # Windows: Copy-Item .env.local.example .env.local
npm run dev                         # http://localhost:3000
```

`NEXT_PUBLIC_API_URL` aponta para o backend (ex.: `http://localhost:8000`). O proxy server-side de `/api/*` usa essa variável para repassar as requisições ao backend.

---

## 📁 Estrutura do repositório

```
AtenaAI/
├── backend/                 # API FastAPI
│   ├── app/
│   │   ├── core/            # config, security, middlewares, prompts, perf
│   │   ├── database/        # engine/sessão, bootstrap, data migrations
│   │   ├── models/          # modelos SQLAlchemy (users, conversations, ...)
│   │   ├── routes/          # rotas da API (/api/v1)
│   │   ├── schemas/         # schemas Pydantic
│   │   ├── services/        # lógica de negócio (IA, chat, memória, relatórios)
│   │   └── utilities/       # helpers (interesses, prompts, códigos de sala)
│   ├── alembic/             # migrations de schema
│   ├── scripts/             # data migrations CLI
│   ├── storage/avatars/     # avatares (legado)
│   ├── uploads/             # uploads atuais (avatares)
│   ├── tests/               # testes de segurança (V1-V12)
│   ├── Dockerfile
│   └── Procfile
├── frontend/                # Next.js 16 (App Router)
│   ├── app/                 # rotas/páginas + route handlers /api
│   ├── components/          # componentes compartilhados
│   ├── features/            # módulos por domínio (chat, auth, classrooms, ...)
│   ├── lib/                 # api client, contexts, hooks, server/proxy, types
│   ├── shared/              # UI, hooks, layout, types e utils reutilizáveis
│   ├── stores/              # Zustand stores (chat, UI, toast)
│   ├── public/i18n/         # traduções (pt-BR)
│   └── Dockerfile
├── docs/                    # documentação operacional (entry point)
├── docker-compose.yml       # dev
├── docker-compose.prod.yml  # produção
├── Makefile                 # comandos Docker
├── docker.ps1               # comandos Docker (Windows)
├── AGENTS.md                # guia para agentes de IA / colaboradores
└── API_ENDPOINTS.md         # referência de endpoints
```

---

## 🔑 Variáveis de ambiente

### Backend (`backend/.env` — veja [`backend/.env.example`](backend/.env.example))

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `OPENAI_API_KEY` | — | **Obrigatória.** Chave da OpenAI (validação no startup). |
| `AI_MODEL` | `gpt-4o-mini` | Modelo usado no chat. |
| `DATABASE_URL` | SQLite local (dev) | Connection string. Em produção deve ser `postgresql://...` ou montada de `PG*`. |
| `SECRET_KEY` | `dev-secret-key...` (dev) | Assinatura de JWT. **Obrigatória em produção.** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` (8 h) | Validade do access token. |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `14` | Validade do refresh token (deve ser > access). |
| `CORS_ORIGINS` | localhost + domínios oficiais | Lista separada por vírgula. |
| `GUEST_DAILY_MESSAGE_LIMIT` | `10` | Mensagens diárias de visitantes. |
| `MAX_INPUT_LENGTH` | `500` | Limite de caracteres por mensagem. |
| `MAX_MESSAGE_HISTORY` | `10` | Histórico enviado à IA. |
| `MAX_OUTPUT_TOKENS` | `2048` | Tokens máximos de saída por chamada. |
| `OPENAI_TIMEOUT_SECONDS` | `60` | Timeout do cliente OpenAI. |
| `OPENAI_MAX_RETRIES` | `2` | Retries da OpenAI. |
| `TRUSTED_PROXY_IPS` | vazio | IPs de proxy confiáveis para rate limit por IP. |
| `MAX_UPLOAD_SIZE` | `10485760` (10 MB) | Tamanho máximo de upload. |
| `ENVIRONMENT` | `development` | `production` desliga `/docs`, valida CORS/`SECRET_KEY`/`DATABASE_URL`. |
| `LOG_LEVEL` | `INFO` | Nível de log. |
| `PERF_INSTRUMENTATION` | ligado | `0` desliga a instrumentação temporária de performance (ver `docs/06-temp-perf-instrumentation.md`). |

> ⚠️ **Railway:** sempre use `getenv_railway()` (em `app/core/config.py`) ao ler env vars — o Railway pode salvar a chave com `\n` no final.

### Frontend (`frontend/.env.local`)

| Variável | Descrição |
|----------|-----------|
| `NEXT_PUBLIC_API_URL` | URL do backend (ex.: `http://localhost:8000`). Usada pelo proxy, streaming, avatares e WebSocket. |

---

## 🧪 Testes e validação

- **Backend (segurança):** `cd backend && python tests/test_security_changes.py`
- **Backend (migrations):** `alembic upgrade head` dentro de `backend/`
- **Frontend (typecheck):** `cd frontend && npx tsc --noEmit`
- **Frontend (build):** `cd frontend && npm run build`

O CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) roda tudo automaticamente em `push`/`PR` para `main`/`master`:
testes de segurança (V1–V12), `pip-audit`, `npm ci` + typecheck + build, e `npm audit`.

---

## 📚 Documentação

| Documento | Conteúdo |
|-----------|----------|
| [docs/README.md](docs/README.md) | **Índice da documentação (ponto de partida)** |
| [docs/01-project-overview.md](docs/01-project-overview.md) | Visão geral, stack e áreas principais |
| [docs/02-architecture.md](docs/02-architecture.md) | Arquitetura frontend/backend, integração e fluxos |
| [docs/03-development-workflow.md](docs/03-development-workflow.md) | Setup, comandos, validação e rotina de trabalho |
| [docs/04-known-issues-and-guidelines.md](docs/04-known-issues-and-guidelines.md) | Problemas conhecidos e boas práticas |
| [docs/05-agent-checklist.md](docs/05-agent-checklist.md) | Checklist rápido para agentes |
| [docs/06-temp-perf-instrumentation.md](docs/06-temp-perf-instrumentation.md) | Instrumentação temporária de performance (TEMP-PERF) |
| [docs/07-data-model.md](docs/07-data-model.md) | Modelo de dados (tabelas e relacionamentos) |
| [docs/08-ai-chat-pipeline.md](docs/08-ai-chat-pipeline.md) | Fluxo do chat com IA (prompt, memória, streaming) |
| [API_ENDPOINTS.md](API_ENDPOINTS.md) | Referência de endpoints da API |
| [AGENTS.md](AGENTS.md) | Guia operacional para agentes de IA e colaboradores |

Documentação histórica de refatorações (raiz): `ARCHITECTURE_*.md`, `SIDEBAR_*.md`, `CLEAN_ARCHITECTURE*.md`, `DOCKER.md`, `STORE_GROWTH_RULES.md`, entre outros — mantidos para contexto, mas podem estar desatualizados.

---

## 🛠️ Comandos úteis

```bash
make up            # sobe containers (dev, background)
make down          # para containers
make logs          # logs de todos os serviços
make build         # build das imagens
make health        # health check dos serviços
make migrate       # roda data migrations no backend
make backup-db     # pg_dump com gzip em backups/
make restore-db FILE=backup.sql.gz
make clean         # para e remove volumes (atenção: apaga dados)
```

Windows (PowerShell): `.\docker.ps1` lista os comandos equivalentes.

---

## 🔒 Notas de segurança / produção

- Backend exige `SECRET_KEY`, `DATABASE_URL` (Postgres) e `CORS_ORIGINS` válidos em produção — o startup **falha** caso contrário.
- `/docs`, `/redoc` e `/openapi.json` são desabilitados em produção.
- Nunca use `Base.metadata.create_all()` em produção — o schema é gerenciado por **Alembic**.
- Ao modificar o schema: crie migration Alembic **e** (se houver necessidade de backfill) uma data migration em `backend/app/database/data_migrations/`.

---

## 📄 Licença

MIT — veja [LICENSE](LICENSE).

