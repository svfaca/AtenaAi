# Fluxo de desenvolvimento

## Setup inicial

### Frontend
```bash
cd frontend
npm install
# criar .env.local com:
#   NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev          # http://localhost:3000
npx tsc --noEmit     # typecheck
npm run build        # build de produção
```

### Backend
```bash
cd backend
python -m venv .venv
# ativar o venv (Windows: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
# criar .env a partir de .env.example e preencher OPENAI_API_KEY
cp .env.example .env
# rodar migrations de schema (se usando banco com migrations pendentes)
alembic upgrade head
# subir a API
uvicorn app.main:app --reload --port 8000
```

> Sem `DATABASE_URL`, o backend usa SQLite local (`backend/database.db`). Data migrations de `backend/app/database/data_migrations/` rodam automaticamente no startup.
> Testes de segurança: `python tests/test_security_changes.py`

### Docker (recomendado para rodar tudo junto)
```bash
cp .env.docker .env          # Windows: Copy-Item .env.docker .env
# editar .env e preencher OPENAI_API_KEY
make setup                   # copia .env (se faltar), sobe containers
make up / make down / make logs / make health
make migrate                 # roda data migrations no backend
```

Também existe o helper Windows [docker.ps1](../docker.ps1): `.\docker.ps1 up`, `.\docker.ps1 logs-backend`, `.\docker.ps1 shell-db`, etc.

Produção local com Docker: `make prod-build` (usa `docker-compose.prod.yml`, exige `SECRET_KEY` e `POSTGRES_PASSWORD` no `.env`).

## Validação recomendada antes de finalizar

1. `cd frontend && npx tsc --noEmit` e `npm run build` sem erros
2. `cd backend && python tests/test_security_changes.py` passando
3. impacto em rotas e componentes afetados
4. compatibilidade com `NEXT_PUBLIC_API_URL` (proxy, streaming, avatares)
5. comportamento de upload/avatar e autenticação (access 8h + refresh 14d)
6. se mudou schema: `alembic upgrade head` em Postgres (não só SQLite) + data migration se houver backfill
7. regressões em telas relacionadas (chat, salas, grupo, notificações)

## Fluxo de trabalho sugerido para agentes

1. ler o checklist em [05-agent-checklist.md](05-agent-checklist.md)
2. entender o problema e localizar os arquivos relevantes (ver [AGENTS.md](../AGENTS.md))
3. reproduzir ou validar o comportamento
4. implementar a menor correção possível
5. validar com build ou teste relevante (CI roda testes de segurança, `pip-audit`, typecheck, build e `npm audit`)
6. documentar a mudança se ela alterar fluxo importante (ver [docs/README.md](README.md))

## CI (GitHub Actions)

O workflow [ci.yml](../.github/workflows/ci.yml) roda em `push`/`PR` para `main`/`master`:
- **Backend**: instala `requirements.txt` pinados, roda `tests/test_security_changes.py`; job separado com `pip-audit` (atualmente não-bloqueante — TODO: tornar bloqueante após zerar CVEs)
- **Frontend**: `npm ci`, `npx tsc --noEmit`, `npm run build`; job separado com `npm audit` (não-bloqueante — TODO: tornar bloqueante)

