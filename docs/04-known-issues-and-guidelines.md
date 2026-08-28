# Problemas conhecidos e diretrizes

## Problemas recorrentes

### Avatar/imagens retornando erro 400 ou não carregando

Causas comuns:
- URL da imagem está incompleta ou mal formada
- o frontend não está prefixando o caminho com `NEXT_PUBLIC_API_URL`
- o backend está recebendo um caminho inválido ou um nome de arquivo inesperado
- a imagem não existe mais no storage do backend

Checklist rápido:
- confirmar se `user.profile_image` é uma URL absoluta ou um caminho relativo
- confirmar se o componente concatena corretamente a base da API
- validar se o endpoint do backend existe e responde corretamente

### Problemas de typing em providers React

Em alguns pontos, providers de contexto sofreram falhas por passar um valor com formato incompatível. A correção costuma ser:
- criar uma interface explícita para as props
- separar claramente `props` do `value` do contexto
- evitar misturar `children` com o objeto de contexto

## Problemas conhecidos do Railway

### Variáveis de ambiente com `\n` no nome (Railway)

**Sintoma:** `os.getenv("OPENAI_API_KEY")` retorna `None` mesmo com a variável configurada no painel do Railway.

**Causa:** O Railway pode salvar variáveis de ambiente com uma quebra de linha (`\n`) no final do nome da chave. Ex: a chave real no `os.environ` é `"OPENAI_API_KEY\n"` em vez de `"OPENAI_API_KEY"`.

**Solução:** Usar a função `getenv_railway()` definida em `backend/app/core/config.py`:

```python
def getenv_railway(key: str, default: str | None = None) -> str | None:
    value = os.getenv(key)
    if value and value.strip():
        return value.strip()
    # Fallback: buscar ignorando \n no nome
    for env_key, env_value in os.environ.items():
        if env_key.strip() == key:
            val = env_value.strip()
            if val.startswith("="):
                val = val[1:].strip()
            if val:
                return val
            break
    return default
```

**Arquivos afetados:** `backend/app/core/config.py`, `backend/app/database/database.py`

### Ordem de importação: database.py vs config.py

**Sintoma:** `DATABASE_URL` cai para SQLite mesmo com PostgreSQL configurado.

**Causa:** `backend/app/database/database.py` importa `os.getenv("DATABASE_URL")` diretamente no módulo, **antes** do `config.py` ser carregado. Se o `config.py` tem uma lógica de correção (como `getenv_railway`), ela não é aplicada.

**Solução:** Em `database.py`, importar a `DATABASE_URL` já corrigida do `config.py`:

```python
try:
    from app.core.config import DATABASE_URL as CONFIG_DATABASE_URL
    DATABASE_URL = CONFIG_DATABASE_URL
except Exception:
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///...")
```

### ENUM PostgreSQL duplicado com multi-workers

**Sintoma:** `IntegrityError: duplicate key value violates unique constraint "pg_type_typname_nsp_index"` ao iniciar com múltiplos workers.

**Causa:** Vários workers do uvicorn tentam criar o mesmo ENUM type (`userrole`) simultaneamente via `Base.metadata.create_all()`.

**Solução:** Envolver o `create_all()` em um try/except ignorando esse erro específico:

```python
try:
    Base.metadata.create_all(bind=engine)
except Exception as e:
    if "duplicate key" in str(e) and "pg_type_typname_nsp_index" in str(e):
        logger.warning("ENUM type já existe (ignorado para multi-worker)")
    else:
        raise
```

### Caminho de diretório de avatares em produção

**Sintoma:** `PermissionError: [Errno 13] Permission denied: '/backend'` ou `FileNotFoundError` ao fazer upload de avatar.

**Causa:** O código original usava `BASE_DIR / "backend" / "storage" / "avatars"` que resolvia para `/backend/storage/avatars` no container Docker, mas o diretório correto é `/app/uploads/avatars`.

**Solução:** Usar `UPLOAD_DIR` do `config.py` que aponta para `BASE_DIR / "uploads"` (criado no Dockerfile):

```python
from app.core.config import UPLOAD_DIR
AVATAR_DIR = Path(UPLOAD_DIR) / "avatars"
```

## Problemas recentes (2026)

### Alembic: compatibilidade com Postgres e resolução da URL

**Sintoma:** migrations que funcionam no SQLite falham no Postgres, ou o Alembic usa o banco errado.

**Causa:** `alembic.ini` tinha `sqlite:///./database.db` fixo e `postgres://` não é aceito por todos os drivers.

**Solução (já aplicada):**
- `backend/alembic/env.py` usa a MESMA resolução de `DATABASE_URL` do app (`from app.core.config import DATABASE_URL`), corrigindo também o bug do `\n` do Railway.
- `config.py` normaliza `postgres://` → `postgresql://` e monta a URL a partir de `PGHOST/PGUSER/PGPASSWORD/PGDATABASE`/`POSTGRES_URL` quando `DATABASE_URL` está vazia/inválida.

### Token versioning (logout invalida refresh tokens)

**Contexto:** o refresh token é JWT stateless; sem estado no servidor, um token roubado valia até expirar. Foi adicionada a coluna `users.token_version` e o refresh token carrega `ver`. No logout (e futuramente na troca de senha), `token_version` é incrementado → refresh tokens anteriores retornam 401.

**Atenção ao mexer em auth:** novos tokens devem incluir `ver` (token_version do usuário) e a validação do refresh deve comparar `ver == user.token_version`.

### Limite diário de visitantes usa cookie assinado (não IP)

**Contexto:** antes o limite de guest usava IP, mas atrás do proxy Next.js todos os visitantes compartilhavam o IP do servidor frontend. Agora usa cookie `guest_id` assinado (HMAC com `SECRET_KEY`) e persistência na tabela `guest_chat_usage` (sobrevive a restarts e funciona com multi-workers).

### CSRF protection

**Contexto:** o backend valida `Origin`/`Referer` em mutações (`CSRFProtectionMiddleware`). O proxy do Next.js e os clientes legados precisam enviar esses headers; mudanças em como o frontend chama a API podem quebrar mutações com 403 CSRF.

### CORS e docs em produção

- Origem nova (ex.: domínio Vercel novo) → adicionar em `CORS_ORIGINS` no Railway. Se TODAS as origens forem localhost em produção, o app **falha no startup** (proteção).
- `/docs`, `/redoc` e `/openapi.json` são desabilitados em produção (`docs_url=None`).

### Streaming SSE via proxy (runtime Node)

**Sintoma:** erro `Cannot read private member #state from an object whose class did not declare it` ao repassar o stream.

**Causa:** repassar `backendRes.body` (undici) direto no `NextResponse`.

**Solução:** encaminhar por um `TransformStream` passthrough (`proxyStream()` em `frontend/lib/server/proxy.ts`).

### Instrumentação TEMP-PERF ativa

O projeto está com instrumentação temporária de performance ativa (ver [06-temp-perf-instrumentation.md](06-temp-perf-instrumentation.md)). Ela é **observacional** — não altera comportamento. Kill switch: `PERF_INSTRUMENTATION=0`. Ao trabalhar no backend, não "otimize" nem remova os blocos `# TEMP-PERF (remover)` sem coordenar a remoção completa.

## Diretrizes importantes

- preferir mudanças pequenas e localizadas
- validar impacto em componentes que usam a mesma fonte de dados
- não alterar o diretório legado sem necessidade clara
- manter consistência com o padrão atual do projeto
- sempre preferir rastrear a origem da URL ou do dado antes de corrigir o comportamento visual
- **sempre usar `getenv_railway()` ao invés de `os.getenv()` para ler variáveis de ambiente em produção**
- ao adicionar um novo banco de dados no Railway, remover a `DATABASE_URL` antiga das Variables para evitar conflito
- **mudança de schema = migration Alembic (+ data migration se houver backfill). Nunca `create_all()` em produção.**
- **ao ler/montar `DATABASE_URL`, siga a lógica de `config.py`** (normalização `postgres://`, fallback para `PG*`/`POSTGRES_URL`)
- **não usar `BASE_DIR/"backend"/"storage"/"avatars"`** — usar `UPLOAD_DIR` de `config.py`

## Observações de contexto

Este projeto já passou por ajustes de arquitetura e de integração de avatar. Quando uma tarefa parecer estar relacionada a imagens, autenticação ou providers, vale conferir os arquivos de contexto e as rotas de usuário antes de editar.
