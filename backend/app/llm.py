import json
import logging

import httpx

log = logging.getLogger("portfolio.llm")


class LLMError(Exception):
    pass


def build_payload(s, messages):
    p = {"model": s.groq_model, "messages": messages, "stream": True, "temperature": 0.2, "max_tokens": 1024}
    if "gpt-oss" in s.groq_model:  # reasoning models: keep thinking short so tokens go to the answer
        p["reasoning_effort"] = "low"
    return p


async def stream_chat(s, messages):
    """Stream tokens from Groq's OpenAI-compatible chat API. The key never leaves the server."""
    headers = {"Authorization": f"Bearer {s.groq_api_key.strip()}"}
    try:
        async with httpx.AsyncClient(timeout=s.llm_timeout) as c:
            async with c.stream("POST", s.groq_base_url.rstrip("/") + "/chat/completions", headers=headers, json=build_payload(s, messages)) as r:
                if r.status_code != 200:
                    body = (await r.aread()).decode("utf-8", "replace")[:400]
                    log.error("Groq returned %s for model %s: %s", r.status_code, s.groq_model, body)
                    raise LLMError(f"provider returned {r.status_code}")
                async for line in r.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    d = line[6:]
                    if d == "[DONE]":
                        break
                    delta = (json.loads(d).get("choices") or [{}])[0].get("delta", {})
                    if delta.get("content"):
                        yield delta["content"]
    except httpx.HTTPError as e:
        log.error("Groq request failed: %r", e)
        raise LLMError(str(e)) from e
