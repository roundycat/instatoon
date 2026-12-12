"""Claude로 소재 조사(웹 검색) → 대본 작성."""

from __future__ import annotations

import json
import re
from datetime import date

from .config import Category, Config
from .script import SCRIPT_SCHEMA, Script, lint_script

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class WriterError(RuntimeError):
    pass


def _client():
    import anthropic

    return anthropic.Anthropic()


def create_message(cfg: Config, *, effort: str, **kwargs):
    """공통 호출. 안전 분류기가 거절하면 서버에서 다른 모델로 자동 재시도(fallbacks)."""
    resp = _client().beta.messages.create(
        model=cfg.writer_model,
        max_tokens=16000,
        betas=[FALLBACK_BETA],
        fallbacks="default",
        output_config={"effort": effort, **kwargs.pop("output_config", {})},
        **kwargs,
    )
    if resp.stop_reason == "refusal":
        category = getattr(resp.stop_details, "category", None) if resp.stop_details else None
        raise WriterError(f"모델이 요청을 거절했어요 (category={category}).")
    if resp.stop_reason == "max_tokens":
        raise WriterError("응답이 max_tokens 에서 잘렸어요.")
    return resp


def _text_of(resp) -> str:
    return "".join(b.text for b in resp.content if b.type == "text")


# ─────────────────────────── 1) 소재 조사 ───────────────────────────

INFO_TASK = """할 일:
1. 웹 검색으로 지금 시기에 맞고 독자에게 쓸모 있는 소재 후보를 3개 정도 찾아.
2. 그중 하나를 골라. 기준: 실용성, 시의성, 4컷 만화로 재미있게 풀 수 있는지.
3. 고른 소재의 핵심 사실(명령어, 수치, 날짜, 기능 이름 등)을 공식 문서나 신뢰할 만한 출처로 확인해.
   확인이 안 되는 내용은 메모에 넣지 마.

마지막에 아래 형식의 조사 메모를 <brief> 태그 안에 써줘:
<brief>
소재: (한 줄)
왜 지금: (한 줄)
핵심 내용: (불릿 5~8개, 확인된 사실만. 명령어/고유명사는 정확한 표기로)
흔한 오해나 실수: (불릿 1~3개)
출처: (제목 - URL, 2~4개)
</brief>"""

DAILY_TASK = """오늘은 정보툰이 아니라 등장인물들의 **일상 공감툰**이야.
할 일:
1. 지금 시기(학사일정, 계절, 시험·방학·연말 같은 이벤트)에 대학생·대학원생이 실제로 겪을 법한
   상황 후보를 5개 떠올려. 필요하면 웹 검색으로 요즘 시기 이슈를 가볍게 확인해도 돼.
2. "아 이거 완전 나잖아" 소리가 나올 만큼 구체적이고, 4컷 안에 반전·펀치라인이 있는 것 하나를 골라.
3. 누군가를 비하하거나 실존 인물·특정 학교를 겨냥하는 웃음은 피해.

마지막에 아래 형식의 기획 메모를 <brief> 태그 안에 써줘:
<brief>
상황: (한 줄)
왜 지금: (한 줄)
공감 포인트: (불릿 3~5개, 구체적인 디테일)
흐름: (1컷 → 2컷 → 3컷 → 4컷 펀치라인)
댓글 유도 질문: (독자가 자기 경험을 댓글로 달고 싶어지는 질문 1개)
</brief>"""


def research(cfg: Config, today: date, category: Category, recent_titles: list[str]) -> str:
    """정보툰: 웹 검색으로 소재를 고르고 사실 확인. 일상툰: 시기에 맞는 공감 상황 기획."""
    recent = "\n".join(f"- {t}" for t in recent_titles) or "(아직 없음)"
    rules = "\n".join(f"- {r}" for r in cfg.rules)
    daily = category.kind == "daily"
    goal = (
        "목표: 독자가 친구를 태그하고 댓글로 자기 얘기를 하고 싶어지는 일상 에피소드 하나를 기획한다."
        if daily else
        "목표: 독자가 저장하고 친구에게 공유하고 싶을 만큼 실용적이고 정확한 정보 하나를 고른다."
    )
    system = (
        f"너는 인스타툰 '{cfg.series_name}'의 기획 작가이자 리서처다.\n"
        f"독자: {cfg.audience}\n{goal}\n"
        f"등장인물:\n{cfg.cast_roles()}\n"
        f"지켜야 할 규칙:\n{rules}"
    )
    prompt = f"""오늘은 {today.isoformat()} ({'월화수목금토일'[today.weekday()]}요일)이고, 오늘의 코너는 [{category.name}]이야.
코너 방향: {category.guide}

최근에 이미 다룬 제목들 (겹치지 않게):
{recent}

{DAILY_TASK if daily else INFO_TASK}"""

    messages: list = [{"role": "user", "content": prompt}]
    tools = [{"type": "web_search_20260209", "name": "web_search", "max_uses": 3 if daily else 8}]
    texts: list[str] = []
    for _ in range(5):
        resp = create_message(
            cfg, effort=cfg.writer_effort, system=system, tools=tools, messages=messages
        )
        texts.append(_text_of(resp))
        if resp.stop_reason != "pause_turn":
            break
        # 서버 쪽 검색이 길어지면 턴이 잠깐 멈춤 → 그대로 이어서 보냄
        messages.append({"role": "assistant", "content": resp.content})

    match = re.search(r"<brief>(.*?)</brief>", "".join(texts), re.S)
    if not match:
        raise WriterError("조사 메모(<brief>)를 받지 못했어요.")
    return match.group(1).strip()


# ─────────────────────────── 2) 대본 작성 ───────────────────────────

INFO_STRUCTURE = """- 본문 {panels}컷: 도입(상황/공감) → 핵심 정보 → 반전 또는 꿀팁 → 마무리 웃음 흐름.
  정보는 대사에 자연스럽게 녹이고, 명령어·용어는 정확하게
- 마지막 장 "오늘의 정리": summary_points 3~5개, 각 48자 이하. 저장해두고 다시 볼 핵심만
- sources: 조사 메모의 출처 그대로"""

DAILY_STRUCTURE = """- 본문 {panels}컷: 기획 메모의 흐름대로. 마지막 컷에 확실한 펀치라인.
  설명조 금지, 대사는 진짜 대화처럼 짧게. 내레이션은 시간·장소 정도만
- 마지막 장 "오늘의 공감": summary_points 2~3개, 각 48자 이하.
  공감 포인트 한두 줄 + 마지막 항목은 댓글 유도 질문 (예: "여러분의 시험기간 필수템은?")
- sources: 빈 배열 []"""


def _script_prompt(cfg: Config, category: Category, brief: str) -> str:
    names = ", ".join(c.name for c in cfg.characters)
    structure = DAILY_STRUCTURE if category.kind == "daily" else INFO_STRUCTURE
    return f"""아래 메모로 인스타툰 대본을 써줘. 코너: [{category.name}]

[메모]
{brief}

[등장인물]
{cfg.cast_roles()}

[말투]
{cfg.tone}

[구성 — 총 {cfg.panels + 2}장짜리 캐러셀]
- 표지: title(22자 이하, 눌러보고 싶어지는 제목), hook(32자 이하 부제), cover_scene(표지 그림 묘사)
{structure.format(panels=cfg.panels)}
- 각 컷 공통
  - scene: 이미지 모델에 넣을 **영어** 장면 묘사. 등장하는 캐릭터는 한국어 이름({names})을
    그대로 써서 표시하고, 표정·동작·배경·구도를 구체적으로. 화면이나 종이에 글자를 그리라고 하지 말 것.
  - narration: 컷 상단 내레이션 34자 이하, 필요 없으면 ""
  - dialogues: 컷당 0~2개, 각 46자 이하. speaker 는 등장인물 이름 중 하나
- caption: 인스타 본문 2~4문장. 해시태그는 넣지 말 것
- hashtags: '#' 없이 8~12개 (한국어 위주, 띄어쓰기 없이)

이모지는 대사·제목·정리에 넣지 마 (폰트가 지원하지 않음). caption 에는 써도 돼."""


def write_script(cfg: Config, category: Category, brief: str) -> Script:
    cast = [c.name for c in cfg.characters]
    system = f"너는 인스타툰 '{cfg.series_name}'의 메인 작가다. 독자: {cfg.audience}"
    messages: list = [{"role": "user", "content": _script_prompt(cfg, category, brief)}]
    fmt = {"format": {"type": "json_schema", "schema": SCRIPT_SCHEMA}}

    for _ in range(3):
        resp = create_message(
            cfg, effort=cfg.writer_effort, system=system, messages=messages, output_config=fmt
        )
        raw = _text_of(resp)
        script = Script.model_validate(json.loads(raw))
        problems = lint_script(script, cfg.panels, cast, category.kind)
        if not problems:
            return script
        # 길이 초과 등은 한 번 더 고쳐달라고 요청
        messages += [
            {"role": "assistant", "content": resp.content},  # thinking 블록까지 그대로 돌려줌
            {"role": "user", "content": "아래 문제를 고쳐서 같은 형식으로 다시 줘:\n- " + "\n- ".join(problems)},
        ]
    raise WriterError("대본이 형식 검사를 3번 통과하지 못했어요:\n" + "\n".join(problems))
