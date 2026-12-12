"""API 키 없이 돌아가는 테스트: 설정, 대본 검사, 캡션, 슬라이드 조립, 텔레그램 승인 로직."""

from datetime import date

import pytest
from PIL import Image

from toon import instagram, telegram
from toon.caption import MAX_CHARS, build_caption, normalize_tags
from toon.compose import H, W, Composer, clean, wrap
from toon.config import load_config
from toon.pipeline import DEMO_SCRIPT, demo
from toon.script import Script, lint_script


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture
def script():
    return Script.model_validate(DEMO_SCRIPT)


# ── 설정 ──
def test_weekday_categories(cfg):
    assert cfg.category_for(date(2026, 12, 9)).kind == "daily"   # 수요일: 연구실 일상
    assert cfg.category_for(date(2026, 12, 13)).kind == "daily"  # 일요일: 캠퍼스 일상
    assert cfg.category_for(date(2026, 12, 8)).kind == "info"    # 화요일: 개발 꿀팁


def test_thursday_alternates_weekly(cfg):
    a = cfg.category_for(date(2026, 12, 10)).name
    b = cfg.category_for(date(2026, 12, 17)).name
    assert a != b and {a, b} == {"취업·인턴", "IT 뉴스 해설"}


# ── 대본 검사 ──
def test_demo_script_passes_lint(cfg, script):
    assert lint_script(script, cfg.panels, [c.name for c in cfg.characters]) == []


def test_lint_catches_problems(cfg, script):
    script.title = "가" * 40
    script.panels[0].dialogues[0].speaker = "모르는사람"
    script.panels = script.panels[:3]
    problems = lint_script(script, cfg.panels, [c.name for c in cfg.characters])
    assert any("title" in p for p in problems)
    assert any("모르는사람" in p for p in problems)
    assert any("정확히 4개" in p for p in problems)


def test_daily_allows_fewer_summary_points(cfg, script):
    script.summary_points = script.summary_points[:2]
    cast = [c.name for c in cfg.characters]
    assert lint_script(script, cfg.panels, cast, "daily") == []
    assert lint_script(script, cfg.panels, cast, "info") != []


# ── 캡션 ──
def test_caption_limits(cfg, script):
    script.caption = "아주 긴 본문 " * 400
    script.hashtags = [f"태그{i}" for i in range(50)]
    cap = build_caption(cfg, script)
    assert len(cap) <= MAX_CHARS
    assert cap.count("#") <= 30


def test_normalize_tags():
    assert normalize_tags(["#깃", "깃", "코딩 공부", " "]) == ["깃", "코딩공부"]


# ── 슬라이드 ──
def test_clean_strips_emoji():
    assert clean("안녕 🐹 하세요 ✨") == "안녕 하세요"


def test_wrap_fits_width(cfg):
    font = Composer(cfg).fonts.get(40)
    for line in wrap("아주아주아주아주아주아주아주아주아주아주긴단어가 들어간 문장입니다 " * 3, font, 500):
        assert font.getlength(line) <= 500


def test_demo_renders_instagram_slides(cfg, tmp_path):
    slides = demo(cfg, tmp_path)
    assert len(slides) == cfg.panels + 2
    for path in slides:
        img = Image.open(path)
        assert img.size == (W, H) and img.format == "JPEG"


# ── 텔레그램 승인 ──
class FakeTelegram(telegram.Telegram):
    def __init__(self, updates):
        super().__init__("TOKEN", "111")
        self.updates, self.calls = updates, []

    def _call(self, method, files=None, http_timeout=60, **params):
        self.calls.append(method)
        if method == "getUpdates":
            batch, self.updates = self.updates, []
            return batch
        return {}


def _press(update_id, data, chat_id=111):
    return {"update_id": update_id, "callback_query": {
        "id": f"cb{update_id}", "data": data,
        "message": {"message_id": 1, "chat": {"id": chat_id}}}}


def test_approve_button(monkeypatch):
    tg = FakeTelegram([_press(1, "approve:2026-12-10")])
    assert tg.wait_for_decision("2026-12-10", timeout_s=5) == "approve"


def test_ignores_old_post_and_other_chat():
    tg = FakeTelegram([
        _press(1, "approve:2026-12-09"),             # 어제 버튼
        _press(2, "approve:2026-12-10", chat_id=999),  # 남의 채팅방
        _press(3, "reject:2026-12-10"),
    ])
    assert tg.wait_for_decision("2026-12-10", timeout_s=5) == "reject"


def test_timeout_returns_none():
    tg = FakeTelegram([])
    assert tg.wait_for_decision("2026-12-10", timeout_s=1) is None


# ── 인스타 에러에 토큰이 안 새는지 ──
def test_instagram_error_hides_token(monkeypatch):
    class Resp:
        status_code = 400
        text = "bad"
        def json(self):
            return {"error": {"message": "Invalid parameter", "code": 100}}

    monkeypatch.setattr(instagram.requests, "request", lambda *a, **k: Resp())
    ig = instagram.Instagram("v25.0", token="SECRET_TOKEN", user_id="1")
    with pytest.raises(instagram.InstagramError) as e:
        ig.publish_carousel(["https://x/1.jpg", "https://x/2.jpg"], "cap")
    assert "SECRET_TOKEN" not in str(e.value)
    assert "Invalid parameter" in str(e.value)
