"""Laneway mobile client with local test doubles for sessions, rights and bookings."""

import asyncio
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, FastAPI, Header, Request, Response, Security
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import APIKeyCookie
from redis.asyncio import Redis
from starlette.exceptions import HTTPException

from . import events, guide, store
from .models import (
    Consent,
    Copy,
    Correction,
    Error,
    Fault,
    Message,
    Reply,
    Session,
    Slot,
    Station,
    View,
)

ROOT = "/api/v1"
COOKIE = "laneway_candidate"
STATIC = Path(__file__).resolve().parents[1] / "static"
if not STATIC.is_dir():
    STATIC = Path(__file__).resolve().parents[1] / "ui/dist"


@asynccontextmanager
async def life(app):
    app.state.pool = await store.open_pool()
    app.state.cache = Redis.from_url(
        os.environ["CACHE_URL"], socket_timeout=0.4, socket_connect_timeout=0.4
    )
    worker = asyncio.create_task(events.relay(app.state.pool))
    try:
        yield
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker
        await app.state.cache.aclose()
        await app.state.pool.close()


app = FastAPI(
    title="栖行 · Laneway mock services",
    version="1.0.0",
    description="Synthetic applicant fixture for H5. This local server neither contacts a model nor makes hiring decisions.",
    docs_url=None,
    redoc_url=None,
    openapi_url=ROOT + "/openapi.json",
    lifespan=life,
    redirect_slashes=False,
)
api = APIRouter(
    prefix=ROOT, responses={k: {"model": Error} for k in (400, 401, 403, 404, 409, 413, 422, 503)}
)
auth = APIKeyCookie(name=COOKIE, auto_error=False)
Token = Annotated[str | None, Security(auth)]
Revision = Annotated[int, Header(alias="X-Revision", ge=1)]
Operation = Annotated[UUID, Header(alias="Idempotency-Key")]


def err(status, code, msg):
    return JSONResponse({"code": code, "message": msg}, status_code=status)


@app.exception_handler(Fault)
async def fault(request, exc):
    return err(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return err(422, "INVALID", "格式不正确，请使用演示选项。")


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return err(exc.status_code, "HTTP_" + str(exc.status_code), "无法访问当前资源。")


app.add_middleware(GZipMiddleware, minimum_size=640)


@app.middleware("http")
async def guard(request: Request, call_next):
    try:
        origin = request.headers.get("origin")
        if request.method not in ("HEAD", "GET") and (
            (origin and origin != str(request.base_url).rstrip("/"))
            or request.headers.get("sec-fetch-site") == "cross-site"
        ):
            result = err(403, "ORIGIN", "仅接受本站操作。")
        elif (
            request.method in ("PATCH", "POST", "PUT")
            and request.headers.get("content-type", "").split(";")[0].strip() != "application/json"
        ):
            result = err(400, "JSON_REQUIRED", "请使用 JSON。")
        elif request.method not in ("HEAD", "GET") and (
            not request.headers.get("content-length", "0").isdigit()
            or int(request.headers.get("content-length", "0")) > 4096
            or "transfer-encoding" in request.headers
        ):
            result = err(413, "SIZE", "请求过长。")
        else:
            result = await call_next(request)
    except Exception:
        result = err(503, "BUSY", "服务暂时没有响应，请稍后重试。")
    result.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'none'; connect-src 'self'; img-src 'self' data:",
            "Permissions-Policy": "geolocation=(), camera=(), microphone=(self)",
        }
    )
    return result


@api.get("/ready", tags=["operations"])
async def ready(request: Request) -> dict[str, bool]:
    return {
        "postgres": await request.app.state.pool.fetchval("SELECT 1") == 1,
        "valkey": await request.app.state.cache.ping(),
    }


@api.post("/agent/sessions", tags=["sessions"])
async def create(request: Request, form: Consent, response: Response, token: Token) -> Session:
    """No session is created before explicit, current, time-bounded consent."""
    sid, key = await store.start(request.app.state.pool, form, token)
    if key:
        response.set_cookie(
            COOKIE,
            key,
            max_age=86400,
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="strict",
            path=ROOT,
        )
    return Session(session_id=sid)


@api.get("/continuity", tags=["sessions"])
async def restore(request: Request, response: Response, token: Token) -> View | None:
    if not token:
        return None
    try:
        return await store.current(request.app.state.pool, token)
    except Fault as exc:
        if exc.status != 401:
            raise
        response.delete_cookie(COOKIE, path=ROOT)
        return None


@api.post("/agent/sessions/{session_id}/messages", tags=["sessions"])
async def message(
    request: Request,
    session_id: UUID,
    message: Message,
    token: Token,
    revision: Revision,
    operation: Operation,
) -> Reply:
    state = await store.change(
        request.app.state.pool,
        token,
        revision,
        operation,
        "message",
        lambda s, t: guide.ask(s, message.text, t),
        session_id,
    )
    reply = state["history"][-1] if state["history"] else None
    text = (reply.get("policy") or {}).get("answer", reply["text"]) if reply else state["question"]
    return Reply(
        reply=text,
        progress=state["progress"],
        quick_replies=state["quick_replies"],
        actions=state["actions"],
    )


@api.post("/me/handoff", tags=["rights"])
async def assist(request: Request, token: Token, revision: Revision, operation: Operation) -> View:
    return await store.change(
        request.app.state.pool, token, revision, operation, "assist", lambda s, t: guide.human(s)
    )


@api.post("/me/resume", tags=["sessions"])
async def unpause(request: Request, token: Token, revision: Revision, operation: Operation) -> View:
    return await store.change(
        request.app.state.pool, token, revision, operation, "resume", lambda s, t: guide.resume(s)
    )


@api.get("/me", tags=["rights"])
async def profile(request: Request, token: Token) -> View:
    return await store.current(request.app.state.pool, token)


@api.patch("/me", tags=["rights"])
async def correct(
    request: Request, body: Correction, token: Token, revision: Revision, operation: Operation
) -> View:
    return await store.change(
        request.app.state.pool,
        token,
        revision,
        operation,
        "change",
        lambda s, t: guide.correct(s, body.field, body.value, t),
    )


@api.get("/me/export", tags=["rights"])
async def export(request: Request, response: Response, token: Token) -> Copy:
    state = await profile(request, token)
    response.headers["Content-Disposition"] = 'attachment; filename="laneway-sample.json"'
    return Copy(
        candidate=state["candidate"],
        display=state["display"],
        booking=state["booking"],
        completed_fields=state["progress"]["fields"],
        consent_purpose=guide.PURPOSE,
        exported_at=guide.now(),
    )


@api.delete("/me", tags=["rights"])
async def remove(request: Request, response: Response, token: Token) -> dict[str, bool]:
    await store.forget(request.app.state.pool, token)
    response.delete_cookie(COOKIE, path=ROOT, httponly=True, samesite="strict")
    return {"deleted": True}


@api.get("/stations", tags=["appointments"])
async def list_stations(request: Request, token: Token) -> list[Station]:
    state = await profile(request, token)
    if state["mode"] not in ("ready", "booked"):
        raise Fault(403, "INCOMPLETE", "请先完成七项报名。")
    return await store.public_slots(request.app.state.cache, guide.now())


@api.post("/bookings", tags=["appointments"])
async def book(
    request: Request, slot: Slot, token: Token, revision: Revision, operation: Operation
) -> View:
    return await store.change(
        request.app.state.pool,
        token,
        revision,
        operation,
        "book",
        lambda s, t: store.reserve(s, t, slot),
    )


@api.put("/bookings/{booking_id}", tags=["appointments"])
async def reschedule(
    request: Request,
    booking_id: UUID,
    slot: Slot,
    token: Token,
    revision: Revision,
    operation: Operation,
) -> View:
    return await store.change(
        request.app.state.pool,
        token,
        revision,
        operation,
        "replace",
        lambda s, t: store.reserve(s, t, slot, booking_id),
    )


@api.delete("/bookings/{booking_id}", tags=["appointments"])
async def cancel(
    request: Request, booking_id: UUID, token: Token, revision: Revision, operation: Operation
) -> View:
    return await store.change(
        request.app.state.pool,
        token,
        revision,
        operation,
        "cancel",
        lambda s, t: store.reserve(s, t, None, booking_id),
    )


@api.post("/mock/receipts", tags=["events"])
async def accept_event(
    request: Request,
    x_event_time: Annotated[str, Header()] = "",
    x_signature: Annotated[str, Header()] = "",
) -> dict[str, str]:
    """Local synthetic sink. Signed bytes are timestamp, a dot, and the raw JSON."""
    return await events.receive(
        request.app.state.pool, x_event_time, x_signature, await request.body()
    )


app.include_router(api)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/{asset}", include_in_schema=False)
async def file(asset: str):
    if asset not in ("laneway.js", "laneway.css", "mark.svg"):
        raise HTTPException(404)
    return FileResponse(STATIC / asset)
