"""그림 + 한글 대사를 1080×1350 인스타 슬라이드로 조립 (Pillow)."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .config import Config
from .script import Panel, Script

W, H = 1080, 1350
M = 48  # 좌우 여백
GRAY = "#6B6B6B"
SPEAKER_COLORS = ["#2B3A67", "#2F9C7E", "#9A6B4F", "#C2577A", "#6A5ACD"]

# (경로, ttc 인덱스). 위에서부터 처음 찾은 폰트를 씀
BOLD_FONTS = [
    ("/usr/share/fonts/truetype/nanum/NanumSquareRoundEB.ttf", 0),
    ("/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf", 0),
    ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 0),
    ("~/Library/Fonts/NanumGothic-Bold.ttf", 0),
    ("/Library/Fonts/NanumGothic-Bold.ttf", 0),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 6),  # Bold
]
REGULAR_FONTS = [
    ("/usr/share/fonts/truetype/nanum/NanumSquareRoundR.ttf", 0),
    ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", 0),
    ("~/Library/Fonts/NanumGothic-Regular.ttf", 0),
    ("/Library/Fonts/NanumGothic-Regular.ttf", 0),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 2),  # Medium
]

_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0000FE0F\U0000200D\U00002B00-\U00002BFF]"
)


def clean(text: str) -> str:
    """폰트에 없는 이모지 제거 + 공백 정리."""
    return " ".join(_EMOJI.sub("", text).split())


class Fonts:
    def __init__(self, cfg: Config):
        custom = cfg.layout.get("fonts") or {}
        self.bold_path = self._find(custom.get("bold"), cfg.root, BOLD_FONTS)
        self.regular_path = self._find(custom.get("regular"), cfg.root, REGULAR_FONTS)

    @staticmethod
    def _find(custom: str | None, root: Path, candidates) -> tuple[str, int]:
        if custom:
            p = Path(custom)
            p = p if p.is_absolute() else root / p
            if not p.exists():
                raise FileNotFoundError(f"config.yaml 에 지정한 폰트가 없어요: {p}")
            return str(p), 0
        for path, index in candidates:
            p = Path(path).expanduser()
            if p.exists():
                return str(p), index
        raise FileNotFoundError(
            "한글 폰트를 찾지 못했어요. Ubuntu: `sudo apt-get install fonts-nanum`, "
            "또는 config.yaml layout.fonts 에 .ttf 경로를 지정하세요."
        )

    def get(self, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
        path, index = self.bold_path if bold else self.regular_path
        return _load_font(path, index, size)


@lru_cache(maxsize=128)
def _load_font(path: str, index: int, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size, index=index)


# ─────────────────────────── 텍스트 배치 ───────────────────────────

def wrap(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """띄어쓰기 기준으로 줄바꿈하고, 한 단어가 너무 길면 글자 단위로 자름."""
    lines: list[str] = []
    line = ""
    for word in clean(text).split(" "):
        candidate = f"{line} {word}".strip()
        if font.getlength(candidate) <= max_width:
            line = candidate
            continue
        if line:
            lines.append(line)
        line = ""
        for ch in word:  # 단어 자체가 한 줄보다 길 때
            if font.getlength(line + ch) > max_width and line:
                lines.append(line)
                line = ""
            line += ch
    if line:
        lines.append(line)
    return lines


def fit(fonts: Fonts, text: str, max_width: int, max_lines: int, sizes: list[int], bold=False):
    """큰 글씨부터 시도해서 max_lines 안에 들어가는 크기를 고름. 끝까지 안 되면 말줄임."""
    for size in sizes:
        font = fonts.get(size, bold)
        lines = wrap(text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
    font = fonts.get(sizes[-1], bold)
    lines = wrap(text, font, max_width)[:max_lines]
    while font.getlength(lines[-1] + "…") > max_width and lines[-1]:
        lines[-1] = lines[-1][:-1]
    lines[-1] += "…"
    return font, lines


def line_h(font: ImageFont.FreeTypeFont, spacing: float = 1.32) -> int:
    return int(font.size * spacing)


def draw_lines(d: ImageDraw.ImageDraw, xy, lines, font, fill, spacing=1.32, anchor="la") -> int:
    x, y = xy
    for line in lines:
        d.text((x, y), line, font=font, fill=fill, anchor=anchor)
        y += line_h(font, spacing)
    return y


def paste_rounded(canvas: Image.Image, img_path: Path, box: tuple[int, int, int], radius=32,
                  border=5, border_color="#222222"):
    """정사각형 그림을 둥근 모서리 + 테두리로 붙임. box=(x, y, size)"""
    x, y, size = box
    img = ImageOps.fit(Image.open(img_path).convert("RGB"), (size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    canvas.paste(img, (x, y), mask)
    ImageDraw.Draw(canvas).rounded_rectangle(
        (x, y, x + size - 1, y + size - 1), radius=radius, outline=border_color, width=border
    )


def footer(d: ImageDraw.ImageDraw, fonts: Fonts, handle: str, page: int, total: int, color=GRAY):
    f = fonts.get(26)
    d.text((M, H - 38), handle, font=f, fill=color, anchor="ls")
    d.text((W - M, H - 38), f"{page} / {total}", font=f, fill=color, anchor="rs")


# ─────────────────────────── 슬라이드 ───────────────────────────

class Composer:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.fonts = Fonts(cfg)
        lay = cfg.layout
        self.bg, self.accent = lay["background"], lay["accent"]
        self.highlight, self.text = lay["highlight"], lay["text"]
        self.speaker_color = {
            c.name: SPEAKER_COLORS[i % len(SPEAKER_COLORS)] for i, c in enumerate(cfg.characters)
        }

    def cover(self, script: Script, category: str, image: Path, total: int) -> Image.Image:
        img = Image.new("RGB", (W, H), self.bg)
        d = ImageDraw.Draw(img)
        y = 60
        pill_font = self.fonts.get(30, bold=True)
        label = clean(category)
        pw = int(pill_font.getlength(label)) + 48
        d.rounded_rectangle((M, y, M + pw, y + 54), radius=27, fill=self.accent)
        d.text((M + pw // 2, y + 27), label, font=pill_font, fill="white", anchor="mm")
        d.text((W - M, y + 27), clean(self.cfg.series_name), font=self.fonts.get(28), fill=GRAY, anchor="rm")
        y += 54 + 30

        font, lines = fit(self.fonts, script.title, W - 2 * M, 2, [84, 76, 68, 60], bold=True)
        y = draw_lines(d, (M, y), lines, font, self.text, spacing=1.22)
        font, lines = fit(self.fonts, script.hook, W - 2 * M, 2, [40, 36, 32])
        y = draw_lines(d, (M, y + 6), lines, font, GRAY) + 22

        size = min(W - 2 * M, H - 92 - y)
        paste_rounded(img, image, ((W - size) // 2, y, size), border_color=self.text)
        footer(d, self.fonts, self.cfg.handle, 1, total)
        d.text((W // 2, H - 38), "옆으로 넘겨보세요  →", font=self.fonts.get(26, bold=True),
               fill=self.accent, anchor="ms")
        return img

    def panel(self, panel: Panel, image: Path, page: int, total: int) -> Image.Image:
        img = Image.new("RGB", (W, H), self.bg)
        d = ImageDraw.Draw(img)
        top, bottom, gap = 40, H - 74, 44
        pad = 30
        text_w = W - 2 * M - 2 * pad
        dialogues = [(dl.speaker, dl.text) for dl in panel.dialogues]
        narration_below = not dialogues and bool(panel.narration)
        if narration_below:  # 대사가 없으면 내레이션을 아래 박스에
            dialogues = [("", panel.narration)]

        # 대사 박스 높이를 먼저 계산 → 남는 공간만큼 그림 크기 결정
        for size in [40, 37, 34, 31]:
            font = self.fonts.get(size)
            blocks = [(spk, fit(self.fonts, t, text_w, 2, [size])[1]) for spk, t in dialogues]
            heights = [pad + len(lines) * line_h(font) + pad - 8 for _, lines in blocks]
            dialog_h = sum(heights) + 36 * max(0, len(blocks) - 1)
            img_size = min(W - 2 * 70, bottom - top - gap - dialog_h)
            if img_size >= 840:
                break

        x = (W - img_size) // 2
        paste_rounded(img, image, (x, top, img_size), border_color=self.text)

        if panel.narration and not narration_below:
            nf, nlines = fit(self.fonts, panel.narration, img_size - 120, 2, [32, 29, 26], bold=True)
            bw = max(int(nf.getlength(t)) for t in nlines) + 44
            bh = len(nlines) * line_h(nf) + 22
            d.rounded_rectangle((x + 24, top + 24, x + 24 + bw, top + 24 + bh), radius=16,
                                fill=self.highlight, outline=self.text, width=3)
            draw_lines(d, (x + 46, top + 36), nlines, nf, self.text)

        y = top + img_size + gap
        name_font = self.fonts.get(26, bold=True)
        for (speaker, lines), h in zip(blocks, heights):
            d.rounded_rectangle((M, y, W - M, y + h), radius=28, fill="white", outline=self.text, width=4)
            if speaker:
                nw = int(name_font.getlength(speaker)) + 36
                color = self.speaker_color.get(speaker, self.accent)
                d.rounded_rectangle((M + 28, y - 20, M + 28 + nw, y + 20), radius=20, fill=color)
                d.text((M + 28 + nw // 2, y), speaker, font=name_font, fill="white", anchor="mm")
            draw_lines(d, (M + pad, y + pad), lines, font, self.text)
            y += h + 36

        footer(d, self.fonts, self.cfg.handle, page, total)
        return img

    def summary(self, script: Script, page: int, total: int, kind: str = "info") -> Image.Image:
        img = Image.new("RGB", (W, H), self.accent)
        d = ImageDraw.Draw(img)
        y = 96
        header = "오늘의 공감" if kind == "daily" else "오늘의 정리"
        d.text((M, y), header, font=self.fonts.get(68, bold=True), fill="white")
        y += 96
        d.rectangle((M, y, M + 120, y + 8), fill=self.highlight)
        y += 30
        tf, tlines = fit(self.fonts, script.title, W - 2 * M, 1, [36, 32, 28])
        y = draw_lines(d, (M, y), tlines, tf, self.highlight) + 40

        # 출처/CTA 영역을 빼고 남은 높이에 정리 문장이 들어가도록 글씨 크기 조절
        limit = H - 250
        text_x, text_w = M + 86, W - 2 * M - 86
        for size in [46, 42, 38, 35, 32]:
            pf = self.fonts.get(size, bold=True)
            items = [fit(self.fonts, p, text_w, 3, [size], bold=True)[1] for p in script.summary_points]
            total_h = sum(max(64, len(ls) * line_h(pf)) + 40 for ls in items)
            if y + total_h <= limit:
                break
        y += max(0, (limit - y - total_h) // 3)  # 남는 공간이 많으면 살짝 아래로
        num_font = self.fonts.get(32, bold=True)
        for i, lines in enumerate(items, 1):
            d.ellipse((M, y - 2, M + 60, y + 58), fill=self.highlight)
            d.text((M + 30, y + 28), str(i), font=num_font, fill=self.accent, anchor="mm")
            end = draw_lines(d, (text_x, y + 6), lines, pf, "white")
            y = max(y + 64, end) + 40

        sf = self.fonts.get(22)
        src = " · ".join(clean(s.title) for s in script.sources[:3])
        if src:
            _, slines = fit(self.fonts, f"출처: {src}", W - 2 * M, 2, [22])
            draw_lines(d, (M, H - 175), slines, sf, "#C9CEE0")
        cta = "공감되면 친구 태그하기!" if kind == "daily" else "저장해두고 필요할 때 꺼내보기!"
        cf = self.fonts.get(30, bold=True)
        cw = int(cf.getlength(cta)) + 60
        d.rounded_rectangle(((W - cw) // 2, H - 112, (W + cw) // 2, H - 58), radius=27, fill=self.highlight)
        d.text((W // 2, H - 85), cta, font=cf, fill=self.accent, anchor="mm")
        footer(d, self.fonts, self.cfg.handle, page, total, color="#C9CEE0")
        return img

    def render_all(self, script: Script, category: str, cover_image: Path,
                   panel_images: list[Path], out_dir: Path, kind: str = "info") -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        total = len(panel_images) + 2
        slides = [self.cover(script, category, cover_image, total)]
        slides += [self.panel(p, im, i + 2, total) for i, (p, im) in enumerate(zip(script.panels, panel_images))]
        slides.append(self.summary(script, total, total, kind))
        paths = []
        for i, slide in enumerate(slides, 1):
            path = out_dir / f"{i:02d}.jpg"
            slide.save(path, "JPEG", quality=92, optimize=True)  # 인스타는 JPEG만 받음
            paths.append(path)
        return paths
