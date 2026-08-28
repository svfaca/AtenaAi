# Checklist rápido para agentes

Antes de iniciar uma tarefa, confirmar:

- [ ] entendi o problema e o escopo
- [ ] localizei os arquivos mais relevantes (ver [AGENTS.md](../AGENTS.md))
- [ ] verifiquei se a mudança afeta frontend, backend ou ambos
- [ ] confirmei se há documentação pré-existente relevante (ver [docs/README.md](README.md))
- [ ] se a mudança envolve banco: consultei [07-data-model.md](07-data-model.md)
- [ ] se a mudança envolve chat/IA: consultei [08-ai-chat-pipeline.md](08-ai-chat-pipeline.md)
- [ ] implementei a menor correção possível
- [ ] validei o comportamento com build, teste ou inspeção
- [ ] documentei alterações importantes se necessário

## Checklist de segurança

- [ ] não alterei arquivos de legado sem necessidade
- [ ] não expus segredos ou chaves (logs, mensagens de erro, commits)
- [ ] usei `getenv_railway()` para qualquer variável de ambiente nova
- [ ] mantive compatibilidade com autenticação (access/refresh) e upload
- [ ] se mudei schema: migration Alembic + data migration (se backfill) — sem `create_all()` em produção
- [ ] não alterei os blocos `# TEMP-PERF (remover)` / `backend/app/core/perf.py` (instrumentação temporária ativa)

## Checklist de imagem/avatar

- [ ] confirmei se a URL é absoluta ou relativa
- [ ] confirmei se a base da API (`NEXT_PUBLIC_API_URL`) está sendo anexada corretamente
- [ ] validei o endpoint no backend (`/api/v1/users/upload-avatar`, `/uploads/...`)
- [ ] confirmei se o arquivo existe no storage (`backend/uploads/`)

## Checklist de chat/streaming

- [ ] streaming usa `proxyStream()` (TransformStream) no route handler
- [ ] erros estruturados (ex.: 429 `GUEST_DAILY_LIMIT`) são propagados ao cliente
- [ ] mensagens de grupo persistem em `group_messages` e são broadcastadas via WebSocket
- [ ] menção `@atenaai` gera resposta da IA transmitida para todos

## Validação obrigatória

- [ ] backend: `python tests/test_security_changes.py` (dentro de `backend/`)
- [ ] frontend: `npx tsc --noEmit` e `npm run build` (dentro de `frontend/`)
- [ ] migrations: `alembic upgrade head` em Postgres quando o schema mudou

