import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import Settings
from .guard import SlidingWindow
from .kb import load_kb
from .retrieval import build_retriever
from .routes import err, router

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("portfolio")
MAX_BODY = 16 * 1024


def create_app(settings: Settings | None = None) -> FastAPI:
    s = settings or Settings()
    app = FastAPI(title="Yashika Gupta Portfolio API", version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.settings, app.state.kb = s, load_kb()
    app.state.retriever = build_retriever(s, app.state.kb["docs"])
    app.state.rl_chat = SlidingWindow(s.assistant_rate_per_min, 60)
    app.state.rl_contact = SlidingWindow(s.contact_rate_per_hour, 3600)
    app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in s.frontend_origins.split(",") if o.strip()], allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if int(request.headers.get("content-length") or 0) > MAX_BODY:
            return err(413, "payload_too_large", "Request body is too large.")
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return resp

    @app.exception_handler(RequestValidationError)
    async def _validation(request, exc):
        details = [{"field": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
        return err(422, "validation_error", "Some fields are invalid.", details=details)

    @app.exception_handler(Exception)
    async def _unhandled(request, exc):
        log.exception("unhandled error")
        return err(500, "internal_error", "Something went wrong.")

    app.include_router(router)
    fd = Path(s.frontend_dir)
    if (fd / "index.html").exists():
        app.mount("/", StaticFiles(directory=fd, html=True), name="site")
    return app


app = create_app()
