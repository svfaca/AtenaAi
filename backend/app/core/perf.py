"""
INSTRUMENTAÇÃO TEMPORÁRIA (TEMP-PERF) — CAPTURA DO PRÓXIMO PICO DE CPU/RAM.

⚠️  CÓDIGO TEMPORÁRIO E REVERSÍVEL. NÃO OTIMIZAR NADA — APENAS OBSERVAR.
    - Kill switch: setar env PERF_INSTRUMENTATION=0 (desliga tudo sem deploy).
    - Remoção definitiva: deletar este arquivo + reverter blocos "# TEMP-PERF (remover)".

LIMITAÇÕES DOCUMENTADAS:
    - process_cpu_delta_ms / cpu_pct usam time.process_time(), que mede CPU do
      PROCESSO INTEIRO (todas as threads). Inclui requests concorrentes — NÃO é
      CPU exclusiva da request; é indicador de "processo ocupado".
    - rss_mb usa /proc/self/statm (Linux/Railway). Em outras plataformas vira "none".
    - task_id resolve via asyncio.current_task() + registro interno (sem
      Task.get_context()). parent_request_id vem do request_ctx (ContextVar),
      capturado no momento da criação — propagação automática do create_task.
"""
from __future__ import annotations

import asyncio
import contextvars
import logging
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional


# =====================================================================
# KILL SWITCH (PERF_INSTRUMENTATION=0 desativa tudo)
# =====================================================================

def _enabled() -> bool:
    value = os.getenv("PERF_INSTRUMENTATION", "1").strip().lower()
    return value not in ("", "0", "false", "no", "off")


ENABLED = _enabled()

# =====================================================================
# LOGGER (filho de "atenaai" — herda o formatter JSON do app)
# =====================================================================

_logger = logging.getLogger("atenaai.perf")


def _fmt_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _mb(v: Optional[float]) -> Optional[float]:
    return None if v is None else round(v, 1)


def _fmt_val(v: Any) -> Any:
    if v is None:
        return "none"
    if isinstance(v, bool):
        return str(v).lower()
    return v


# =====================================================================
# CONTADORES GLOBAIS (requests em andamento / tasks ativas)
# =====================================================================

_lock = threading.Lock()
_inflight = 0
_active_tasks = 0
_task_registry: Dict[int, tuple] = {}


def _incr_inflight() -> None:
    global _inflight
    with _lock:
        _inflight += 1


def _decr_inflight() -> None:
    global _inflight
    with _lock:
        _inflight = max(0, _inflight - 1)


def _inflight_count() -> int:
    with _lock:
        return _inflight


def _active_tasks_count() -> int:
    with _lock:
        return _active_tasks


# =====================================================================
# CONTEXTO DE REQUEST / TASK
# =====================================================================
# request_ctx é setado pelo PerfMiddleware (HTTP e WebSocket). O asyncio.create_task()
# e o threadpool do Starlette propagam ContextVar automaticamente → dentro de tasks
# e endpoints `def`, request_ctx continua disponível.

request_ctx: contextvars.ContextVar[Optional[Dict[str, Any]]] = contextvars.ContextVar(
    "perf_request_ctx", default=None
)


def _current_task_info() -> Optional[Dict[str, Any]]:
    """Resolve o task_id da task em execução via registro interno."""
    try:
        task = asyncio.current_task()
    except RuntimeError:
        return None
    if task is None:
        return None
    with _lock:
        entry = _task_registry.get(id(task))
    return entry[1] if entry else None


# =====================================================================
# LOG HELPERS
# =====================================================================

def perf_log(event: str, level: str = "INFO", fields: Optional[Dict[str, Any]] = None) -> None:
    """Linha de performance: [EVENT] k1=v1 k2=v2 ...
    request_id / task_id / parent_request_id / ts são adicionados automaticamente.
    """
    if not ENABLED:
        return
    f: Dict[str, Any] = dict(fields or {})
    req = request_ctx.get(None)
    tinfo = _current_task_info()
    if req:
        f.setdefault("request_id", req.get("request_id") or "none")
    else:
        f.setdefault("request_id", "none")
    if tinfo:
        f.setdefault("task_id", tinfo["task_id"])
        if tinfo.get("parent_request_id"):
            f.setdefault("parent_request_id", tinfo["parent_request_id"])
    f.setdefault("ts", _fmt_ts())
    parts = [f"[{event}]"]
    parts.extend(f"{k}={_fmt_val(v)}" for k, v in f.items())
    msg = " ".join(parts)
    getattr(_logger, level.lower(), _logger.info)(msg, extra={"event": event, "pid": os.getpid()})


def log_anomaly(atype: str, level: str = "WARNING", fields: Optional[Dict[str, Any]] = None) -> None:
    perf_log("ANOMALY", level=level, fields={"type": atype, **(fields or {})})


# =====================================================================
# LIMIARES
# =====================================================================

PERF_REQUEST_MS = 1000.0        # [PERF] se duration > 1s
PERF_REQUEST_CPU_MS = 100.0     # ... ou process_cpu_delta_ms > 100ms
PERF_REQUEST_RSS_MB = 50.0      # ... ou rss_delta > 50MB

ANOMALY_REQUEST_MS = 5000.0     # [ANOMALY] SLOW_REQUEST
ANOMALY_REQUEST_CPU_MS = 500.0  # [ANOMALY] HIGH_CPU
ANOMALY_REQUEST_RSS_MB = 100.0  # [ANOMALY] HIGH_MEMORY

QUERY_SLOW_MS = 200.0           # [QUERY-PERF]
ANOMALY_QUERY_MS = 1000.0       # [ANOMALY] SLOW_QUERY

ANOMALY_AI_MS = 10000.0         # [ANOMALY] SLOW_OPENAI

ANOMALY_TASKS_MAX = 10          # [ANOMALY] MANY_TASKS
ANOMALY_STARTUP_MS = 5000.0     # [ANOMALY] SLOW_STARTUP

SAMPLER_INTERVAL_SECONDS = 5.0
SYS_PERF_CPU_PCT = 50.0         # [SYS-PERF]
SYS_PERF_RSS_MB = 500.0
ANOMALY_CPU_PCT = 100.0         # [ANOMALY] HIGH_CPU/HIGH_MEMORY (sampler)
ANOMALY_RSS_MB = 1000.0


# =====================================================================
# PROCESS SNAPSHOT (RSS + CPU)
# =====================================================================

def _page_size() -> int:
    try:
        return os.sysconf("SC_PAGE_SIZE")
    except Exception:
        return 4096


def rss_mb() -> Optional[float]:
    """RSS do processo em MB (Linux/Railway). None em outras plataformas."""
    try:
        with open("/proc/self/statm") as fh:
            parts = fh.read().split()
        if len(parts) < 2:
            return None
        return int(parts[1]) * _page_size() / (1024 * 1024)
    except Exception:
        return None


def snapshot() -> tuple:
    """(wall_seconds, process_cpu_seconds, rss_mb)."""
    return time.monotonic(), time.process_time(), rss_mb()


# =====================================================================
# MIDDLEWARE DE REQUESTS (ASGI puro — captura streaming completo)
# =====================================================================

class PerfMiddleware:
    """Observação temporária de requests HTTP/WebSocket (TEMP-PERF).

    ASGI puro (não BaseHTTPMiddleware): `await self.app(...)` só retorna quando
    o corpo inteiro foi enviado → inclui o streaming completo do chat.

    process_cpu_delta_ms mede CPU do processo inteiro (ver docstring do módulo).
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if not ENABLED or scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        request_id = uuid.uuid4().hex[:8]
        path = scope.get("path", "")
        method = scope.get("method", scope["type"].upper())
        token = request_ctx.set({"request_id": request_id, "method": method, "path": path})
        _incr_inflight()

        t0_wall, t0_cpu, rss0 = snapshot()
        status = None

        async def send_wrapper(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message.get("status")
            elif message["type"] == "websocket.accept":
                perf_log("WS-PERF", level="INFO", fields={
                    "action": "connect",
                    "method": method,
                    "path": path,
                    "pid": os.getpid(),
                })
            await send(message)

        def _finish():
            t1_wall, t1_cpu, rss1 = snapshot()
            duration_ms = (t1_wall - t0_wall) * 1000
            cpu_delta_ms = (t1_cpu - t0_cpu) * 1000
            rss_delta = (rss1 - rss0) if (rss0 is not None and rss1 is not None) else None

            base = {
                "method": method,
                "path": path,
                "status": status if status is not None else "-",
                "duration_ms": round(duration_ms, 1),
                "pid": os.getpid(),
                "rss_before_mb": _mb(rss0),
                "rss_after_mb": _mb(rss1),
                "rss_delta_mb": _mb(rss_delta),
                "process_cpu_delta_ms": round(cpu_delta_ms, 1),
                "inflight": _inflight_count(),
            }

            if scope["type"] == "websocket":
                perf_log("WS-PERF", level="INFO", fields={"action": "close", **base})
            else:
                if (duration_ms > PERF_REQUEST_MS
                        or cpu_delta_ms > PERF_REQUEST_CPU_MS
                        or (rss_delta is not None and rss_delta > PERF_REQUEST_RSS_MB)):
                    perf_log("PERF", fields=base)
                if duration_ms > ANOMALY_REQUEST_MS:
                    log_anomaly("SLOW_REQUEST", fields=base)
                if cpu_delta_ms > ANOMALY_REQUEST_CPU_MS:
                    log_anomaly("HIGH_CPU", fields=base)
                if rss_delta is not None and rss_delta > ANOMALY_REQUEST_RSS_MB:
                    log_anomaly("HIGH_MEMORY", fields=base)

            _decr_inflight()
            request_ctx.reset(token)

        try:
            await self.app(scope, receive, send_wrapper)
        except BaseException:
            _finish()
            raise
        _finish()


# =====================================================================
# TRACK DE BACKGROUND TASKS (asyncio.create_task)
# =====================================================================

def track_task(task: Any, name: str) -> Any:
    """Registra uma asyncio.Task para observabilidade [TASK-PERF].

    parent_request_id é capturado do request_ctx no momento da criação
    (propagação automática do asyncio.create_task — sem Task.get_context()).
    """
    if not ENABLED:
        return task
    global _active_tasks
    req = request_ctx.get(None)
    parent_request_id = req.get("request_id") if req else None
    task_id = uuid.uuid4().hex[:8]
    info = {
        "task_id": task_id,
        "name": name,
        "parent_request_id": parent_request_id,
        "created_ts": time.time(),
        "created_cpu": time.process_time(),
        "created_rss": rss_mb(),
    }
    with _lock:
        _task_registry[id(task)] = (task, info)  # ref forte: evita GC/reuso de id
        _active_tasks += 1
        n_active = _active_tasks
    perf_log("TASK-PERF", fields={
        "action": "created",
        "name": name,
        "task_id": task_id,
        "parent_request_id": parent_request_id or "none",
        "active_tasks": n_active,
        "pid": os.getpid(),
    })
    if n_active > ANOMALY_TASKS_MAX:
        log_anomaly("MANY_TASKS", fields={"active_tasks": n_active, "pid": os.getpid()})
    task.add_done_callback(_make_done_cb(task, info))
    return task


def _make_done_cb(task: Any, info: Dict[str, Any]) -> Callable[[Any], None]:
    def cb(_t: Any) -> None:
        global _active_tasks
        with _lock:
            _task_registry.pop(id(task), None)
            _active_tasks = max(0, _active_tasks - 1)
            n_active = _active_tasks
        duration_ms = (time.time() - info["created_ts"]) * 1000
        cpu_delta_ms = (time.process_time() - info["created_cpu"]) * 1000
        rss_now = rss_mb()
        rss_delta = (rss_now - info["created_rss"]) if (
            rss_now is not None and info["created_rss"] is not None
        ) else None
        if task.cancelled():
            action, success = "cancelled", False
        else:
            exc = None
            try:
                exc = task.exception()
            except Exception:
                exc = None
            action, success = ("error", False) if exc is not None else ("done", True)
        perf_log("TASK-PERF", fields={
            "name": info["name"],
            "task_id": info["task_id"],
            "parent_request_id": info["parent_request_id"] or "none",
            "action": action,
            "duration_ms": round(duration_ms, 1),
            "process_cpu_delta_ms": round(cpu_delta_ms, 1),
            "rss_delta_mb": _mb(rss_delta),
            "success": success,
            "active_tasks": n_active,
            "pid": os.getpid(),
        })
    return cb



# =====================================================================
# QUERIES LENTAS (SQLAlchemy event — NÃO altera queries)
# =====================================================================

def _log_slow_query(duration_ms: float, statement: str) -> None:
    snippet = " ".join((statement or "").strip().split())[:120]
    operation = (snippet.split(None, 1)[0] if snippet else "UNKNOWN")[:16]
    fields = {
        "duration_ms": round(duration_ms, 1),
        "operation": operation,
        "statement": snippet,
        "pid": os.getpid(),
    }
    perf_log("QUERY-PERF", fields=fields)
    if duration_ms >= ANOMALY_QUERY_MS:
        log_anomaly("SLOW_QUERY", fields=fields)


def install_sqlalchemy_perf(engine) -> None:
    """Observa queries lentas (>QUERY_SLOW_MS). Não registra parâmetros."""
    if not ENABLED:
        return
    from sqlalchemy import event

    @event.listens_for(engine, "before_cursor_execute")
    def _before_cursor(conn, cursor, statement, parameters, context, executemany):
        stack = conn.info.setdefault("_perf_query_times", [])
        if len(stack) > 20:
            stack.pop(0)
        stack.append(time.monotonic())

    @event.listens_for(engine, "after_cursor_execute")
    def _after_cursor(conn, cursor, statement, parameters, context, executemany):
        stack = conn.info.get("_perf_query_times")
        if not stack:
            return
        t0 = stack.pop()
        duration_ms = (time.monotonic() - t0) * 1000
        if duration_ms >= QUERY_SLOW_MS:
            _log_slow_query(duration_ms, statement)

    @event.listens_for(engine, "handle_error")
    def _on_db_error(context):
        conn = getattr(context, "connection", None)
        if conn is not None:
            conn.info.get("_perf_query_times", []).clear()


# =====================================================================
# SAMPLER PERIÓDICO (5s, uma thread daemon por worker/PID)
# =====================================================================

_sampler_thread: Optional[threading.Thread] = None


def start_sampler() -> None:
    """Inicia a amostragem periódica (5s) do processo. Idempotente."""
    global _sampler_thread
    if not ENABLED:
        return
    if _sampler_thread is not None and _sampler_thread.is_alive():
        return

    def _worker() -> None:
        t_prev_wall = time.monotonic()
        t_prev_cpu = time.process_time()
        while True:
            try:
                time.sleep(SAMPLER_INTERVAL_SECONDS)
                t_wall = time.monotonic()
                t_cpu = time.process_time()
                rss = rss_mb()
                wall_delta = t_wall - t_prev_wall
                cpu_delta = t_cpu - t_prev_cpu
                t_prev_wall, t_prev_cpu = t_wall, t_cpu
                cpu_pct = round((cpu_delta / wall_delta) * 100.0, 1) if wall_delta > 0 else 0.0
                fields = {
                    "pid": os.getpid(),
                    "cpu_pct": cpu_pct,
                    "rss_mb": _mb(rss),
                    "inflight": _inflight_count(),
                    "active_tasks": _active_tasks_count(),
                }
                # Linha leve (DEBUG) sempre; visível apenas com LOG_LEVEL=DEBUG.
                perf_log("SYS-PERF", level="DEBUG", fields=fields)
                if cpu_pct > SYS_PERF_CPU_PCT or (rss is not None and rss > SYS_PERF_RSS_MB):
                    perf_log("SYS-PERF", level="INFO", fields=fields)
                if cpu_pct > ANOMALY_CPU_PCT:
                    log_anomaly("HIGH_CPU", level="WARNING", fields={"source": "sampler", **fields})
                if rss is not None and rss > ANOMALY_RSS_MB:
                    log_anomaly("HIGH_MEMORY", level="WARNING", fields={"source": "sampler", **fields})
            except Exception:
                _logger.debug("perf sampler iteration error", exc_info=True)

    _sampler_thread = threading.Thread(target=_worker, name="perf-sampler", daemon=True)
    _sampler_thread.start()

