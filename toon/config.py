"""config.yaml 로딩. 무거운 라이브러리는 여기서 import 하지 않는다."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
TIMEZONE = "Asia/Seoul"


@dataclass
class Character:
    name: str
    role: str
    look: str


@dataclass
class Category:
    name: str
    guide: str
    kind: str = "info"  # info: 정보툰 / daily: 일상 공감툰


@dataclass
class Config:
    raw: dict[str, Any]
    root: Path = ROOT
    characters: list[Character] = field(default_factory=list)
    categories: dict[str, list[Category]] = field(default_factory=dict)

    # --- series ---
    @property
    def series_name(self) -> str:
        return self.raw["series"]["name"]

    @property
    def handle(self) -> str:
        return self.raw["series"].get("handle", "")

    @property
    def audience(self) -> str:
        return self.raw["series"]["audience"]

    @property
    def tone(self) -> str:
        return self.raw["series"]["tone"]

    # --- models ---
    @property
    def writer_model(self) -> str:
        return self.raw["models"]["writer"]

    @property
    def writer_effort(self) -> str:
        return self.raw["models"].get("writer_effort", "high")

    @property
    def checker_effort(self) -> str:
        return self.raw["models"].get("checker_effort", "medium")

    @property
    def image_model(self) -> str:
        return self.raw["models"]["image"]

    # --- content ---
    @property
    def style(self) -> str:
        return " ".join(self.raw["style"].split())

    @property
    def rules(self) -> list[str]:
        return list(self.raw.get("rules", []))

    @property
    def layout(self) -> dict[str, Any]:
        return self.raw["layout"]

    @property
    def panels(self) -> int:
        return int(self.layout.get("panels", 4))

    @property
    def caption_footer(self) -> str:
        return self.raw["caption"].get("footer", "").strip()

    @property
    def base_hashtags(self) -> list[str]:
        return list(self.raw["caption"].get("base_hashtags", []))

    @property
    def check_images(self) -> bool:
        return bool(self.raw["quality"].get("check_images", True))

    @property
    def max_image_attempts(self) -> int:
        return int(self.raw["quality"].get("max_image_attempts", 3))

    @property
    def telegram_approval(self) -> bool:
        return bool(self.raw.get("telegram", {}).get("approval", True))

    @property
    def approval_timeout_s(self) -> int:
        return int(self.raw.get("telegram", {}).get("timeout_minutes", 180)) * 60

    @property
    def publish_on_timeout(self) -> bool:
        return self.raw.get("telegram", {}).get("on_timeout", "skip") == "publish"

    @property
    def ig_api_version(self) -> str:
        return self.raw["instagram"].get("api_version", "v25.0")

    @property
    def raw_base_url(self) -> str:
        return self.raw["instagram"].get("raw_base_url", "")

    # --- paths ---
    @property
    def posts_dir(self) -> Path:
        return self.root / "posts"

    @property
    def history_path(self) -> Path:
        return self.root / "history.json"

    @property
    def character_sheet(self) -> Path:
        return self.root / "assets" / "character.png"

    def category_for(self, day: date) -> Category:
        """요일별 코너. 한 요일에 여러 개를 적으면 주마다 번갈아 가며 씀."""
        options = self.categories[WEEKDAYS[day.weekday()]]
        return options[day.isocalendar().week % len(options)]

    def cast_description(self) -> str:
        """이미지 프롬프트용 영어 캐릭터 묘사."""
        return "; ".join(f"{c.name}: {' '.join(c.look.split())}" for c in self.characters)

    def cast_roles(self) -> str:
        """대본 프롬프트용 한국어 캐릭터 소개."""
        return "\n".join(f"- {c.name}: {c.role}" for c in self.characters)


def load_config(path: Path | None = None) -> Config:
    path = path or ROOT / "config.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    cfg = Config(raw=raw, root=path.resolve().parent)
    cfg.characters = [Character(**c) for c in raw["characters"]]
    cfg.categories = {
        k: [Category(**c) for c in (v if isinstance(v, list) else [v])]
        for k, v in raw["categories"].items()
    }
    bad = [c.name for cs in cfg.categories.values() for c in cs if c.kind not in ("info", "daily")]
    if bad:
        raise ValueError(f"categories 의 kind 는 info 또는 daily 여야 해요: {bad}")
    missing = [d for d in WEEKDAYS if d not in cfg.categories]
    if missing:
        raise ValueError(f"config.yaml categories 에 요일이 빠졌어요: {missing}")
    return cfg
