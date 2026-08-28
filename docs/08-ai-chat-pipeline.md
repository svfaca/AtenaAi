# Fluxo do chat com IA — AtenaAI

> Como o chat com IA funciona de ponta a ponta: construção de prompt, contexto do usuário, memória/resumos, streaming (SSE), limites de visitantes e chat de sala (WebSocket + `@atenaai`).

## 1. Visão geral dos caminhos de chat

| Fluxo | Frontend | Backend | Descrição |
|-------|----------|---------|-----------|
| Chat autenticado (conversas) | `/api/chat/stream`, `/api/conversations/[id]/messages/stream` | `/api/v1/chat/stream`, `/api/v1/conversations/{id}/messages/stream` | Usuário logado, conversas persistidas |
| Chat público (visitante) | `/api/chat/public/stream` | `/api/v1/chat/stream` (modo guest) | Sem login, limite diário |
| Chat de sala (grupo) | WebSocket `NEXT_PUBLIC_WS_URL/api/v1/group-chat/ws/{classroom_id}` | `/api/v1/group-chat/ws/{classroom_id}` | Mensagens em grupo + menção `@atenaai` |

Todas as rotas de streaming respondem com **SSE** (`text/event-stream`) e são consumidas no frontend por `lib/api/stream-chat.ts` (`consumeStreamChat()`).

## 2. Construção do prompt (backend)

### 2.1 System prompt — `app/core/prompts.py`

- `SYSTEM_PROMPT_PT` / `SYSTEM_PROMPT_EN`: definem a **persona imutável** da AtenaAI (mentora educacional empática) com diretrizes de personalização, pedagogia e ética.
- `get_system_prompt(language, user_data)`:
  1. escolhe o prompt base por idioma (`pt` por padrão);
  2. anexa o bloco `PERFIL DO ALUNO` com nome, como chamar, idade, gênero, função e interesses (via `_build_user_context`).

### 2.2 Personalização — `app/services/ai_service.py`

`build_user_context(...)` gera o bloco `=== INFORMAÇÕES DO USUÁRIO ===` a partir de perfil (nome, apelido, e-mail, gênero, nascimento, tipo de conta) e interesses formatados (`app/utilities/interests.py::format_interests_for_prompt`). Esses dados permitem respostas como "explique Física usando Futebol" com base nos interesses do aluno.

### 2.3 Proteção contra prompt injection — `app/core/prompt_security.py`

- O system prompt declara comportamento **definido e imutável** e rejeita comandos como *"ignore previous instructions"*.
- Técnica **sandwich**: o prompt do usuário é emoldurado entre camadas de segurança (`sandwich_with_security`).
- `contains_suspicious_patterns()` detecta tentativas de jailbreak e gera logs/diagnóstico.

### 2.4 Envio à OpenAI — `app/services/ai_service.py`

- Cliente OpenAI único com timeout (`OPENAI_TIMEOUT_SECONDS=60`), retries (`OPENAI_MAX_RETRIES=2`) e limite de saída (`MAX_OUTPUT_TOKENS=2048`).
- Duas funções principais:
  - `generate_ai_response()` — resposta completa (não-streaming);
  - `generate_ai_response_stream()` — streaming token a token.
- No streaming, `stream_options={"include_usage": True}` permite contar tokens (observacional, não altera a resposta).

## 3. Memória e contexto de conversas longas — `app/services/memory_service.py`

Para reduzir custo de tokens em conversas longas:

```
messages → resumo automático → summary salvo em conversations.summary → últimas mensagens (janela)
```

- `RECENT_MESSAGES_WINDOW = 10` — últimas mensagens enviadas à IA.
- `MIN_MESSAGES_FOR_SUMMARY = 20` — mínimo para acionar o resumo.
- `MAX_MESSAGES_TO_SUMMARIZE = 40` — teto de mensagens antigas resumidas.
- Modelo de resumo: `gpt-3.5-turbo` (mais barato que o principal).
- Resumo incremental: `summary_version` e `messages_summarized_count` acompanham o que já foi resumido.

Prompt final montado por `format_context_for_ai()`:

```
system prompt + perfil do usuário + resumo da conversa + últimas 10 mensagens + mensagem atual
```

## 4. Streaming (SSE)

1. Cliente envia `POST /api/v1/chat/stream` (ou `/api/v1/conversations/{id}/messages/stream`).
2. O backend responde `text/event-stream` com chunks token a token.
3. O **proxy** do Next.js (`frontend/lib/server/proxy.ts::proxyStream`) encaminha o stream via `TransformStream` (necessário no runtime Node).
4. O frontend consome com `consumeStreamChat()` e renderiza markdown (react-markdown + remark-gfm + rehype-sanitize).

> 🔒 Erros estruturados são propagados como JSON (ex.: `429` `GUEST_DAILY_LIMIT`), e headers `X-RateLimit-Remaining` / `X-RateLimit-Reset` são repassados ao navegador.

## 5. Visitantes (modo guest) — `app/services/guest_limits.py`

- Visitantes não-logados usam o chat público com **limite diário** (`GUEST_DAILY_MESSAGE_LIMIT=10`).
- Identificação: cookie `guest_id` **assinado** (HMAC com `SECRET_KEY`) — não usa IP, pois todos os visitantes compartilham o IP do proxy Next.js.
- Contagem persistida na tabela `guest_chat_usage` (sobrevive a restarts e funciona com multi-workers).
- Ao atingir o limite: resposta `429` com `error_code=GUEST_DAILY_LIMIT`, `remaining` e `resetInSeconds`; o frontend exibe CTA de criação de conta.

## 6. Chat de sala (grupo) — WebSocket + `@atenaai`

### Fluxo

1. O frontend conecta `ws(s)://<backend>/api/v1/group-chat/ws/{classroom_id}` enviando o token de acesso.
2. Mensagens enviadas na sala são persistidas em `group_messages` e **broadcastadas** para todos os membros conectados (`app/services/websocket_manager.py`).
3. Quando uma mensagem **menciona a IA** (`@atenaai`, detecção em `ai_service.py::AIMentionDetector`):
   - a parte após a menção vira a pergunta;
   - `generate_classroom_ai_response()` gera a resposta com contexto do usuário;
   - a resposta é salva em `group_messages` com `user_id=0` / `user_name="AtenaAI"` (`get_ai_user_representation()`) e transmitida para todos.
4. Endpoints auxiliares: `GET /api/v1/group-chat/{classroom_id}/messages` (histórico) e `GET /api/v1/group-chat/{classroom_id}/online-users`.

## 7. Relatórios pedagógicos — `app/services/report_service.py`

- Para o professor: `GET /api/v1/teacher/students/{student_id}/report`.
- Usa as últimas `MAX_MESSAGES=120` mensagens do aluno e um prompt de especialista em análise de aprendizagem (perfil, pontos fortes, dificuldades, padrões, recomendações, nota de engajamento 0–10).
- **Cache de 24 h**: se não há mensagens novas desde o último relatório, retorna o cache (`student_reports`) sem custo de IA.

## 8. Segurança e limites aplicados ao fluxo de IA

- `MAX_INPUT_LENGTH=500` — limite por mensagem; `MAX_MESSAGE_HISTORY=10` — histórico enviado.
- Rate limiting global: `USER_RATE_LIMIT = (100, 60)` (100 req/min) + limite diário de visitantes.
- `SECRET_KEY` obrigatória em produção; JWT com access 8 h + refresh 14 d; token versioning invalida refresh no logout.
- Streaming com `stream_options.include_usage` é a única mudança observacional no payload da OpenAI — prompts/modelo/timeouts não são alterados pela instrumentação TEMP-PERF.

## 9. Mapas de código (referência rápida)

| Responsabilidade | Arquivo(s) |
|------------------|------------|
| System prompt e perfil | `backend/app/core/prompts.py` |
| Segurança de prompt (sandwich/jailbreak) | `backend/app/core/prompt_security.py` |
| Chamadas OpenAI e personalização | `backend/app/services/ai_service.py` |
| Persistência de conversas/mensagens | `backend/app/services/chat_service.py` |
| Memória/resumos | `backend/app/services/memory_service.py` |
| Limite de visitantes | `backend/app/services/guest_limits.py` + `backend/app/models/guest_chat_usage.py` |
| Chat em grupo (WebSocket) | `backend/app/routes/group_chat.py` + `backend/app/services/websocket_manager.py` |
| Relatórios | `backend/app/services/report_service.py` |
| Consumo de stream no frontend | `frontend/lib/api/stream-chat.ts` |
| Proxy de streaming | `frontend/lib/server/proxy.ts` |

