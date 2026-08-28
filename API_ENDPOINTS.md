# API Endpoints Reference

## Architecture Flow

```
Frontend
   ↓ fetch('/api/*')
Next.js API Route
   ↓ proxy()
Backend (/api/v1/*)
```

---

## ✅ Available Endpoints

### Authentication

| Endpoint | Method | File (frontend) | Backend |
|----------|--------|------|---------|
| `/api/auth/me` | GET | `app/api/auth/me/route.ts` | `/api/v1/auth/me` |
| `/api/auth/login` | POST | `app/api/auth/login/route.ts` | `/api/v1/auth/login` |
| `/api/auth/signup` | POST | `app/api/auth/signup/route.ts` | `/api/v1/auth/register` |
| `/api/auth/logout` | POST | `app/api/auth/logout/route.ts` | `/api/v1/auth/logout` |
| `/api/auth/refresh` | POST | `app/api/auth/refresh/route.ts` | `/api/v1/auth/refresh` |
| `/api/auth/check-email` | POST | `app/api/auth/check-email/route.ts` | `/api/v1/auth/check-email` |
| `(direto)` | GET | — (backend) | `/api/v1/auth/me/stats` |
| `(direto)` | PUT | — (backend) | `/api/v1/auth/update-profile` |
| `(direto)` | POST | — (backend) | `/api/v1/auth/change-password` |

### Conversations

| Endpoint | Method | File | Backend |
|----------|--------|------|---------|
| `/api/conversations` | GET, POST | `app/api/conversations/route.ts` | `/api/v1/conversations/` |
| `/api/conversations/[id]` | GET, PATCH, PUT, DELETE | `app/api/conversations/[id]/route.ts` | `/api/v1/conversations/[id]` |
| `/api/conversations/[id]/messages` | POST | `app/api/conversations/[id]/messages/route.ts` | `/api/v1/conversations/[id]/messages` |
| `/api/conversations/[id]/messages/stream` | POST | `app/api/conversations/[id]/messages/stream/route.ts` | `/api/v1/conversations/[id]/messages/stream` |
| `/api/conversations/[id]/duplicate` | POST | `app/api/conversations/[id]/duplicate/route.ts` | `/api/v1/conversations/[id]/duplicate` |

### Chat

| Endpoint | Method | File | Backend |
|----------|--------|------|---------|
| `/api/chat` | POST | `app/api/chat/route.ts` | `/api/v1/chat/` |
| `/api/chat/stream` | POST | `app/api/chat/stream/route.ts` | `/api/v1/chat/stream` |
| `/api/chat/public` | POST | `app/api/chat/public/route.ts` | `/api/v1/chat/` (modo guest) |
| `/api/chat/public/stream` | POST | `app/api/chat/public/stream/route.ts` | `/api/v1/chat/stream` (modo guest) |

### User

| Endpoint | Method | File | Backend |
|----------|--------|------|---------|
| `/api/user/update` | PUT, POST | `app/api/user/update/route.ts` | `/api/v1/auth/update-profile` |
| `/api/user/upload-avatar` | POST, DELETE | `app/api/user/upload-avatar/route.ts` | `/api/v1/users/upload-avatar` |
| `/api/user/delete` | DELETE | `app/api/user/delete/route.ts` | `/api/v1/users/me` (soft delete com senha) |
| `(direto)` | GET | — (backend) | `/api/v1/users/me` |
| `(direto)` | GET | — (backend) | `/api/v1/users/avatar/{filename}` |
| `(direto)` | DELETE | — (backend) | `/api/v1/users/avatar` |

### Classrooms

| Endpoint | Method | File | Backend |
|----------|--------|------|---------|
| `/api/classrooms` | GET, POST | `app/api/classrooms/route.ts` | `/api/v1/classrooms` (teacher) ou `/api/v1/classrooms/my` (student) |
| `/api/classrooms/join` | POST | `app/api/classrooms/join/route.ts` | `/api/v1/classrooms/join` |
| `/api/classrooms/[classroomId]` | GET, PATCH, DELETE | `app/api/classrooms/[classroomId]/route.ts` | `/api/v1/classrooms/{id}` |
| `/api/classrooms/[classroomId]/leave` | DELETE | `app/api/classrooms/[classroomId]/leave/route.ts` | `/api/v1/classrooms/{id}/leave` |
| `/api/classrooms/[classroomId]/cancel-request` | DELETE | `app/api/classrooms/[classroomId]/cancel-request/route.ts` | `/api/v1/classrooms/{id}/cancel-request` |
| `/api/classrooms/[classroomId]/students/[studentId]` | DELETE | `app/api/classrooms/[classroomId]/students/[studentId]/route.ts` | `/api/v1/classrooms/{id}/students/{student_id}` |
| `/api/classrooms/[classroomId]/students/[studentId]/approve` | POST | `app/api/classrooms/[classroomId]/students/[studentId]/approve/route.ts` | `/api/v1/classrooms/{id}/students/{student_id}/approve` |
| `/api/classrooms/[classroomId]/students/[studentId]/reject` | DELETE | `app/api/classrooms/[classroomId]/students/[studentId]/reject/route.ts` | `/api/v1/classrooms/{id}/students/{student_id}/reject` |

### Teacher

| Endpoint | Method | File | Backend |
|----------|--------|------|---------|
| `/api/teacher/dashboard` | GET | `app/api/teacher/dashboard/route.ts` | `/api/v1/teacher/dashboard` |
| `/api/teacher/students` | GET | `app/api/teacher/students/route.ts` | `/api/v1/teacher/students` |
| `(direto)` | GET | — (backend) | `/api/v1/teacher/students/{student_id}/conversations` |
| `(direto)` | GET | — (backend) | `/api/v1/teacher/students/{student_id}/report` |
| `(direto)` | POST | — (backend) | `/api/v1/teacher/classrooms/{classroom_id}/students/{student_id}` |
| `(direto)` | POST | — (backend) | `/api/v1/teacher/cleanup-orphans` |

### Notifications

| Endpoint | Method | Backend |
|----------|--------|---------|
| `(direto)` | GET | `/api/v1/notifications` |
| `(direto)` | GET | `/api/v1/notifications/unread-count` |
| `(direto)` | POST | `/api/v1/notifications/{notification_id}/read` |
| `(direto)` | POST | `/api/v1/notifications/mark-all-read` |
| `(direto)` | DELETE | `/api/v1/notifications/{notification_id}` |

### Group Chat (WebSocket)

| Endpoint | Método | Backend |
|----------|--------|---------|
| `(direto)` | WebSocket | `/api/v1/group-chat/ws/{classroom_id}` |
| `(direto)` | GET | `/api/v1/group-chat/{classroom_id}/messages` |
| `(direto)` | GET | `/api/v1/group-chat/{classroom_id}/online-users` |

### Admin

| Endpoint | Método | Backend |
|----------|--------|---------|
| `(direto)` | GET | `/api/v1/admin/users` |
| `(direto)` | POST | `/api/v1/admin/users/{user_id}/promote` |

### Misc / Infra

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/health` | GET | Health check (verifica banco com `SELECT 1`; 503 se indisponível) |
| `/uploads/*` | GET | Arquivos estáticos (avatares) |
| `/docs`, `/redoc`, `/openapi.json` | GET | Swagger — **somente em dev** (desabilitado em produção) |
| `/api/logo/[filename]` | GET | Servir logo (route handler do frontend) |
| `/api/proxy/[...path]` | GET, POST, PUT, PATCH, DELETE | Proxy genérico para qualquer caminho do backend |

---

## 📖 Usage Examples

### Authentication
```typescript
// Login
const res = await fetch('/api/auth/login', {
  method: 'POST',
  body: JSON.stringify({ email, password })
})

// Get current user
const user = await fetch('/api/auth/me')

// Logout
await fetch('/api/auth/logout', { method: 'POST' })
```

### Conversations
```typescript
// List conversations
const convos = await fetch('/api/conversations')

// Create conversation
const newConvo = await fetch('/api/conversations', {
  method: 'POST',
  body: JSON.stringify({ title: 'New Chat' })
})

// Get conversation details
const convo = await fetch(`/api/conversations/${id}`)

// Update conversation
await fetch(`/api/conversations/${id}`, {
  method: 'PATCH',
  body: JSON.stringify({ title: 'Updated' })
})

// Delete conversation
await fetch(`/api/conversations/${id}`, { method: 'DELETE' })
```

### Chat (Public Streaming)
```typescript
// Stream response token by token
const response = await fetch('/api/chat/public/stream', {
  method: 'POST',
  body: JSON.stringify({
    messages: [{ role: 'user', content: 'Hello' }]
  })
})

const reader = response.body.getReader()
// Read SSE chunks...
```

### User Management
```typescript
// Update profile (with file upload)
const formData = new FormData()
formData.append('name', 'New Name')
formData.append('avatar', file)

await fetch('/api/user/update', {
  method: 'PUT',
  body: formData
})

// Upload avatar (rota dedicada)
const avatarForm = new FormData()
avatarForm.append('avatar', file)
await fetch('/api/user/upload-avatar', { method: 'POST', body: avatarForm })

// Delete account
await fetch('/api/user/delete', { method: 'DELETE' })
```

### Classrooms
```typescript
// Entrar em uma sala pelo código
await fetch('/api/classrooms/join', {
  method: 'POST',
  body: JSON.stringify({ code: 'ABC123' })
})

// Aprovar aluno (professor)
await fetch(`/api/classrooms/${classroomId}/students/${studentId}/approve`, {
  method: 'POST'
})

// Sair da sala
await fetch(`/api/classrooms/${classroomId}/leave`, { method: 'DELETE' })
```

### Group Chat (WebSocket)
```typescript
// Conecta no websocket da sala
const ws = new WebSocket(`${NEXT_PUBLIC_WS_URL}/api/v1/group-chat/ws/${classroomId}`)
ws.send(JSON.stringify({ type: 'message', content: '@atenaai o que é MRUV?' }))
// A resposta da IA chega como broadcast para todos
```

---

## 🔄 Special Features

### Streaming (SSE)
- Endpoints: `/api/chat/stream`, `/api/chat/public/stream`, `/api/conversations/[id]/messages/stream`
- Returns: `text/event-stream`
- Use: `consumeStreamChat()` from `@/lib/api/stream-chat`
- Erros estruturados (ex.: `429` `GUEST_DAILY_LIMIT`) chegam como JSON; headers `X-RateLimit-Remaining` / `X-RateLimit-Reset` são propagados

### WebSocket (Group Chat)
- Endpoint: `ws(s)://<backend>/api/v1/group-chat/ws/{classroom_id}`
- Uso: mensagens em grupo broadcastadas + menção `@atenaai` gera resposta da IA para todos

### File Upload
- Endpoints: `/api/user/update` (PUT/POST), `/api/user/upload-avatar` (POST)
- Use: FormData
- Proxy: Preserves multipart/form-data

### Guest Mode
- Chat público sem login com limite diário (`GUEST_DAILY_MESSAGE_LIMIT`, padrão 10)
- Identificação por cookie `guest_id` assinado (HMAC) — não por IP
- Ao atingir o limite: `429` com `error_code=GUEST_DAILY_LIMIT`

### Authentication
- Method: Cookie-based (HttpOnly)
- Cookie: Automatically forwarded from client to backend
- Access token 8 h + refresh token 14 d; logout invalida refresh (token versioning)
- Headers: Managed transparently

### Role-Based Routing
- Endpoint: `/api/classrooms`
- Logic: Determines user role from `/api/auth/me`
- Routes: `/api/v1/classrooms` (teacher) or `/api/v1/classrooms/my` (student)

---

## 🛡️ Security Features

✅ All cookies automatically forwarded  
✅ HttpOnly cookies preserved  
✅ Credentials always included  
✅ No sensitive data in URLs  
✅ Uniform error handling  
✅ No CORS issues  
✅ CSRF protection (Origin/Referer validation)  
✅ Rate limiting (100 req/min) + guest daily limit  
✅ Docs/OpenAPI disabled in production  

---

## 📚 Related Files

- Proxy utility: `frontend/lib/server/proxy.ts` (`proxy` + `proxyStream`)
- Stream consumer: `frontend/lib/api/stream-chat.ts`
- Stores: `frontend/stores/`
- Environment: Use `NEXT_PUBLIC_API_URL` (backend) and `NEXT_PUBLIC_WS_URL` (websocket) in `.env.local`
- Referência de modelo de dados: `docs/07-data-model.md`
- Fluxo do chat com IA: `docs/08-ai-chat-pipeline.md`

---

**Last Updated**: August 27, 2026
