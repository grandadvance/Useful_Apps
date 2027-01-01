from PIL import Image, ImageDraw
from cube_image import CubeGridAnimator
from graphics_utils import CanvasPainter, FontManager
from models import StoryProject, THEMES

class StoryAnimator:
    def __init__(self, project: StoryProject) -> None:
        self.project = project
        self.palette = THEMES.get(project.theme_key, THEMES["graphite_chrome"])
        self.painter = CanvasPainter(self.palette, project.width, project.height)
        self.cube_anim = CubeGridAnimator(self.palette, self.painter.scale)
        self.cached_image = self.cube_anim.load_image(project.slide.image_path, int(860 * self.painter.scale))

    @staticmethod
    def _blend_hex(c1: str, c2: str, t: float) -> str:
        t = max(0.0, min(1.0, t))
        r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
        r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        return f"#{r:02x}{g:02x}{b:02x}"

    def render_frame(self, title_alpha: float, line_alphas: list[float], bars_p: float, cube_p: float) -> Image.Image:
        slide = self.project.slide
        w, h = self.project.width, self.project.height
        scale = self.painter.scale
        pad = self.painter.pad

        img = Image.new("RGB", (w, h), self.palette.bg)
        draw = ImageDraw.Draw(img)

        header_y = pad + int(h * 0.025)
        header_h = int(52 * scale)
        font_tag = FontManager.get(int(28 * scale), bold=True)
        font_footer = FontManager.get(int(28 * scale), bold=False)

        draw.text((pad, header_y + int(4 * scale)), slide.tag.upper(), font=font_tag, fill=self.palette.muted)
        draw.line([(pad, header_y + header_h), (w - pad, header_y + header_h)], fill=self.palette.line, width=max(2, int(2 * scale)))

        blocks_bottom = h - pad - int(h * 0.035)
        fb = draw.textbbox((0, 0), slide.footer or "Ag", font=font_footer)
        footer_y = blocks_bottom - (fb[3] - fb[1]) - int(2 * scale)
        content_w = w - 2 * pad
        gap = int(14 * scale)

        footer_w = draw.textbbox((0, 0), slide.footer, font=font_footer)[2] if slide.footer else 0
        bars_w = min(int(content_w * 0.44), max(int(content_w * 0.36), content_w - footer_w - int(32 * scale)))
        bar_w = max(int(34 * scale), (bars_w - 2 * gap) // 3)
        bars_top = self.painter.draw_growth_bars(img, w - pad, blocks_bottom, bar_w, int(h * 0.11), gap, bars_p)
        safe_bottom = bars_top - int(20 * scale)

        curr_y = header_y + header_h + int(34 * scale)
        max_title_h = int((safe_bottom - curr_y) * 0.24)
        font_title, wrapped_title, title_sp = self.painter.fit_title(draw, slide.title, content_w, max_title_h)
        title_c = self._blend_hex(self.palette.bg, self.palette.title, title_alpha)
        draw.multiline_text((pad, curr_y), wrapped_title, font=font_title, fill=title_c, spacing=title_sp)
        tb = draw.multiline_textbbox((pad, curr_y), wrapped_title, font=font_title, spacing=title_sp)
        curr_y = tb[3] + int(28 * scale)

        indent_x = int(34 * scale)
        body_font = FontManager.get(int(32 * scale), bold=False)
        body_sp = int(8 * scale)
        item_gap = int(16 * scale)
        reserved_img_h = int(460 * scale) if self.cached_image else 0
        max_text_bottom = safe_bottom - reserved_img_h

        for size in range(int(34 * scale), int(18 * scale), -2):
            cand = FontManager.get(size, bold=False)
            sp = max(5, int(size * 0.25))
            ig = max(10, int(size * 0.55))
            tot = 0
            for idx, line in enumerate(slide.lines):
                wl = self.painter.wrap_text(draw, line, cand, content_w - indent_x)
                lb = draw.multiline_textbbox((0, 0), wl, font=cand, spacing=sp)
                tot += (lb[3] - lb[1]) + (ig if idx < len(slide.lines) - 1 else 0)
            if curr_y + tot <= max_text_bottom:
                body_font, body_sp, item_gap = cand, sp, ig
                break

        bullet_r = max(5, int(body_font.size * 0.22))
        for idx, line in enumerate(slide.lines):
            alpha = line_alphas[idx] if idx < len(line_alphas) else 0.0
            wrapped = self.painter.wrap_text(draw, line, body_font, content_w - indent_x)
            lb = draw.multiline_textbbox((pad + indent_x, curr_y), wrapped, font=body_font, spacing=body_sp)
            if alpha > 0.01:
                offset = int((1.0 - alpha) * 22 * scale)
                dot_c = self._blend_hex(self.palette.bg, self.palette.accent, alpha)
                txt_c = self._blend_hex(self.palette.bg, self.palette.body, alpha)
                dot_y = curr_y + int(body_font.size * 0.42)
                draw.ellipse([pad + offset, dot_y, pad + offset + bullet_r * 2, dot_y + bullet_r * 2], fill=dot_c)
                draw.multiline_text((pad + indent_x + offset, curr_y), wrapped, font=body_font, fill=txt_c, spacing=body_sp)
            curr_y = lb[3] + item_gap

        if self.cached_image and safe_bottom - curr_y >= int(160 * scale):
            self.cube_anim.draw_assembled(
                img,
                self.cached_image,
                (pad, curr_y + int(12 * scale), w - pad, safe_bottom - int(6 * scale)),
                cube_p,
            )

        draw.text((pad, footer_y), slide.footer, font=font_footer, fill=self.palette.muted)
        return img

    def build_all_frames(self) -> list[tuple[Image.Image, int]]:
        timeline: list[tuple[Image.Image, int]] = []
        fps = max(5, self.project.fps)
        frame_ms = max(20, (1000 // fps // 10) * 10)
        step_sec = max(0.1, self.project.step_sec)
        target_total_ms = max(1000, int(self.project.hold_sec * 1000))
        n_lines = len(self.project.slide.lines)

        intro_steps = max(3, int(fps * step_sec))
        for f in range(1, intro_steps + 1):
            p = f / intro_steps
            timeline.append((self.render_frame(p, [0.0] * n_lines, p * 0.3, 0.0), frame_ms))

        for l_idx in range(n_lines):
            l_steps = max(3, int(fps * step_sec))
            for f in range(1, l_steps + 1):
                alphas = [1.0] * l_idx + [f / l_steps] + [0.0] * (n_lines - l_idx - 1)
                bar_p = 0.3 + 0.7 * ((l_idx + f / l_steps) / max(1, n_lines))
                timeline.append((self.render_frame(1.0, alphas, bar_p, 0.0), frame_ms))

        if self.cached_image:
            cube_steps = max(6, int(fps * step_sec * 2.2))
            for f in range(1, cube_steps + 1):
                timeline.append((self.render_frame(1.0, [1.0] * n_lines, 1.0, f / cube_steps), frame_ms))

        anim_ms = sum(d for _, d in timeline)
        hold_ms = max(500, target_total_ms - anim_ms)
        final_img = self.render_frame(1.0, [1.0] * n_lines, 1.0, 1.0)
        timeline.append((final_img, hold_ms))
        return timeline

