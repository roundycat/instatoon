"""인스타 본문(캡션) 만들기. 인스타 제한: 2,200자, 해시태그 30개."""

from __future__ import annotations

import re

from .config import Config
from .script import Script

MAX_CHARS = 2200
MAX_TAGS = 30


def normalize_tags(tags: list[str]) -> list[str]:
    seen: list[str] = []
    for t in tags:
        t = re.sub(r"[\s#]+", "", t)
        if t and t not in seen:
            seen.append(t)
    return seen[:MAX_TAGS]


def build_caption(cfg: Config, script: Script, kind: str = "info") -> str:
    points = "\n".join(f"✔️ {p}" for p in script.summary_points)
    sources = "\n".join(f"- {s.title}" for s in script.sources[:3])
    tags = " ".join(f"#{t}" for t in normalize_tags(cfg.base_hashtags + script.hashtags))

    label = "💬 오늘의 공감" if kind == "daily" else "📌 오늘의 정리"
    parts = [script.caption.strip(), f"{label}\n{points}"]
    if sources:
        parts.append(f"🔗 참고\n{sources}")
    if cfg.caption_footer:
        parts.append(cfg.caption_footer)
    body = "\n\n".join(parts)

    room = MAX_CHARS - len(tags) - 2
    if len(body) > room:
        body = body[: room - 1].rstrip() + "…"
    return f"{body}\n\n{tags}"
