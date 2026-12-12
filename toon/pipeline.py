"""하루치 툰 만들기(generate)와 올리기(publish)."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .caption import build_caption
from .compose import Composer
from .config import TIMEZONE, Config
from .script import Script


def today_kst() -> date:
    return datetime.now(ZoneInfo(TIMEZONE)).date()


def load_history(cfg: Config) -> list[dict]:
    if cfg.history_path.exists():
        return json.loads(cfg.history_path.read_text(encoding="utf-8"))
    return []


def save_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ensure_character_sheet(cfg: Config) -> bytes:
    """assets/character.png 가 없으면 하나 만들어서 저장 (이후 모든 컷의 기준이 됨)."""
    from . import artist

    path = cfg.character_sheet
    if not path.exists():
        print("! assets/character.png 가 없어서 새로 만들어요. 마음에 안 들면 `python -m toon character` 로 다시 고르세요.")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = artist.make_character_sheet(cfg, path.parent / "character_candidates", n=1)[0]
        path.write_bytes(tmp.read_bytes())
    return path.read_bytes()


def generate(cfg: Config, day: date | None = None) -> Path:
    from . import artist, writer

    day = day or today_kst()
    category = cfg.category_for(day)
    post_dir = cfg.posts_dir / day.isoformat()
    raw_dir = post_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    history = load_history(cfg)
    print(f"▶ {day} [{category.name}] ({'일상툰' if category.kind == 'daily' else '정보툰'})")

    print("1/4 소재 기획 중…")
    brief = writer.research(cfg, day, category, [h["title"] for h in history[-60:]])
    (post_dir / "brief.md").write_text(brief + "\n", encoding="utf-8")

    print("2/4 대본 쓰는 중…")
    script = writer.write_script(cfg, category, brief)
    save_json(post_dir / "script.json", script.model_dump())
    print(f"    제목: {script.title}")

    print("3/4 그림 그리는 중…")
    reference = ensure_character_sheet(cfg)
    scenes = [("cover", script.cover_scene)] + [(f"panel_{i}", p.scene) for i, p in enumerate(script.panels, 1)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(artist.draw, cfg, scene, reference, raw_dir / f"{name}.png") for name, scene in scenes]
        images = [f.result() for f in futures]

    print("4/4 슬라이드 조립 중…")
    slides = Composer(cfg).render_all(
        script, category.name, images[0], images[1:], post_dir / "slides", category.kind
    )
    caption = build_caption(cfg, script, category.kind)
    (post_dir / "caption.txt").write_text(caption + "\n", encoding="utf-8")

    save_json(post_dir / "meta.json", {
        "date": day.isoformat(),
        "category": category.name,
        "kind": category.kind,
        "title": script.title,
        "slides": [p.name for p in slides],
        "status": "generated",
        "created_at": datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds"),
    })
    history.append({"date": day.isoformat(), "category": category.name, "title": script.title})
    save_json(cfg.history_path, history)
    print(f"✔ {post_dir.relative_to(cfg.root)} ({len(slides)}장)")
    return post_dir


def ask_approval(cfg: Config, post_dir: Path, meta: dict, caption: str) -> bool:
    """텔레그램으로 미리보기를 보내고 ✅/❌ 를 기다림. 텔레그램 설정이 없으면 바로 통과."""
    from .telegram import Telegram

    tg = Telegram.from_env()
    if not cfg.telegram_approval:
        return True
    if tg is None:
        print("! TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID 가 없어서 승인 없이 바로 올려요.")
        return True

    post_id = meta["date"]
    slides = [post_dir / "slides" / name for name in meta["slides"]]
    tg.drain()
    tg.send_album(slides)
    hours = cfg.approval_timeout_s / 3600
    tg.send_text(
        f"[{meta['date']} · {meta['category']}] {meta['title']}\n\n{caption}\n\n"
        f"— {hours:g}시간 안에 눌러주세요 —",
        buttons=[("✅ 올리기", f"approve:{post_id}"), ("❌ 버리기", f"reject:{post_id}")],
    )
    print(f"▶ 텔레그램 승인 대기 (최대 {hours:g}시간)…")
    decision = tg.wait_for_decision(post_id, cfg.approval_timeout_s)

    if decision == "approve":
        return True
    if decision is None and cfg.publish_on_timeout:
        tg.send_text("시간이 지나서 설정대로 그냥 올릴게요.")
        return True
    meta["status"] = "rejected" if decision == "reject" else "expired"
    save_json(post_dir / "meta.json", meta)
    if decision is None:
        tg.send_text("시간이 지나서 올리지 않았어요. GitHub Actions 에서 publish 잡을 다시 실행하면 다시 물어볼게요.")
    print(f"✘ 업로드 안 함 ({meta['status']})")
    return False


def publish(cfg: Config, post_dir: Path, base_url: str) -> dict:
    """(텔레그램 승인 후) base_url/posts/<날짜>/slides/*.jpg 를 Instagram에 캐러셀로 올림."""
    from .instagram import Instagram, wait_until_public
    from .telegram import Telegram

    meta_path = post_dir / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("status") == "published":
        print(f"이미 올라간 게시물이에요: {meta.get('permalink')}")
        return meta
    if not base_url:
        raise SystemExit("이미지 공개 URL(base_url)이 없어요. --base-url 이나 config.yaml instagram.raw_base_url 을 지정하세요.")

    rel = post_dir.resolve().relative_to(cfg.root).as_posix()
    urls = [f"{base_url.rstrip('/')}/{rel}/slides/{name}" for name in meta["slides"]]
    caption = (post_dir / "caption.txt").read_text(encoding="utf-8").strip()

    if not ask_approval(cfg, post_dir, meta, caption):
        return meta

    print(f"▶ 업로드: {meta['title']} ({len(urls)}장)")
    wait_until_public(urls)
    result = Instagram(cfg.ig_api_version).publish_carousel(urls, caption)
    meta.update(status="published", **result,
                published_at=datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds"))
    save_json(meta_path, meta)
    print(f"✔ 게시 완료: {result['permalink']}")
    if tg := Telegram.from_env():
        tg.send_text(f"게시 완료! {result['permalink']}")
    return meta


# ─────────────────────────── API 없이 레이아웃 확인용 데모 ───────────────────────────

DEMO_SCRIPT = {
    "title": "커밋 메시지, 이렇게만 쓰자",
    "hook": "'수정', 'ㅇㅇ', 'final_진짜최종' 은 이제 그만",
    "cover_scene": "",
    "panels": [
        {"scene": "", "narration": "새벽 3시, 연구실",
         "dialogues": [{"speaker": "토토", "text": "선배 저 커밋 메시지 '수정'으로 30개 올렸어요!"},
                       {"speaker": "랩찌", "text": "…그럼 어디서 터졌는지 나중에 어떻게 찾을 건데?"}]},
        {"scene": "", "narration": "",
         "dialogues": [{"speaker": "랩찌", "text": "제목은 50자 안쪽, '무엇을 왜' 바꿨는지 명령형으로 써."},
                       {"speaker": "토토", "text": "예를 들면 'Fix login timeout on slow network' 요?"}]},
        {"scene": "", "narration": "팁: 타입을 앞에 붙이면 더 좋아요",
         "dialogues": [{"speaker": "랩찌", "text": "feat: 기능, fix: 버그, docs: 문서. 이렇게 앞에 붙여."}]},
        {"scene": "", "narration": "다음 날",
         "dialogues": [{"speaker": "교수님", "text": "토토 학생, 깃 로그가 논문보다 잘 읽히는군요."},
                       {"speaker": "토토", "text": "(선배… 이게 칭찬 맞죠?)"}]},
    ],
    "summary_points": [
        "제목은 50자 이내, 명령형으로 '무엇을' 바꿨는지",
        "본문에는 '왜' 바꿨는지 한 줄이라도 남기기",
        "feat / fix / docs 같은 타입 접두어로 한눈에 구분",
        "한 커밋에는 한 가지 변경만 담기",
    ],
    "caption": "커밋 메시지, 대충 쓰고 있었다면 오늘부터 이것만 지켜봐요. 3개월 뒤의 내가 고마워해요.",
    "hashtags": ["git", "깃", "커밋메시지", "개발꿀팁", "코딩공부", "컴공"],
    "sources": [{"title": "Conventional Commits 1.0.0", "url": "https://www.conventionalcommits.org/"},
                {"title": "Pro Git - Commit Guidelines", "url": "https://git-scm.com/book/en/v2"}],
}


def _placeholder_art(path: Path, label: str, hue: tuple[int, int, int]) -> Path:
    """그림 자리 표시용 단순한 햄스터 실루엣."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1024, 1024), hue)
    d = ImageDraw.Draw(img)
    d.ellipse((312, 330, 712, 760), fill="white", outline="#222222", width=10)  # 몸
    d.ellipse((392, 470, 492, 570), outline="#222222", width=12)  # 안경
    d.ellipse((532, 470, 632, 570), outline="#222222", width=12)
    d.line((492, 520, 532, 520), fill="#222222", width=10)
    d.ellipse((330, 580, 390, 620), fill="#F7B6C2")
    d.ellipse((634, 580, 694, 620), fill="#F7B6C2")
    d.rectangle((312, 700, 712, 900), fill="#2B3A67", outline="#222222", width=10)  # 후드티
    d.text((40, 40), label, fill="#222222")
    img.save(path)
    return path


def demo(cfg: Config, out_dir: Path | None = None) -> list[Path]:
    out_dir = out_dir or cfg.posts_dir / "demo"
    raw = out_dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    script = Script.model_validate(DEMO_SCRIPT)
    hues = [(255, 226, 198), (214, 234, 248), (220, 241, 222), (252, 228, 236), (236, 228, 252)]
    images = [_placeholder_art(raw / f"{i}.png", f"placeholder {i}", hues[i]) for i in range(5)]
    slides = Composer(cfg).render_all(script, "개발 꿀팁", images[0], images[1:], out_dir / "slides")
    (out_dir / "caption.txt").write_text(build_caption(cfg, script) + "\n", encoding="utf-8")
    return slides
