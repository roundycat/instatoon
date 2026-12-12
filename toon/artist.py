"""Gemini 이미지 모델로 컷 그리기 + Claude 비전으로 검수."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path

from .config import Config
from .script import CHECK_SCHEMA


class ArtistError(RuntimeError):
    pass


def _gemini():
    from google import genai

    return genai.Client()  # GEMINI_API_KEY 환경변수 사용


def _png_bytes(data: bytes, max_side: int | None = None) -> bytes:
    from PIL import Image

    img = Image.open(io.BytesIO(data)).convert("RGB")
    if max_side and max(img.size) > max_side:
        img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def panel_prompt(cfg: Config, scene: str, avoid: list[str] | None = None) -> str:
    prompt = (
        f"{cfg.style}\n\n"
        f"Characters (match the attached reference sheet exactly — same species, colors, "
        f"glasses and clothes): {cfg.cast_description()}.\n\n"
        f"Scene: {scene}\n\n"
        "Square single comic panel. Only draw the characters named in the scene."
    )
    if avoid:
        prompt += "\n\nThe previous attempt had these problems, fix them: " + "; ".join(avoid)
    return prompt


def generate_image(cfg: Config, prompt: str, refs: list[bytes], aspect_ratio: str = "1:1") -> bytes:
    from google.genai import types

    contents: list = [types.Part.from_bytes(data=r, mime_type="image/png") for r in refs]
    contents.append(prompt)
    resp = _gemini().models.generate_content(
        model=cfg.image_model,
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
        ),
    )
    for part in resp.parts or []:
        if part.inline_data and part.inline_data.data:
            return _png_bytes(part.inline_data.data)
    raise ArtistError("이미지 모델이 그림을 돌려주지 않았어요 (안전 필터에 걸렸을 수 있음).")


def check_image(cfg: Config, image: bytes, reference: bytes, scene: str) -> tuple[bool, list[str]]:
    """Claude가 레퍼런스와 비교해 검수. (통과 여부, 문제 목록)"""
    from .writer import create_message

    def img_block(data: bytes) -> dict:
        b64 = base64.standard_b64encode(_png_bytes(data, max_side=1024)).decode()
        return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": b64}}

    prompt = f"""첫 번째 이미지는 캐릭터 레퍼런스 시트, 두 번째는 새로 그린 만화 컷이야.
이 컷이 그려야 했던 장면: {scene}
등장인물 설정: {cfg.cast_description()}

아래 기준으로 검수해줘. 그림체의 사소한 차이는 괜찮아.
1. 등장한 캐릭터가 레퍼런스와 같은 캐릭터로 보이는가 (종, 안경, 옷 색)
2. 그림 안에 읽을 수 있는 글자·숫자·말풍선·로고가 없는가
3. 손가락/팔다리 개수, 얼굴 뭉개짐 같은 명백한 오류가 없는가
4. 장면 내용을 대체로 표현했는가
problems 에는 다시 그릴 때 이미지 모델에게 줄 짧은 영어 지시문을 써줘 (통과면 빈 배열)."""

    resp = create_message(
        cfg,
        effort=cfg.checker_effort,
        messages=[{"role": "user", "content": [img_block(reference), img_block(image), {"type": "text", "text": prompt}]}],
        output_config={"format": {"type": "json_schema", "schema": CHECK_SCHEMA}},
    )
    data = json.loads("".join(b.text for b in resp.content if b.type == "text"))
    return bool(data["ok"]), list(data["problems"])


def draw(cfg: Config, scene: str, reference: bytes, out_path: Path) -> Path:
    """검수를 통과할 때까지 최대 N번 그린다. 끝까지 불합격이면 마지막 그림을 쓰고 경고."""
    avoid: list[str] = []
    for attempt in range(1, cfg.max_image_attempts + 1):
        image = generate_image(cfg, panel_prompt(cfg, scene, avoid), [reference])
        out_path.write_bytes(image)
        if not cfg.check_images:
            return out_path
        ok, problems = check_image(cfg, image, reference, scene)
        print(f"  · {out_path.name} 시도 {attempt}: {'통과' if ok else '불합격 ' + str(problems)}")
        if ok:
            return out_path
        avoid = problems
    print(f"  ! {out_path.name}: {cfg.max_image_attempts}번 모두 불합격 — 마지막 그림 사용")
    return out_path


def make_character_sheet(cfg: Config, out_dir: Path, n: int = 3) -> list[Path]:
    """캐릭터 레퍼런스 시트 후보 n장. 마음에 드는 걸 assets/character.png 로 복사해서 쓴다."""
    out_dir.mkdir(parents=True, exist_ok=True)
    prompt = (
        f"{cfg.style}\n\nCharacter reference sheet for a comic series. "
        f"All characters standing side by side in a row, full body, front view, neutral friendly pose, "
        f"plain white background, evenly lit, nothing else in the image. "
        f"Characters from left to right: {cfg.cast_description()}."
    )
    paths = []
    for i in range(1, n + 1):
        path = out_dir / f"candidate_{i}.png"
        path.write_bytes(generate_image(cfg, prompt, refs=[], aspect_ratio="16:9"))
        paths.append(path)
        print(f"  · {path}")
    return paths
