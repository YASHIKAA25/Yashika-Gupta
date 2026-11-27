"""Run from the backend folder:  python check_groq.py
Shows whether your Groq key works and which models it can use right now."""
import httpx

from app.config import Settings

s = Settings()
key = s.groq_api_key.strip()
print("Key found in .env:", "yes" if key else "NO (check .env location/name)")
print("Configured model :", s.groq_model)
if not key:
    raise SystemExit(1)
h = {"Authorization": f"Bearer {key}"}
base = s.groq_base_url.rstrip("/")
try:
    r = httpx.get(base + "/models", headers=h, timeout=20)
except Exception as e:
    raise SystemExit(f"Could not reach Groq: {e!r}  (network/VPN/firewall?)")
print("GET /models      :", r.status_code)
if r.status_code != 200:
    raise SystemExit(f"Key problem: {r.text[:300]}")
ids = sorted(m["id"] for m in r.json()["data"])
print("Models for your key:\n  " + "\n  ".join(ids))
if s.groq_model not in ids:
    print(f"\n>>> '{s.groq_model}' is NOT in that list. Put one of the chat models above into GROQ_MODEL in .env.")
else:
    payload = {"model": s.groq_model, "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 64}
    if "gpt-oss" in s.groq_model:
        payload["reasoning_effort"] = "low"
    t = httpx.post(base + "/chat/completions", headers=h, json=payload, timeout=30)
    print("\nTest chat        :", t.status_code, t.text[:300])
