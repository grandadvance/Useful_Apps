from PIL import Image, ImageDraw
from graphics_utils import CanvasPainter, FontManager
from models import StoryProject, StorySlide, THEMES


class StoryAnimator:
    def __init__(self, project: StoryProject) -> None:
        self.project = project
        self.palette = THEMES.get(project.theme_key, THEMES["graphite_chrome"])
        self.painter = CanvasPainter(self.palette, project.width, project.height)

    @staticmethod
    def _blend_hex(c1: str, c2: str, t: float) -> str:
        t = max(0.0, min(1.0, t))
        r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
        r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        return f"#{r:02x}{g:02x}{b:02x}"

    def render_frame(self, slide: StorySlide, title_alpha: float, visible_bullets: list[float], bars_progress: float) -> Image.Image:
        w, h = self.project.width, self.project.height
        scale = self.painter.scale
        pad = self.painter.pad

        img = Image.new("RGB", (w, h), self.palette.bg)
        draw = ImageDraw.Draw(img)

        top_safe = int(h * 0.08)
        bottom_safe = int(h * 0.08)
        header_y = pad + top_safe
        header_h = int(100 * scale)

        font_tag = FontManager.get(int(26 * scale), bold=True)
        font_num = FontManager.get(int(28 * scale), bold=True)
        font_footer = FontManager.get(int(24 * scale), bold=False)

        draw.line([(pad, header_y + header_h), (w - pad, header_y + header_h)], fill=self.palette.line, width=max(2, int(2 * scale)))
        draw.text((pad, header_y + int(30 * scale)), slide.tag.upper(), font=font_tag, fill=self.palette.muted)

        badge_r = int(32 * scale)
        bx, by = w - pad - badge_r, header_y + int(44 * scale)
        draw.ellipse([bx - badge_r, by - badge_r, bx + badge_r, by + badge_r], fill=self.palette.accent)
        num_str = f"{slide.index:02d}"
        nb = draw.textbbox((0, 0), num_str, font=font_num)
        draw.text((bx - (nb[2] - nb[0]) / 2, by - (nb[3] - nb[1]) / 2 - int(4 * scale)), num_str, font=font_num, fill="#FFFFFF")

        blocks_bottom = h - pad - bottom_safe
        fb = draw.textbbox((0, 0), slide.footer or "Ag", font=font_footer)
        footer_y = blocks_bottom - (fb[3] - fb[1]) - int(2 * scale)
        content_w = w - 2 * pad
        gap = int(14 * scale)

        footer_w = draw.textbbox((0, 0), slide.footer, font=font_footer)[2] if slide.footer else 0
        bars_w = min(int(content_w * 0.44), max(int(content_w * 0.36), content_w - footer_w - int(32 * scale)))
        bar_w = max(int(34 * scale), (bars_w - 2 * gap) // 3)
        max_bar_h = int(h * 0.13)
        bars_top = self.painter.draw_growth_bars(img, w - pad, blocks_bottom, bar_w, max_bar_h, gap, bars_progress)
        safe_bottom = bars_top - int(24 * scale)

        curr_y = header_y + header_h + int(48 * scale)
        max_title_h = int((safe_bottom - curr_y) * 0.40)
        font_title, wrapped_title, title_sp = self.painter.fit_title(draw, slide.title, content_w, max_title_h)
        title_color = self._blend_hex(self.palette.bg, self.palette.title, title_alpha)
        draw.multiline_text((pad, curr_y), wrapped_title, font=font_title, fill=title_color, spacing=title_sp)
        tb = draw.multiline_textbbox((pad, curr_y), wrapped_title, font=font_title, spacing=title_sp)
        curr_y = tb[3] + int(46 * scale)

        avail_h = max(int(100 * scale), safe_bottom - curr_y)
        indent_x = int(38 * scale)
        body_font = FontManager.get(int(34 * scale), bold=False)
        body_sp = int(10 * scale)
        item_gap = int(26 * scale)

        for size in range(int(38 * scale), int(20 * scale), -2):
            cand = FontManager.get(size, bold=False)
            sp = max(6, int(size * 0.30))
            ig = max(16, int(size * 0.80))
            tot = 0
            for idx, b_text in enumerate(slide.bullets):
                w_line = self.painter.wrap_text(draw, b_text, cand, content_w - indent_x)
                lb = draw.multiline_textbbox((0, 0), w_line, font=cand, spacing=sp)
                tot += (lb[3] - lb[1]) + (ig if idx < len(slide.bullets) - 1 else 0)
            if tot <= avail_h:
                body_font, body_sp, item_gap = cand, sp, ig
                break

        bullet_r = max(6, int(body_font.size * 0.22))
        for idx, b_text in enumerate(slide.bullets):
            alpha = visible_bullets[idx] if idx < len(visible_bullets) else 0.0
            wrapped = self.painter.wrap_text(draw, b_text, body_font, content_w - indent_x)
            lb = draw.multiline_textbbox((pad + indent_x, curr_y), wrapped, font=body_font, spacing=body_sp)
            if alpha > 0.01:
                offset = int((1.0 - alpha) * 24 * scale)
                dot_c = self._blend_hex(self.palette.bg, self.palette.accent, alpha)
                txt_c = self._blend_hex(self.palette.bg, self.palette.body, alpha)
                dot_y = curr_y + int(body_font.size * 0.42)
                draw.ellipse([pad + offset, dot_y, pad + offset + bullet_r * 2, dot_y + bullet_r * 2], fill=dot_c)
                draw.multiline_text((pad + indent_x + offset, curr_y), wrapped, font=body_font, fill=txt_c, spacing=body_sp)
            curr_y = lb[3] + item_gap

        if safe_bottom - curr_y >= int(240 * scale):
            self.painter.draw_neural_bg(
                img,
                (pad + int(16 * scale), curr_y + int(20 * scale), w - pad - int(16 * scale), safe_bottom - int(10 * scale)),
                slide.index,
                bars_progress,
            )

        draw.text((pad, footer_y), slide.footer, font=font_footer, fill=self.palette.muted)
        return img

    def build_all_frames(self) -> list[tuple[Image.Image, int]]:
        timeline: list[tuple[Image.Image, int]] = []
        fps = max(5, self.project.fps)
        frame_ms = max(20, int(1000 / fps))
        step_sec = max(0.1, self.project.step_sec)
        hold_ms = max(200, int(self.project.hold_sec * 1000))

        for slide in self.project.slides:
            n_bullets = len(slide.bullets)
            intro_steps = max(3, int(fps * step_sec))
            for f in range(1, intro_steps + 1):
                p = f / intro_steps
                timeline.append((self.render_frame(slide, p, [0.0] * n_bullets, p * 0.4), frame_ms))

            for b_idx in range(n_bullets):
                b_steps = max(3, int(fps * step_sec))
                for f in range(1, b_steps + 1):
                    alphas = [1.0] * b_idx + [f / b_steps] + [0.0] * (n_bullets - b_idx - 1)
                    bar_p = 0.4 + 0.6 * ((b_idx + f / b_steps) / max(1, n_bullets))
                    timeline.append((self.render_frame(slide, 1.0, alphas, bar_p), frame_ms))

            last_frame = self.render_frame(slide, 1.0, [1.0] * n_bullets, 1.0)
            timeline.append((last_frame, hold_ms))
        return timeline
