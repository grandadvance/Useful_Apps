from dataclasses import dataclass, field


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
    index: int
    total: int
    tag: str
    title: str
    bullets: list[str]
    footer: str


@dataclass
class StoryProject:
    width: int = 1080
    height: int = 1920
    theme_key: str = "graphite_chrome"
    fps: int = 15
    hold_sec: float = 3.0
    step_sec: float = 0.45
    slides: list[StorySlide] = field(default_factory=list)


class ScriptParser:
    def __init__(self, default_tag: str, default_footer: str) -> None:
        self.default_tag = default_tag.strip() or "НОВЫЙ РЕЛИЗ • PYTHON"
        self.default_footer = default_footer.strip() or "https://github.com"

    def parse(self, raw_text: str) -> list[StorySlide]:
        blocks = [b.strip() for b in raw_text.split("---") if b.strip()]
        if not blocks:
            raise ValueError("Добавьте хотя бы один слайд.")

        slides: list[StorySlide] = []
        total = len(blocks)
        for idx, block in enumerate(blocks, start=1):
            lines = [line.strip() for line in block.splitlines() if line.strip()]
            tag = self.default_tag
            footer = self.default_footer
            content_lines: list[str] = []

            for line in lines:
                if line.upper().startswith("TAG:"):
                    tag = line[4:].strip()
                elif line.upper().startswith("FOOTER:"):
                    footer = line[7:].strip()
                else:
                    content_lines.append(line)

            if not content_lines:
                continue

            title = content_lines[0].lstrip("#").strip()
            bullets = [item.lstrip("-•* ").strip() for item in content_lines[1:]]
            slides.append(
                StorySlide(
                    index=idx,
                    total=total,
                    tag=tag,
                    title=title,
                    bullets=bullets,
                    footer=footer,
                )
            )

        if not slides:
            raise ValueError("Не удалось распознать заголовки слайдов.")
        return slides
