"""대본(Script) 데이터 구조, Claude structured output 스키마, 길이 검사."""

from __future__ import annotations

from pydantic import BaseModel

# 슬라이드에 들어갈 글자 수 한도 (넘으면 글씨가 너무 작아지거나 잘림)
LIMITS = {
    "title": 22,
    "hook": 32,
    "narration": 34,
    "dialogue": 46,
    "dialogues_per_panel": 2,
    "summary_point": 48,
    "summary_min": {"info": 3, "daily": 2},
    "summary_max": {"info": 5, "daily": 3},
}


class Dialogue(BaseModel):
    speaker: str
    text: str


class Panel(BaseModel):
    scene: str          # 이미지 모델용 영어 장면 묘사
    narration: str      # 컷 상단 짧은 내레이션 (없으면 "")
    dialogues: list[Dialogue]


class Source(BaseModel):
    title: str
    url: str


class Script(BaseModel):
    title: str
    hook: str
    cover_scene: str
    panels: list[Panel]
    summary_points: list[str]
    caption: str
    hashtags: list[str]
    sources: list[Source]


def _obj(props: dict) -> dict:
    return {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }


_STR = {"type": "string"}

SCRIPT_SCHEMA = _obj({
    "title": _STR,
    "hook": _STR,
    "cover_scene": _STR,
    "panels": {"type": "array", "items": _obj({
        "scene": _STR,
        "narration": _STR,
        "dialogues": {"type": "array", "items": _obj({"speaker": _STR, "text": _STR})},
    })},
    "summary_points": {"type": "array", "items": _STR},
    "caption": _STR,
    "hashtags": {"type": "array", "items": _STR},
    "sources": {"type": "array", "items": _obj({"title": _STR, "url": _STR})},
})

CHECK_SCHEMA = _obj({
    "ok": {"type": "boolean"},
    "problems": {"type": "array", "items": _STR},
})


def lint_script(script: Script, panels: int, cast: list[str], kind: str = "info") -> list[str]:
    """슬라이드에 넣기 전에 고쳐야 할 문제 목록. 빈 리스트면 통과."""
    L = LIMITS
    problems: list[str] = []
    if len(script.title) > L["title"]:
        problems.append(f"title 이 {len(script.title)}자예요. {L['title']}자 이하로 줄여주세요.")
    if len(script.hook) > L["hook"]:
        problems.append(f"hook 이 {len(script.hook)}자예요. {L['hook']}자 이하로 줄여주세요.")
    if len(script.panels) != panels:
        problems.append(f"panels 는 정확히 {panels}개여야 해요 (지금 {len(script.panels)}개).")
    for i, p in enumerate(script.panels, 1):
        if len(p.narration) > L["narration"]:
            problems.append(f"{i}컷 narration 이 {len(p.narration)}자예요. {L['narration']}자 이하로.")
        if len(p.dialogues) > L["dialogues_per_panel"]:
            problems.append(f"{i}컷 대사가 {len(p.dialogues)}개예요. {L['dialogues_per_panel']}개 이하로.")
        if not p.dialogues and not p.narration:
            problems.append(f"{i}컷에 대사도 내레이션도 없어요.")
        for d in p.dialogues:
            if len(d.text) > L["dialogue"]:
                problems.append(f"{i}컷 '{d.text[:12]}…' 대사가 {len(d.text)}자예요. {L['dialogue']}자 이하로.")
            if d.speaker not in cast:
                problems.append(f"{i}컷 화자 '{d.speaker}' 는 등장인물({', '.join(cast)})이 아니에요.")
    n, lo, hi = len(script.summary_points), L["summary_min"][kind], L["summary_max"][kind]
    if not lo <= n <= hi:
        problems.append(f"summary_points 는 {lo}~{hi}개여야 해요 (지금 {n}개).")
    for s in script.summary_points:
        if len(s) > L["summary_point"]:
            problems.append(f"정리 문장 '{s[:12]}…' 이 {len(s)}자예요. {L['summary_point']}자 이하로.")
    return problems
