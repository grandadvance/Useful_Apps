from dataclasses import dataclass
from pathlib import Path
import textwrap
from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class ThemePalette:
    bg: str
    title: str
    body: str
    muted: str
    line: str
    accent: str
    secondary: str
    metallic_accent: bool = False
    metallic_secondary: bool = False


THEMES: dict[str, ThemePalette] = {
    "light_graphite": ThemePalette(
        bg="#F5F5F7",
        title="#1D1D1F",
        body="#1D1D1F",
        muted="#86868B",
        line="#D2D2D7",
        accent="#EA6A00",
        secondary="#262628",
        metallic_secondary=True,
    ),
    "graphite_chrome": ThemePalette(
        bg="#262628",
        title="#FFFFFF",
        body="#E5E5EA",
        muted="#A1A1A6",
        line="#3A3A3C",
        accent="#EA6A00",
        secondary="#8E9299",
        metallic_secondary=True,
    ),
    "light_chrome": ThemePalette(
        bg="#F5F5F7",
        title="#1D1D1F",
        body="#1D1D1F",
        muted="#86868B",
        line="#D2D2D7",
        accent="#8E9299",
        secondary="#EA6A00",
        metallic_accent=True,
    ),
}

FORMATS: dict[str, tuple[int, int]] = {
    "1:1 (1080x1080)": (1080, 1080),
    "4:5 (1080x1350)": (1080, 1350),
    "1:2 (1080x2160)": (1080, 2160),
    "16:9 (1920x1080)": (1920, 1080),
}


@dataclass
class SlideSpec:
    width: int
    height: int
    theme_key: str
    slide_num: str
    tag: str
    title: str
    bullets: list[str]
    footer: str


def _resolve_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_paths = [
        "arialbd.ttf" if bold else "arial.ttf",
        "seguisb.ttf" if bold else "segoeui.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in font_paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _paste_chrome_gradient(canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    stops = [
        (0.0, (128, 132, 138)),
        (0.28, (238, 240, 244)),
        (0.56, (102, 106, 112)),
        (0.84, (206, 210, 216)),
        (1.0, (145, 149, 155)),
    ]

    # Строим одномерную диагональную шкалу и растягиваем на прямоугольник без вложенных циклов
    diag_len = w + h
    strip = Image.new("RGB", (diag_len, 1))
    strip_px = strip.load()
    for i in range(diag_len):
        t = i / max(1, diag_len - 1)
        for idx in range(len(stops) - 1):
            t0, c0 = stops[idx]
            t1, c1 = stops[idx + 1]
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0)
                strip_px[i, 0] = tuple(int(c0[c] + (c1[c] - c0[c]) * k) for c in range(3))
                break

    grad = Image.new("RGB", (w, h))
    grad_px = grad.load()
    for y in range(h):
        for x in range(w):
            grad_px[x, y] = strip_px[x + y, 0]
    canvas.paste(grad, (x0, y0))

def _wrap_by_pixels(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, max_width: int
) -> str:
    """Точный перенос текста по словам с измерением реальной ширины в пикселях."""
    paragraphs = text.splitlines() or [text]
    wrapped_lines: list[str] = []

    for paragraph in paragraphs:
        words = paragraph.split()
        if not words:
            wrapped_lines.append("")
            continue

        current_line = words[0]
        for word in words[1:]:
            candidate = f"{current_line} {word}"
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                current_line = candidate
            else:
                wrapped_lines.append(current_line)
                current_line = word
        wrapped_lines.append(current_line)

    return "\n".join(wrapped_lines)


def _fit_title(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_height: int,
    start_size: int,
    min_size: int,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, str, int]:
    """Подбирает кегль заголовка от start_size до min_size так, чтобы текст вписался в рамки."""
    for size in range(start_size, min_size - 1, -2):
        font = _resolve_font(size, bold=True)
        spacing = max(8, int(size * 0.24))
        wrapped = _wrap_by_pixels(draw, text, font, max_width)
        bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=spacing)
        if (bbox[2] - bbox[0]) <= max_width and (bbox[3] - bbox[1]) <= max_height:
            return font, wrapped, spacing

    font = _resolve_font(min_size, bold=True)
    spacing = max(8, int(min_size * 0.24))
    return font, _wrap_by_pixels(draw, text, font, max_width), spacing


def render_slide(spec: SlideSpec, output_path: Path | str) -> None:
    palette = THEMES.get(spec.theme_key, THEMES["light_graphite"])
    w, h = spec.width, spec.height
    scale = w / 1080.0
    pad = int(w * 0.065)
    content_w = w - 2 * pad

    img = Image.new("RGB", (w, h), palette.bg)
    draw = ImageDraw.Draw(img)

    font_tag = _resolve_font(int(24 * scale), bold=True)
    font_num = _resolve_font(int(26 * scale), bold=True)
    font_footer = _resolve_font(int(24 * scale), bold=False)

    header_h = int(110 * scale)
    draw.line([(pad, pad + header_h), (w - pad, pad + header_h)], fill=palette.line, width=max(2, int(2 * scale)))

    footer_y = h - pad - int(35 * scale)
    blocks_bottom_y = footer_y - int(24 * scale)
    accent_w = int(w * 0.28)
    accent_h = int(h * 0.18)
    gap = int(16 * scale)

    right_box = (w - pad - accent_w, blocks_bottom_y - accent_h, w - pad, blocks_bottom_y)
    left_box = (
        w - pad - accent_w * 2 - gap,
        blocks_bottom_y - int(accent_h * 0.65),
        w - pad - accent_w - gap,
        blocks_bottom_y,
    )

    if palette.metallic_accent:
        _paste_chrome_gradient(img, right_box)
    else:
        draw.rectangle(right_box, fill=palette.accent)

    if spec.theme_key == "light_graphite":
        draw.rectangle(left_box, fill=palette.secondary)
        _paste_chrome_gradient(img, (left_box[0], left_box[1] - int(10 * scale), left_box[2], left_box[1]))
    elif palette.metallic_secondary:
        _paste_chrome_gradient(img, left_box)
    else:
        draw.rectangle(left_box, fill=palette.secondary)

    draw.text((pad, pad + int(35 * scale)), spec.tag.upper(), font=font_tag, fill=palette.muted)

    badge_r = int(32 * scale)
    bx, by = w - pad - badge_r, pad + int(48 * scale)
    draw.ellipse([bx - badge_r, by - badge_r, bx + badge_r, by + badge_r], fill="#EA6A00")
    num_bbox = draw.textbbox((0, 0), spec.slide_num, font=font_num)
    nw, nh = num_bbox[2] - num_bbox[0], num_bbox[3] - num_bbox[1]
    draw.text((bx - nw / 2, by - nh / 2 - int(4 * scale)), spec.slide_num, font=font_num, fill="#FFFFFF")

    # Заголовок: автоподбор кегля от 64pt до 36pt и точный перенос по пикселям
    curr_y = pad + header_h + int(55 * scale)
    max_title_h = int((blocks_bottom_y - accent_h - curr_y) * 0.48)
    font_title, wrapped_title, title_spacing = _fit_title(
        draw, spec.title, content_w, max(int(120 * scale), max_title_h), int(64 * scale), int(36 * scale)
    )
    draw.multiline_text((pad, curr_y), wrapped_title, font=font_title, fill=palette.title, spacing=title_spacing)

    title_bbox = draw.multiline_textbbox((pad, curr_y), wrapped_title, font=font_title, spacing=title_spacing)
    curr_y = title_bbox[3] + int(44 * scale)

    draw.line([(pad, curr_y), (pad + int(140 * scale), curr_y)], fill="#EA6A00", width=max(4, int(6 * scale)))
    curr_y += int(40 * scale)

    # Буллиты: автоподбор кегля от 36pt до 22pt под доступную высоту до декоративных блоков
    safe_bottom_y = blocks_bottom_y - accent_h - int(24 * scale)
    avail_body_h = max(int(120 * scale), safe_bottom_y - curr_y)
    body_text_w = content_w - int(38 * scale)

    chosen_body_font = _resolve_font(int(22 * scale), bold=False)
    chosen_spacing = int(10 * scale)
    chosen_gap = int(22 * scale)
    for size in range(int(36 * scale), int(21 * scale), -2):
        candidate_font = _resolve_font(size, bold=False)
        sp = max(6, int(size * 0.32))
        item_gap = max(14, int(size * 0.85))
        total_h = 0
        for line in spec.bullets:
            w_line = _wrap_by_pixels(draw, line, candidate_font, body_text_w)
            lb = draw.multiline_textbbox((0, 0), w_line, font=candidate_font, spacing=sp)
            total_h += (lb[3] - lb[1]) + item_gap
        if total_h <= avail_body_h:
            chosen_body_font, chosen_spacing, chosen_gap = candidate_font, sp, item_gap
            break

    bullet_r = max(5, int(chosen_body_font.size * 0.22))
    for line in spec.bullets:
        wrapped_line = _wrap_by_pixels(draw, line, chosen_body_font, body_text_w)
        dot_y = curr_y + int(chosen_body_font.size * 0.42)
        draw.ellipse([pad, dot_y, pad + bullet_r * 2, dot_y + bullet_r * 2], fill="#EA6A00")
        draw.multiline_text(
            (pad + int(36 * scale), curr_y), wrapped_line, font=chosen_body_font, fill=palette.body, spacing=chosen_spacing
        )
        line_bbox = draw.multiline_textbbox((pad + int(36 * scale), curr_y), wrapped_line, font=chosen_body_font, spacing=chosen_spacing)
        curr_y = line_bbox[3] + chosen_gap

    draw.text((pad, footer_y), spec.footer, font=font_footer, fill=palette.muted)
    img.save(output_path, quality=95)
