from dataclasses import dataclass, field
from pathlib import Path

@dataclass(frozen=True)
class ThemePalette:
    bg: str
    title: str
    body: str
    muted: str
    line: str
    accent: str
    secondary: str
    is_dark: bool

THEMES: dict[str, ThemePalette] = {
    "graphite_chrome": ThemePalette(
        bg="#262628",
        title="#FFFFFF",
        body="#E5E5EA",
        muted="#A1A1A6",
        line="#3A3A3C",
        accent="#EA6A00",
        secondary="#8E9299",
        is_dark=True,
    ),
    "light_graphite": ThemePalette(
        bg="#F5F5F7",
        title="#1D1D1F",
        body="#1D1D1F",
        muted="#86868B",
        line="#D2D2D7",
        accent="#EA6A00",
        secondary="#262628",
        is_dark=False,
    ),
}

@dataclass
class StorySlide:
    tag: str
    title: str
    lines: list[str]
    footer: str
    image_path: Path | None = None

@dataclass
class StoryProject:
    width: int = 1080
    height: int = 1920
    theme_key: str = "graphite_chrome"
    fps: int = 15
    hold_sec: float = 3.5
    step_sec: float = 0.45
    slide: StorySlide = field(default_factory=lambda: StorySlide("", "", [], ""))

class TextParser:
    @staticmethod
    def parse(raw_text: str, tag: str, footer: str, image_path: Path | None) -> StorySlide:
        clean_lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if not clean_lines:
            raise ValueError("Введите текст слайда (первая строка — заголовок).")

        title = clean_lines[0].lstrip("#").strip()
        body_lines = [item.lstrip("-•* ").strip() for item in clean_lines[1:]]
        return StorySlide(
            tag=tag.strip() or "НОВЫЙ РЕЛИЗ • PYTHON",
            title=title,
            lines=body_lines,
            footer=footer.strip() or "https://github.com",
            image_path=image_path,
        )
