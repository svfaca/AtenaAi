# Modelo de dados — AtenaAI

> Referência das tabelas (modelos SQLAlchemy em `backend/app/models/`) e seus relacionamentos. O schema é versionado por **Alembic** (`backend/alembic/versions/`); ajustes pontuais sem migration usam `bootstrap.py` e **data migrations** (`backend/app/database/data_migrations/`).

## Visão geral (diagrama conceitual)

```
users 1 ──── N conversations 1 ──── N messages
users 1 ──── N classrooms (teacher_id)     (salas criadas)
users 1 ──── N classroom_members N ──── 1 classrooms   (membros/roles)
users 1 ──── N group_messages N ──── 1 classrooms      (chat em grupo)
users 1 ──── N notifications
users 1 ──── N student_reports
classrooms N ──── N users  (classroom_students / pending_classroom_students — legado)
guest_chat_usage  (visitantes anônimos — sem FK)
```

## Tabelas

### `users` — usuários

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `email` | String (unique) | Login |
| `hashed_password` | String | bcrypt |
| `full_name` | String | |
| `role` | Enum `UserRole` | `student` \| `teacher` \| `admin` |
| `account_type` | String | Espelho de `role` para compatibilidade com schema legado |
| `nickname` | String (null) | Nome de exibição preferido |
| `interests` | Text (null) | Interesses (JSONB em prod, normalizado pela data migration `002_interests_to_jsonb`) |
| `profile_image` | String (null) | Caminho/URL do avatar |
| `gender` | String (null) | |
| `birth_date` | Date (null) | Usado pela IA para personalizar (idade) |
| `deleted_at` | DateTime (null, index) | **Soft delete** |
| `deleted_by` | Integer (null) | |
| `delete_scheduled_at` | DateTime (null) | |
| `token_version` | Integer (default 0) | **Token versioning**: incrementado no logout → invalida refresh tokens anteriores (`ver` no JWT) |

Relacionamentos: `conversations`, `classrooms_owned`, `notifications`, `classroom_memberships`, `group_messages`.

### `conversations` — conversas de chat 1:1 com a IA

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `user_id` | FK → `users.id` | Dono da conversa |
| `title` | String (null) | Título exibido |
| `summary` | Text (null) | Resumo automático (otimização de tokens) |
| `summary_version` | Integer (default 0) | Versão do resumo (resumo incremental) |
| `messages_summarized_count` | Integer (default 0) | Msgs já resumidas |
| `created_at` / `updated_at` | DateTime | |

### `messages` — mensagens da conversa

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `conversation_id` | FK → `conversations.id` | |
| `role` | String | `user` \| `assistant` \| `system` |
| `content` | Text | Conteúdo |
| `created_at` | DateTime | |

### `classrooms` — salas de aula

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `name` | String | |
| `code` | String (unique, index) | Código de convite (ex.: `ABC123`) |
| `teacher_id` | FK → `users.id` | Dono/professor |
| `created_at` / `updated_at` | DateTime | |

Relacionamentos: `teacher`, `students` (legado via `classroom_students`), `pending_students` (legado via `pending_classroom_students`), `members` (`ClassroomMember`).

### `classroom_members` — membros com roles granulares (modelo atual)

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `classroom_id` | FK → `classrooms.id` (ondelete CASCADE) | |
| `user_id` | FK → `users.id` (ondelete CASCADE) | |
| `role` | Enum `ClassroomMemberRole` | `admin` \| `moderator` \| `teacher` \| `student` |
| `joined_at` / `updated_at` | DateTime | |

### `group_messages` — chat da sala (grupo)

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `content` | Text | |
| `classroom_id` | FK → `classrooms.id` | |
| `user_id` | FK → `users.id` | Usuário que enviou (`user_id=0` = AtenaAI) |
| `created_at` | DateTime | |

Entrega em tempo real via **WebSocket** (`/api/v1/group-chat/ws/{classroom_id}`).

### `student_reports` — relatórios pedagógicos (cache)

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `student_id` | FK → `users.id` (index) | |
| `content` | Text | Relatório gerado por IA |
| `created_at` | DateTime | |

Cache com validade de 24 h: o relatório só é regenerado se houver mensagens novas.

### `notifications` — notificações

| Coluna | Tipo | Notas |
|--------|------|-------|
| `id` | Integer PK | |
| `user_id` | FK → `users.id` | Destinatário |
| `type` | Enum `NotificationType` | `join_request` \| `classroom_join_request` (legacy) \| `classroom_deleted` \| `classroom_removed` \| `classroom_approved` \| `general` |
| `title` / `message` | String | Conteúdo |
| `data` | String (null) | Dados extras (JSON string) |
| `is_read` | Boolean (default false) | |
| `created_at` / `read_at` | DateTime | |


### `guest_chat_usage` — limite diário de visitantes

| Coluna | Tipo | Notas |
|--------|------|-------|
| `guest_id` | String(64) PK | Cookie `guest_id` assinado (HMAC com `SECRET_KEY`) |
| `usage_date` | Date PK | Dia da contagem |
| `count` | Integer | Mensagens enviadas no dia |

Limite padrão: `GUEST_DAILY_MESSAGE_LIMIT` = **10** mensagens/dia (persistido no banco para sobreviver a restarts e funcionar com multi-workers).

## Migrations e evolução do schema

1. **Alembic** — migrations de schema em `backend/alembic/versions/`:
   `alembic revision --autogenerate -m "descrição"` + `alembic upgrade head`.
   - `env.py` usa a MESMA resolução de `DATABASE_URL` do app (`app.core.config`), o que corrige o bug do `\n` do Railway.
   - ⚠️ Em produção **não** usar `Base.metadata.create_all()` (concorrência multi-worker cria ENUM duplicado). Alembic é o único responsável pelo schema.
2. **Bootstrap** (`app/database/bootstrap.py`) — SQL idempotente (`DO $$ ... IF NOT EXISTS`) para colunas ausentes em produção.
3. **Data migrations** (`app/database/data_migrations/`) — transformações de dados (ex.: `002_interests_to_jsonb.py`) aplicadas automaticamente no startup por `apply_pending_data_migrations()`.

## Notas de modelagem

- `role` em `users` vs `ClassroomMemberRole` em `classroom_members` são enums distintos: o primeiro é o papel global no sistema; o segundo, o papel dentro da sala.
- `account_type` é espelho de `role` (compatibilidade legado) — ao alterar um, sincronize o outro.
- Soft delete em `users`: a exclusão de conta (`DELETE /api/v1/users/me`) marca `deleted_at` em vez de remover a linha.
- `guest_chat_usage` não tem FK (usuário anônimo): é identificado apenas pelo `guest_id` assinado.

