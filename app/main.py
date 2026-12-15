"""Snip - a tiny URL shortener used to practise deployment and observability.

Endpoints
  GET  /                  small HTML page to create links from a browser
  POST /api/links         create a short link            -> 201 / 409 / 422
  GET  /api/links/{code}  statistics for one short link  -> 200 / 404
  GET  /r/{code}          redirect to the original URL   -> 307 / 404
  GET  /health            health check used by Docker, CI and humans
  GET  /metrics           Prometheus metrics
"""

import asyncio
import logging
import os
import random
import secrets
import string
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field, HttpUrl

from app import metrics
from app.logging_config import setup_logging
from app.storage import CodeTakenError, LinkStore

log = logging.getLogger("snip")


@dataclass
class Settings:
    """All configuration comes from environment variables (12-factor style)."""

    team: str = field(default_factory=lambda: os.getenv("TEAM_INFO", "ESOF401 team"))
    version: str = field(default_factory=lambda: os.getenv("APP_VERSION", "dev"))
    db_path: str = field(default_factory=lambda: os.getenv("DB_PATH", "links.db"))
    base_url: str = field(default_factory=lambda: os.getenv("BASE_URL", "http://localhost:8000"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    # Fault injection for the observability demo. 0 = off (the default).
    chaos_error_rate: float = field(
        default_factory=lambda: float(os.getenv("CHAOS_ERROR_RATE", "0"))
    )
    chaos_slow_rate: float = field(default_factory=lambda: float(os.getenv("CHAOS_SLOW_RATE", "0")))


class LinkIn(BaseModel):
    url: HttpUrl
    code: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{3,32}$")


def _new_code(length: int = 6) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    setup_logging(settings.log_level, team=settings.team)
    store = LinkStore(settings.db_path)
    started = time.time()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        metrics.APP_INFO.info({"version": settings.version, "team": settings.team})
        metrics.LINKS_STORED.set(store.count())
        log.info(
            "application started",
            extra={"version": settings.version, "db_path": settings.db_path},
        )
        if settings.chaos_error_rate or settings.chaos_slow_rate:
            log.warning(
                "fault injection is enabled",
                extra={
                    "chaos_error_rate": settings.chaos_error_rate,
                    "chaos_slow_rate": settings.chaos_slow_rate,
                },
            )
        yield
        log.info("application stopped")

    app = FastAPI(title="Snip URL shortener", version=settings.version, lifespan=lifespan)

    # ---- one middleware does request IDs, metrics and the access log ----------
    @app.middleware("http")
    async def observe(request: Request, call_next):
        request_id = request.headers.get("x-request-id", uuid.uuid4().hex[:12])
        start = time.perf_counter()
        metrics.IN_PROGRESS.inc()
        try:
            response = await call_next(request)
        except Exception:
            log.error(
                "unhandled error while processing request",
                exc_info=True,
                extra={"request_id": request_id, "path": request.url.path},
            )
            response = JSONResponse(
                {"detail": "internal server error", "request_id": request_id},
                status_code=500,
            )
        finally:
            metrics.IN_PROGRESS.dec()

        duration = time.perf_counter() - start
        # Use the route template (/r/{code}) not the raw path, to keep label
        # cardinality low in Prometheus.
        route = request.scope.get("route")
        path = getattr(route, "path", "unmatched")
        status = response.status_code

        if path != "/metrics":
            metrics.REQUESTS.labels(request.method, path, str(status)).inc()
            metrics.LATENCY.labels(request.method, path).observe(duration)

        level = (
            logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
        )
        if path not in ("/metrics", "/health") or status >= 400:
            log.log(
                level,
                "request completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "route": path,
                    "status": status,
                    "duration_ms": round(duration * 1000, 2),
                },
            )
        response.headers["X-Request-ID"] = request_id
        return response

    # ---- endpoints ------------------------------------------------------------
    @app.get("/health")
    def health():
        db_ok = store.ping()
        body = {
            "status": "ok" if db_ok else "degraded",
            "version": settings.version,
            "team": settings.team,
            "uptime_seconds": round(time.time() - started, 1),
            "checks": {"database": "ok" if db_ok else "failing"},
        }
        if not db_ok:
            log.error("health check failed: database unreachable")
        return JSONResponse(body, status_code=200 if db_ok else 503)

    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.post("/api/links", status_code=201)
    def create_link(payload: LinkIn):
        if random.random() < settings.chaos_error_rate:
            raise RuntimeError("simulated storage failure (CHAOS_ERROR_RATE)")

        code = payload.code or _new_code()
        try:
            link = store.create(code, str(payload.url))
        except CodeTakenError:
            log.warning("short code already taken", extra={"code": code})
            raise HTTPException(status_code=409, detail=f"code '{code}' is taken")

        metrics.LINKS_CREATED.inc()
        metrics.LINKS_STORED.inc()
        log.info("link created", extra={"code": code, "target": link.url})
        return {
            "code": link.code,
            "url": link.url,
            "short_url": f"{settings.base_url}/r/{link.code}",
            "created_at": link.created_at,
        }

    @app.get("/api/links/{code}")
    def link_stats(code: str):
        link = store.get(code)
        if link is None:
            log.warning("stats requested for unknown code", extra={"code": code})
            raise HTTPException(status_code=404, detail="link not found")
        return link.__dict__

    @app.get("/r/{code}")
    async def follow(code: str):
        if random.random() < settings.chaos_slow_rate:
            delay = random.uniform(0.5, 2.0)
            log.warning("slow lookup injected", extra={"code": code, "delay_s": round(delay, 2)})
            await asyncio.sleep(delay)

        link = store.register_hit(code)
        if link is None:
            log.warning("redirect requested for unknown code", extra={"code": code})
            raise HTTPException(status_code=404, detail="link not found")
        metrics.REDIRECTS.inc()
        return RedirectResponse(link.url, status_code=307)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home():
        return INDEX_HTML.replace("{{TEAM}}", settings.team).replace(
            "{{VERSION}}", settings.version
        )

    return app


INDEX_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Snip</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 body{font-family:system-ui,sans-serif;max-width:560px;margin:48px auto;padding:0 16px;color:#1f2937}
 input,button{font:inherit;padding:8px 10px;border:1px solid #cbd5e1;border-radius:6px}
 input{width:100%;box-sizing:border-box;margin:6px 0}
 button{background:#2563eb;color:#fff;border:0;cursor:pointer}
 pre{background:#f1f5f9;padding:12px;border-radius:6px;white-space:pre-wrap}
 footer{margin-top:32px;font-size:13px;color:#64748b}
</style></head><body>
<h1>Snip &mdash; URL shortener</h1>
<form id="f">
  <input id="url" placeholder="https://example.com/a/very/long/link" required>
  <input id="code" placeholder="custom code (optional)">
  <button>Shorten</button>
</form>
<pre id="out">Result appears here.</pre>
<footer>ESOF401 Final Project &middot; {{TEAM}} &middot; version {{VERSION}}</footer>
<script>
document.getElementById('f').onsubmit = async (e) => {
  e.preventDefault();
  const body = {url: document.getElementById('url').value};
  const code = document.getElementById('code').value.trim();
  if (code) body.code = code;
  const r = await fetch('/api/links', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});
  document.getElementById('out').textContent = r.status + '\\n' + JSON.stringify(await r.json(), null, 2);
};
</script></body></html>"""
