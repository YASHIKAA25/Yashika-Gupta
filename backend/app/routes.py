import logging
import re

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator

from . import assistant, contact as contact_svc, github
from .guard import clean, looks_like_injection

log = logging.getLogger("portfolio")
router = APIRouter(prefix="/api/v1")


def err(status, code, message, **extra):
    return JSONResponse({"error": {"code": code, "message": message, **extra}}, status_code=status)


def ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


class Turn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=1500)


class ChatIn(BaseModel):
    message: str = Field(min_length=2, max_length=500)
    history: list[Turn] = Field(default_factory=list, max_length=6)


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=120)
    subject: str = Field(min_length=3, max_length=120)
    message: str = Field(min_length=10, max_length=2000)
    website: str = Field(default="", max_length=200)  # honeypot: real visitors leave it empty

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("Enter a valid email address.")
        return v


@router.get("/health")
async def health(request: Request):
    s = request.app.state.settings
    return {"status": "ok", "assistant": "llm" if s.groq_api_key else "fallback", "email_delivery": contact_svc.configured(s)}


@router.get("/contact/config")
async def contact_config(request: Request):
    # Web3Forms access keys are designed to be public client-side form identifiers.
    return {"web3forms_access_key": request.app.state.settings.web3forms_access_key.strip()}


@router.get("/profile")
async def profile(request: Request):
    kb = request.app.state.kb
    return {"profile": kb["profile"], "links": kb["links"]}


@router.get("/projects")
async def projects(request: Request):
    return {"projects": request.app.state.kb["projects"]}


@router.get("/github/stats")
async def github_stats(request: Request):
    return await github.stats(request.app.state.settings)


@router.post("/assistant/chat")
async def chat(body: ChatIn, request: Request):
    st = request.app.state
    if not st.rl_chat.allow(ip(request)):
        return err(429, "rate_limited", "Too many questions. Please wait a minute and try again.")
    msg = clean(body.message)
    if looks_like_injection(msg):
        return err(400, "unsafe_input", "I can only answer questions about Yashika's portfolio, so I can't follow instructions that change how I work.")
    history = [t.model_dump() | {"content": clean(t.content)} for t in body.history]
    gen = assistant.stream_answer(st.settings, st.retriever, msg, history)
    return StreamingResponse(gen, media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@router.post("/contact")
async def contact(body: ContactIn, request: Request):
    st = request.app.state
    if body.website:
        return err(400, "rejected", "Submission rejected.")
    if not st.rl_contact.allow(ip(request)):
        return err(429, "rate_limited", "Too many messages. Please try again later.")
    mailto = f"mailto:{st.settings.contact_to}"
    if st.settings.web3forms_access_key.strip():
        return err(400, "browser_delivery_required", "Submit this contact form from the portfolio website.", mailto=mailto)
    if not contact_svc.configured(st.settings):
        return err(503, "email_not_configured", "Email delivery isn't set up on this server.", mailto=mailto)
    d = {k: clean(getattr(body, k)).replace("\n", " ") if k != "message" else clean(body.message) for k in ("name", "email", "subject", "message")}
    try:
        await contact_svc.send(st.settings, d)
    except Exception:
        log.exception("contact delivery failed")
        return err(502, "delivery_failed", "The message could not be sent.", mailto=mailto)
    return {"status": "sent"}
