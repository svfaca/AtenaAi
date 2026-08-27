# Instrumentação temporária de performance (TEMP-PERF)

> ⚠️ **CÓDIGO TEMPORÁRIO E REVERSÍVEL — NÃO OTIMIZAR NADA, APENAS OBSERVAR.**
> Este documento descreve a instrumentação adicionada para capturar o próximo pico de CPU/RAM no Railway e identificar o responsável. Não é uma otimização.

## Objetivo

O histórico de CPU (~1,5–2+ vCPU) e memória (~2,5 GB) do serviço `web` na Railway não reproduziu em testes locais (banco pequeno: 112 mensagens / 18 conversas; 4 workers; cada worker ~100 MB RSS). A investigação chegou ao limite dos logs antigos. Esta instrumentação observa o **próximo** pico e gera evidências correlacionáveis.

## Kill switch

- **Desligar sem deploy:** setar `PERF_INSTRUMENTATION=0` no Railway.
- **Remoção definitiva:** deletar `backend/app/core/perf.py` + reverter os blocos marcados `# TEMP-PERF (remover)` (6 arquivos).

Por padrão a instrumentação está **habilitada** (`PERF_INSTRUMENTATION` não setado = ligado).

## O que foi instrumentado

| Fonte | Evento no log | Métricas principais |
|-------|---------------|---------------------|
| Request HTTP (ASGI puro, inclui streaming) | `[PERF]` (só se `duration>1s` OU `process_cpu_delta_ms>100ms` OU `rss_delta>50MB`) | `method path status duration_ms pid rss_before_mb rss_after_mb rss_delta_mb process_cpu_delta_ms inflight request_id ts` |
| Conexão WebSocket | `[WS-PERF] action=connect/close` | duração da conexão, `pid`, `request_id` |
| Chamada OpenAI | `[AI-PERF]` (toda chamada) | `caller model duration_ms process_cpu_delta_ms streaming retries sdk_max_retries input_tokens output_tokens success request_id task_id parent_request_id` |
| Query lenta | `[QUERY-PERF]` (só se `>200ms`) | `duration_ms operation statement(≤120 chars, sem parâmetros) request_id task_id` |
| Background task (`asyncio.create_task`) | `[TASK-PERF] action=created/done/error/cancelled` | `name task_id parent_request_id duration_ms success active_tasks` |
| Startup (por worker) | `[STARTUP-PERF]` | `phase=begin/bootstrap/migrations`, `migration=<version>`, `bootstrap_ms migrations_ms total_ms` |
| Sampler de sistema (5s por worker) | `[SYS-PERF]` (DEBUG; INFO se `cpu_pct>50%` ou `rss>500MB`) | `pid cpu_pct rss_mb inflight active_tasks ts` |
| Anomalias | `[ANOMALY]` | `SLOW_REQUEST` (>5s) · `HIGH_CPU` (>500ms) · `HIGH_MEMORY` (>100MB) · `SLOW_QUERY` (>1s) · `SLOW_OPENAI` (>10s) · `MANY_TASKS` (>10 tasks) · `SLOW_STARTUP` (>5s) · `HIGH_CPU/HIGH_MEMORY source=sampler` (>100% / >1GB) |

## Formato das linhas

Os logs usam o formatter JSON do app; a mensagem é greppable:

```
[PERF] method=POST path=/api/v1/chat/stream status=200 duration_ms=18300 pid=6 request_id=a1b2c3d4 rss_before_mb=412 rss_after_mb=490 rss_delta_mb=78 process_cpu_delta_ms=6230 inflight=3 ts=2026-08-27T12:00:00Z
[AI-PERF] caller=generate_ai_response_stream model=gpt-4o-mini duration_ms=17100 process_cpu_delta_ms=6100 retries=1 streaming=true input_tokens=3100 output_tokens=420 success=true pid=6 request_id=a1b2c3d4
[AI-PERF] caller=generate_ai_response model=gpt-4o-mini duration_ms=17200 process_cpu_delta_ms=6080 retries=0 streaming=false input_tokens=2800 output_tokens=380 success=true pid=6 request_id=none task_id=t9f8e7d6 parent_request_id=a1b2c3d4
[QUERY-PERF] duration_ms=450 operation=SELECT request_id=a1b2c3d4 statement="SELECT messages.content FROM messages WHERE conversation_id = ? ..." pid=6
[TASK-PERF] name=_handle_ai_response task_id=t9f8e7d6 parent_request_id=a1b2c3d4 action=done duration_ms=17200 success=true active_tasks=2 rss_delta_mb=60 pid=6
[STARTUP-PERF] pid=4 bootstrap_ms=2140 migrations_ms=310 migration=002_interests_to_jsonb_ms=95 total_ms=2510 request_id=none
[SYS-PERF] pid=6 cpu_pct=63 rss_mb=620 inflight=2 active_tasks=1 ts=2026-08-27T12:00:05Z
[ANOMALY] type=HIGH_CPU pid=6 duration_ms=18300 process_cpu_delta_ms=6230 endpoint=POST /api/v1/chat/stream rss_delta_mb=78 inflight=3 request_id=a1b2c3d4
```

Filtros úteis no painel da Railway: `[PERF]`, `[AI-PERF]`, `[TASK-PERF]`, `[QUERY-PERF]`, `[STARTUP-PERF]`, `[SYS-PERF]`, `[ANOMALY]`.

## Correlação no próximo pico

Para responder às 10 perguntas, cruzar no mesmo timestamp:

1. **Qual PID ocupado?** `pid=` em `[PERF]`/`[ANOMALY]`/`[SYS-PERF]`/`[STARTUP-PERF]`.
2. **Qual endpoint?** `method= path=` em `[PERF]`/`[ANOMALY]`.
3. **Quantas requests simultâneas?** `inflight=` (também no sampler).
4. **Quanto CPU?** `process_cpu_delta_ms` / `cpu_pct` — ver limitação abaixo.
5. **Quanto RSS?** `rss_before_mb rss_after_mb rss_delta_mb`.
6. **Houve chamada OpenAI?** `[AI-PERF]` no mesmo `pid`/`ts`.
7. **Houve query lenta?** `[QUERY-PERF]` com `request_id`/`task_id`.
8. **Houve background task?** `[TASK-PERF]` com `active_tasks`.
9. **Houve startup/migration?** `[STARTUP-PERF]` (4 linhas `total_ms`, uma por worker/PID).
10. **Carga ou evento interno?** cruzamento de todos os campos acima.

## Limitações documentadas (importante)

- **`process_cpu_delta_ms` / `cpu_pct` NÃO são CPU exclusiva da request.** Usam `time.process_time()`, que mede CPU do **processo inteiro** (todas as threads, incluindo requests concorrentes). É um indicador de "processo ocupado", não atribuição por request.
- **`rss_mb`** usa `/proc/self/statm` (Linux/Railway). Em plataformas sem `/proc` (Windows local) o campo vira `none`.
- **`task_id`** resolve via `asyncio.current_task()` + registro interno (sem `Task.get_context()`). `parent_request_id` vem do `request_ctx` (ContextVar) capturado no momento da criação — propagação automática do `asyncio.create_task()`.
- **PIDs pequenos (4,5,6,7) são normais** em container: o uvicorn master é o PID 1 e os workers recebem PIDs baixos no namespace do Railway. `os.getpid()` captura o valor real em runtime.

## Nada disso altera o comportamento

- Workers (`--workers 4`), queries, prompts, modelos e timeouts **não foram alterados**.
- A única mudança observacional no payload da OpenAI é `stream_options={"include_usage": True}` (para contar tokens). Não afeta prompt/mensagens/modelo.
- O listener de queries **não registra parâmetros** (apenas o texto do SQL truncado, sem valores).

## Arquivos alterados

- `backend/app/core/perf.py` — **novo** (todo o código temporário)
- `backend/app/main.py` — middleware `PerfMiddleware`, sampler e medição de startup
- `backend/app/services/ai_service.py` — `[AI-PERF]` nas 2 chamadas OpenAI
- `backend/app/routes/group_chat.py` — `[TASK-PERF]` na task `_handle_ai_response`
- `backend/app/services/websocket_manager.py` — `[TASK-PERF]` na task de heartbeat
- `backend/app/database/database.py` — listener de queries lentas
- `backend/app/database/data_migrations/runner.py` — timing por migration

## Como remover depois

1. `PERF_INSTRUMENTATION=0` → desliga instantaneamente (sem deploy).
2. Para remover o código: deletar `perf.py` e reverter os blocos `# TEMP-PERF (remover)` nos 6 arquivos acima.

