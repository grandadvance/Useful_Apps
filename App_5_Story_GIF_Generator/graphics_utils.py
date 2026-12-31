from PIL import Image, ImageDraw, ImageFont
from circuit_art import CircuitSchematicDrawer
from models import ThemePalette


class FontManager:
    @staticmethod
    def get(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        candidates = [
            "arialbd.ttf" if bold else "arial.ttf",
            "seguisb.ttf" if bold else "segoeui.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for path in candidates:
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
        return ImageFont.load_default()


class CanvasPainter:
    def __init__(self, palette: ThemePalette, width: int, height: int) -> None:
        self.palette = palette
        self.w = width
        self.h = height
        self.scale = min(width, height) / 1080.0
        self.pad = int(min(width, height) * 0.068)
        self.circuit_drawer = CircuitSchematicDrawer(palette, self.scale)

    def wrap_text(self, draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> str:
        lines: list[str] = []
        for paragraph in (text.splitlines() or [text]):
            words = paragraph.split()
            if not words:
                lines.append("")
                continue
            current = words[0]
            for word in words[1:]:
                candidate = f"{current} {word}"
                bbox = draw.textbbox((0, 0), candidate, font=font)
                if (bbox[2] - bbox[0]) <= max_w:
                    current = candidate
                else:
                    lines.append(current)
                    current = word
            lines.append(current)
        return "\n".join(lines)

    def fit_title(self, draw: ImageDraw.ImageDraw, text: str, max_w: int, max_h: int) -> tuple[ImageFont.ImageFont, str, int]:
        start_size = int((58 if text.isupper() else 68) * self.scale)
        min_size = int(36 * self.scale)
        for size in range(start_size, min_size - 1, -2):
            font = FontManager.get(size, bold=True)
            spacing = max(8, int(size * 0.22))
            wrapped = self.wrap_text(draw, text, font, max_w)
            bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=spacing)
            if (bbox[2] - bbox[0]) <= max_w and (bbox[3] - bbox[1]) <= max_h:
                return font, wrapped, spacing
        font = FontManager.get(min_size, bold=True)
        spacing = max(8, int(min_size * 0.22))
        return font, self.wrap_text(draw, text, font, max_w), spacing

    def paste_orange_gradient(self, canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
        x0, y0, x1, y1 = box
        w, h = max(1, x1 - x0), max(1, y1 - y0)
        stops = [
            (0.0, (190, 75, 0)),
            (0.28, (255, 168, 76)),
            (0.56, (215, 92, 0)),
            (0.84, (252, 145, 48)),
            (1.0, (205, 85, 0)),
        ]
        diag = w + h
        strip = Image.new("RGB", (diag, 1))
        spx = strip.load()
        for i in range(diag):
            t = i / max(1, diag - 1)
            for idx in range(len(stops) - 1):
                t0, c0 = stops[idx]
                t1, c1 = stops[idx + 1]
                if t0 <= t <= t1:
                    k = (t - t0) / (t1 - t0)
                    spx[i, 0] = tuple(int(c0[c] + (c1[c] - c0[c]) * k) for c in range(3))
                    break
        grad = Image.new("RGB", (w, h))
        gpx = grad.load()
        for y in range(h):
            for x in range(w):
                gpx[x, y] = spx[x + y, 0]
        canvas.paste(grad, (x0, y0))

    def draw_growth_bars(self, img: Image.Image, right_x: int, bottom_y: int, bar_w: int, max_h: int, gap: int, progress: float) -> int:
        ratios = [0.38, 0.68, 1.0]
        min_y = bottom_y
        for i, ratio in enumerate(ratios):
            step_p = max(0.0, min(1.0, (progress * 1.4) - i * 0.2))
            if step_p <= 0:
                continue
            h_cur = max(4, int(max_h * ratio * step_p))
            x1 = right_x - (2 - i) * (bar_w + gap)
            x0 = x1 - bar_w
            y0 = bottom_y - h_cur
            self.paste_orange_gradient(img, (x0, y0, x1, bottom_y))
            min_y = min(min_y, y0)
        return bottom_y - max_h - int(18 * self.scale)

    def draw_neural_bg(self, img: Image.Image, box: tuple[int, int, int, int], seed: int, progress: float = 1.0) -> None:
        self.circuit_drawer.draw(img, box, seed, progress)
