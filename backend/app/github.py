import time
from datetime import datetime, timezone

import httpx

_cache: dict = {}


async def stats(s):
    key, c = s.github_username, _cache.get(s.github_username)
    if c and time.time() - c[0] < 600:
        return c[1]
    try:
        async with httpx.AsyncClient(timeout=8, headers={"Accept": "application/vnd.github+json", "User-Agent": "portfolio"}) as cl:
            u = await cl.get(f"https://api.github.com/users/{key}")
            u.raise_for_status()
            r = await cl.get(f"https://api.github.com/users/{key}/repos", params={"per_page": 100, "sort": "pushed"})
            r.raise_for_status()
        repos = [x for x in r.json() if not x.get("fork")]
        langs: dict = {}
        for x in repos:
            if x.get("language"):
                langs[x["language"]] = langs.get(x["language"], 0) + 1
        data = {
            "available": True, "source": "GitHub public API", "username": key,
            "public_repos": u.json().get("public_repos", len(repos)),
            "stars": sum(x.get("stargazers_count", 0) for x in repos),
            "languages": sorted(langs, key=langs.get, reverse=True),
            "recent": [{"name": x["name"], "url": x["html_url"], "stars": x["stargazers_count"], "language": x.get("language"), "pushed_at": x.get("pushed_at")} for x in repos[:5]],
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
        _cache[key] = (time.time(), data)
        return data
    except Exception:
        if c:
            return {**c[1], "stale": True}
        return {"available": False, "source": "GitHub public API", "username": key, "message": "GitHub data is unavailable right now."}
