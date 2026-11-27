import math
import re
from collections import Counter

import httpx

TOK = re.compile(r"[a-z0-9+#.]+")
STOP = set("a an and are as at be by can do does for from has have how her hers him his i in is it its me my of on or she that the their there they this to was we what when where which who why will with you your about tell explain yashika".split())


def tok(s: str) -> list[str]:
    out = []
    for t in TOK.findall(s.lower()):
        t = t.strip(".")
        if len(t) > 3 and t.endswith("s"):
            t = t[:-1]
        if t and t not in STOP:
            out.append(t)
    return out


class TfidfRetriever:
    """Dependency-free keyword retriever. Same interface as EmbeddingRetriever."""

    def __init__(self, docs, min_score=0.1):
        self.docs, self.min_score = docs, min_score
        toks = [tok(d["title"] + " " + d["text"]) for d in docs]
        df = Counter(t for ts in toks for t in set(ts))
        n = len(docs)
        self.idf = {t: math.log((n + 1) / (c + 0.5)) + 1 for t, c in df.items()}
        self.vecs = [self._vec(ts) for ts in toks]

    def _vec(self, ts):
        v = {t: (1 + math.log(f)) * self.idf.get(t, 0) for t, f in Counter(ts).items()}
        n = math.sqrt(sum(x * x for x in v.values())) or 1
        return {t: x / n for t, x in v.items()}

    async def search(self, q, k=4):
        qv = self._vec(tok(q))
        scored = sorted(((sum(w * dv.get(t, 0) for t, w in qv.items()), d) for dv, d in zip(self.vecs, self.docs)), key=lambda x: -x[0])
        return [(s, d) for s, d in scored[:k] if s >= self.min_score]


class EmbeddingRetriever:
    """Embeddings via any OpenAI-compatible /embeddings endpoint; falls back to TF-IDF on failure."""

    def __init__(self, cfg, docs, fallback, min_score=0.3):
        self.cfg, self.docs, self.fb, self.min_score, self.dv = cfg, docs, fallback, min_score, None

    async def _embed(self, texts):
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(self.cfg.embedding_base_url.rstrip("/") + "/embeddings", headers={"Authorization": f"Bearer {self.cfg.embedding_api_key}"}, json={"model": self.cfg.embedding_model, "input": texts})
            r.raise_for_status()
            return [d["embedding"] for d in r.json()["data"]]

    async def search(self, q, k=4):
        try:
            if self.dv is None:
                self.dv = await self._embed([d["title"] + ". " + d["text"] for d in self.docs])
            qv = (await self._embed([q]))[0]
            cos = lambda a, b: sum(x * y for x, y in zip(a, b)) / ((math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))) or 1)
            scored = sorted(((cos(qv, v), d) for v, d in zip(self.dv, self.docs)), key=lambda x: -x[0])
            return [(s, d) for s, d in scored[:k] if s >= self.min_score]
        except Exception:
            return await self.fb.search(q, k)


def build_retriever(settings, docs):
    base = TfidfRetriever(docs)
    if settings.embedding_provider == "openai_compat" and settings.embedding_base_url and settings.embedding_model:
        return EmbeddingRetriever(settings, docs, base)
    return base
