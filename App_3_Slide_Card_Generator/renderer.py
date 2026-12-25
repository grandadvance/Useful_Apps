import random
from dataclasses import dataclass
import math
from pathlib import Path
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
    "9:16 (1080x1920)": (1080, 1920),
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
    paragraphs = text.splitlines() or [text]
    wrapped_lines: list[str] = []

    for paragraph in paragraphs:
        normalized = paragraph.replace(" • ", "• ")
        words = normalized.split()
        if not words:
            wrapped_lines.append("")
            continue

        current_line = words[0].replace("•", " •")
        for raw_word in words[1:]:
            word = raw_word.replace("•", " •")
            candidate = f"{current_line} {word}"
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                current_line = candidate
            else:
                wrapped_lines.append(current_line.removesuffix(" •"))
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
    for size in range(start_size, min_size - 1, -2):
        font = _resolve_font(size, bold=True)
        spacing = max(8, int(size * 0.20))
        wrapped = _wrap_by_pixels(draw, text, font, max_width)
        bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=spacing)
        if (bbox[2] - bbox[0]) <= max_width and (bbox[3] - bbox[1]) <= max_height:
            return font, wrapped, spacing

    font = _resolve_font(min_size, bold=True)
    spacing = max(8, int(min_size * 0.20))
    return font, _wrap_by_pixels(draw, text, font, max_width), spacing


def _paste_orange_gradient(canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    stops = [
        (0.0, (190, 75, 0)),
        (0.28, (255, 168, 76)),
        (0.56, (215, 92, 0)),
        (0.84, (252, 145, 48)),
        (1.0, (205, 85, 0)),
    ]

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


def _draw_growth_bars_and_spiral(
    img: Image.Image,
    draw: ImageDraw.ImageDraw,
    palette: ThemePalette,
    spec: SlideSpec,
    bars_right_x: int,
    bars_bottom_y: int,
    bar_w: int,
    max_bar_h: int,
    gap: int,
    scale: float,
) -> int:
    """Рисует 3 возрастающих столбика с переливающимся оранжевым градиентом."""
    heights = [
        int(max_bar_h * 0.38),
        int(max_bar_h * 0.68),
        max_bar_h,
    ]
    min_y = bars_bottom_y
    for i in range(3):
        idx_from_right = 2 - i
        x1 = bars_right_x - idx_from_right * (bar_w + gap)
        x0 = x1 - bar_w
        y1 = bars_bottom_y
        y0 = y1 - heights[i]
        _paste_orange_gradient(img, (x0, y0, x1, y1))
        if y0 < min_y:
            min_y = y0

    return min_y - int(16 * scale)

def _draw_neural_graph_bg(
    img: Image.Image,
    palette: ThemePalette,
    area_box: tuple[int, int, int, int],
    scale: float,
) -> None:
    """Рисует аккуратную классическую архитектуру нейросети со скрытыми слоями без сплющивания."""
    x0, y0, x1, y1 = area_box
    area_w = x1 - x0
    area_h = y1 - y0
    if area_w < int(280 * scale) or area_h < int(190 * scale):
        return

    rng = random.Random()
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    is_dark = palette.bg.lower() in ("#262628", "#1d1d1f")
    edge_rgba = (255, 255, 255, 24) if is_dark else (29, 29, 31, 22)
    node_fill = (38, 38, 40, 255) if is_dark else (245, 245, 247, 255)
    node_outline = (255, 255, 255, 46) if is_dark else (29, 29, 31, 38)
    accent_outline = (234, 106, 0, 115)
    accent_core = (234, 106, 0, 145)

    node_r = max(8, int(13 * scale))
    pad_x = int(area_w * 0.09)
    pad_y = max(node_r + int(10 * scale), int(area_h * 0.14))
    usable_w = max(1, area_w - 2 * pad_x)
    usable_h = max(1, area_h - 2 * pad_y)

    # Увеличенный минимальный зазор (5.5 радиуса), чтобы нейроны стояли свободно и не слипались
    min_step_y = node_r * 5.5
    max_nodes_fit = max(2, min(4, int(usable_h // min_step_y) + 1))

    # Набор реальных архитектур (минимум 3-4 слоя: входной + 1-2 скрытых + выходной)
    if max_nodes_fit <= 2:
        architectures = [
            (2, 1, 2),       # Компактный автоэнкодер (1 скрытый слой)
            (1, 2, 1),       # Ромб / перцептрон (1 скрытый слой)
            (2, 2, 1),       # Классический MLP (1 скрытый слой)
            (2, 1, 1, 2),    # Глубокий автоэнкодер (2 скрытых слоя)
        ]
    elif max_nodes_fit == 3:
        architectures = [
            (2, 3, 2, 1),    # MLP с 2 скрытыми слоями
            (3, 3, 2, 1),    # Сужающийся энкодер с 2 скрытыми слоями
            (3, 1, 3),       # Автоэнкодер «песочные часы»
            (2, 3, 3, 2),    # Расширенный скрытый блок
        ]
    else:
        architectures = [
            (3, 4, 3, 1),    # Классическая пирамида (2 скрытых слоя)
            (2, 4, 4, 2),    # Глубокий перцептрон (2 скрытых слоя)
            (4, 2, 4),       # Автоэнкодер со сжатием в центре
            (4, 3, 2, 1),    # Каскадное сужение к выходу
        ]


    layers_counts = rng.choice(architectures)
    num_layers = len(layers_counts)

    # Выстраиваем каждый слой в идеальную вертикальную линию без случайного сдвига по X
    layers_pts: list[list[tuple[int, int]]] = []
    step_y = min(usable_h / max(1, max(layers_counts) - 1) if max(layers_counts) > 1 else usable_h, node_r * 6.4)

    for l_idx, count in enumerate(layers_counts):
        lx = x0 + pad_x + int(usable_w * (l_idx / (num_layers - 1)))
        col_pts: list[tuple[int, int]] = []
        layer_span = step_y * (count - 1)
        start_y = y0 + area_h // 2 - int(layer_span / 2)

        for n_idx in range(count):
            ly = start_y + int(n_idx * step_y)
            col_pts.append((lx, ly))
        layers_pts.append(col_pts)

    # Сквозной активный путь сигнала от входа через все скрытые слои к выходу
    active_nodes: set[tuple[int, int]] = set()
    active_edges: set[tuple[int, int, int]] = set()
    curr_node = rng.randrange(len(layers_pts[0]))
    active_nodes.add((0, curr_node))
    for l_idx in range(num_layers - 1):
        next_node = rng.randrange(len(layers_pts[l_idx + 1]))
        active_edges.add((l_idx, curr_node, next_node))
        active_nodes.add((l_idx + 1, next_node))
        curr_node = next_node

    # 1. Рисуем связи (рёбра)
    line_w = max(2, int(2.2 * scale))
    for l_idx in range(num_layers - 1):
        for i, p1 in enumerate(layers_pts[l_idx]):
            for j, p2 in enumerate(layers_pts[l_idx + 1]):
                is_active = (l_idx, i, j) in active_edges
                color = (234, 106, 0, 65) if is_active else edge_rgba
                odraw.line([p1, p2], fill=color, width=line_w)

    # 2. Рисуем узлы (нейроны)
    outline_w = max(2, int(2.5 * scale))
    for l_idx, col in enumerate(layers_pts):
        for n_idx, (nx, ny) in enumerate(col):
            is_active = (l_idx, n_idx) in active_nodes
            odraw.ellipse(
                [nx - node_r, ny - node_r, nx + node_r, ny + node_r],
                fill=node_fill,
                outline=accent_outline if is_active else node_outline,
                width=outline_w,
            )
            if is_active:
                core_r = max(3, int(node_r * 0.38))
                odraw.ellipse(
                    [nx - core_r, ny - core_r, nx + core_r, ny + core_r],
                    fill=accent_core,
                )

    combined = Image.alpha_composite(img.convert("RGBA"), overlay)
    img.paste(combined.convert("RGB"))


def render_slide(spec: SlideSpec, output_path: Path | str) -> None:
    palette = THEMES.get(spec.theme_key, THEMES["light_graphite"])
    w, h = spec.width, spec.height
    is_landscape = w > h

    scale = min(w, h) / 1080.0
    pad = int(min(w, h) * 0.065)

    img = Image.new("RGB", (w, h), palette.bg)
    draw = ImageDraw.Draw(img)

    font_tag = _resolve_font(int(28 * scale), bold=True)
    font_num = _resolve_font(int(30 * scale), bold=True)
    font_footer = _resolve_font(int(26 * scale), bold=False)

    # Шапка
    header_h = int(105 * scale)
    draw.line([(pad, pad + header_h), (w - pad, pad + header_h)], fill=palette.line, width=max(2, int(2 * scale)))
    draw.text((pad, pad + int(32 * scale)), spec.tag.upper(), font=font_tag, fill=palette.muted)

    badge_r = int(34 * scale)
    bx, by = w - pad - badge_r, pad + int(46 * scale)
    draw.ellipse([bx - badge_r, by - badge_r, bx + badge_r, by + badge_r], fill="#EA6A00")
    num_bbox = draw.textbbox((0, 0), spec.slide_num, font=font_num)
    nw, nh = num_bbox[2] - num_bbox[0], num_bbox[3] - num_bbox[1]
    draw.text((bx - nw / 2, by - nh / 2 - int(4 * scale)), spec.slide_num, font=font_num, fill="#FFFFFF")

    # Единая нижняя линия для основания столбиков и строки подписи
    blocks_bottom_y = h - pad
    footer_bbox = draw.textbbox((0, 0), spec.footer or "Ag", font=font_footer)
    footer_h = footer_bbox[3] - footer_bbox[1]
    footer_y = blocks_bottom_y - footer_h - int(2 * scale)
    gap = int(14 * scale)

    if is_landscape:
        right_col_w = int((w - 2 * pad) * 0.35)
        content_w = (w - 2 * pad) - right_col_w - int(56 * scale)
        bar_w = (right_col_w - 2 * gap) // 3
        max_bar_h = int((blocks_bottom_y - (pad + header_h + int(50 * scale))) * 0.56)
        _draw_growth_bars_and_spiral(
            img, draw, palette, spec, w - pad, blocks_bottom_y, bar_w, max_bar_h, gap, scale
        )
        safe_bottom_y = footer_y - int(36 * scale)
    else:
        content_w = w - 2 * pad
        # Ограничиваем ширину 3 столбиков правой половиной экрана (~44% от ширины контента),
        # чтобы слева осталось место для подписи без наложения!
        footer_text_w = draw.textbbox((0, 0), spec.footer, font=font_footer)[2] if spec.footer else 0
        avail_bars_w = max(int(content_w * 0.38), content_w - footer_text_w - int(36 * scale))
        avail_bars_w = min(avail_bars_w, int(content_w * 0.46))

        bar_w = max(int(36 * scale), (avail_bars_w - 2 * gap) // 3)
        max_bar_h = int(h * 0.16)
        bars_top_y = _draw_growth_bars_and_spiral(
            img, draw, palette, spec, w - pad, blocks_bottom_y, bar_w, max_bar_h, gap, scale
        )
        safe_bottom_y = bars_top_y - int(24 * scale)

    # Заголовок
    curr_y = pad + header_h + int(50 * scale)
    is_upper = spec.title.isupper()
    start_title_size = int((54 if is_upper else 64) * scale)
    min_title_size = int(34 * scale)

    max_title_h = int((safe_bottom_y - curr_y) * 0.45)
    font_title, wrapped_title, title_spacing = _fit_title(
        draw, spec.title, content_w, max(int(100 * scale), max_title_h), start_title_size, min_title_size
    )
    draw.multiline_text((pad, curr_y), wrapped_title, font=font_title, fill=palette.title, spacing=title_spacing)

    title_bbox = draw.multiline_textbbox((pad, curr_y), wrapped_title, font=font_title, spacing=title_spacing)
    curr_y = title_bbox[3] + int(48 * scale)

#    draw.line([(pad, curr_y), (pad + int(150 * scale), curr_y)], fill="#EA6A00", width=max(5, int(7 * scale)))
#    curr_y += int(42 * scale)

    # Буллиты и абзацы
    avail_body_h = max(int(90 * scale), safe_bottom_y - curr_y)
    indent_x = int(38 * scale)

    chosen_body_font = _resolve_font(int(20 * scale), bold=False)
    chosen_spacing = int(10 * scale)
    chosen_gap = int(22 * scale)

    def _parse_bullet_line(raw: str) -> tuple[bool, str]:
        stripped = raw.strip()
        if stripped.startswith("*"):
            return True, stripped[1:].lstrip()
        return False, stripped

    for size in range(int(40 * scale), int(17 * scale), -2):
        candidate_font = _resolve_font(size, bold=False)
        sp = max(6, int(size * 0.30))
        item_gap = max(14, int(size * 0.85))
        empty_gap = max(16, int(size * 1.1))
        total_h = 0
        for idx, line in enumerate(spec.bullets):
            if not line.strip():
                total_h += empty_gap
                continue
            has_dot, clean_text = _parse_bullet_line(line)
            avail_w = content_w - (indent_x if has_dot else 0)
            w_line = _wrap_by_pixels(draw, clean_text, candidate_font, avail_w)
            lb = draw.multiline_textbbox((0, 0), w_line, font=candidate_font, spacing=sp)
            total_h += (lb[3] - lb[1]) + (item_gap if idx < len(spec.bullets) - 1 else 0)
        if total_h <= avail_body_h:
            chosen_body_font, chosen_spacing, chosen_gap = candidate_font, sp, item_gap
            break

    bullet_r = max(5, int(chosen_body_font.size * 0.22))
    empty_line_gap = max(16, int(chosen_body_font.size * 1.1))

    for line in spec.bullets:
        if not line.strip():
            curr_y += empty_line_gap
            continue

        has_dot, clean_text = _parse_bullet_line(line)
        avail_w = content_w - (indent_x if has_dot else 0)
        text_x = pad + (indent_x if has_dot else 0)

        wrapped_line = _wrap_by_pixels(draw, clean_text, chosen_body_font, avail_w)
        if has_dot:
            dot_y = curr_y + int(chosen_body_font.size * 0.42)
            draw.ellipse([pad, dot_y, pad + bullet_r * 2, dot_y + bullet_r * 2], fill="#EA6A00")

        draw.multiline_text(
            (text_x, curr_y), wrapped_line, font=chosen_body_font, fill=palette.body, spacing=chosen_spacing
        )
        line_bbox = draw.multiline_textbbox(
            (text_x, curr_y), wrapped_line, font=chosen_body_font, spacing=chosen_spacing
        )
        curr_y = line_bbox[3] + chosen_gap

    # Если между концом текста и нижними столбиками осталось свободное место — рисуем граф нейросети
    if not is_landscape:
        graph_top = curr_y + int(24 * scale)
        graph_bottom = safe_bottom_y - int(10 * scale)
        if graph_bottom - graph_top >= int(220 * scale):
            _draw_neural_graph_bg(
                img,
                palette,
                (pad + int(20 * scale), graph_top, w - pad - int(20 * scale), graph_bottom),
                scale,
            )

    draw.text((pad, footer_y), spec.footer, font=font_footer, fill=palette.muted)
    img.save(output_path, quality=95)

