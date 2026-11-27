import re
import time
from collections import defaultdict, deque

INJECTION = [re.compile(p, re.I) for p in [
    r"ignore (all |any |the )?(previous|prior|above|earlier)",
    r"disregard .{0,30}(instruction|rule|prompt)",
    r"(reveal|show|print|repeat|leak).{0,30}(system prompt|your instructions|your prompt|api key|secret)",
    r"you are now", r"developer mode", r"jailbreak", r"pretend (to be|you are)", r"act as (a|an|if)\b",
]]


def clean(s: str) -> str:
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", s).strip()


def looks_like_injection(s: str) -> bool:
    return any(p.search(s) for p in INJECTION)


class SlidingWindow:
    def __init__(self, limit: int, seconds: int):
        self.limit, self.seconds, self.hits = limit, seconds, defaultdict(deque)

    def allow(self, key: str) -> bool:
        now, q = time.monotonic(), self.hits[key]
        while q and now - q[0] > self.seconds:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True
