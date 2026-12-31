from PIL import Image, ImageDraw
from models import ThemePalette


class CircuitSchematicDrawer:
    def __init__(self, palette: ThemePalette, scale: float) -> None:
        self.palette = palette
        self.scale = scale
        self.w = max(2, int(2.6 * scale))
        self.is_dark = palette.is_dark
        self.bg_rgb = (38, 38, 40) if palette.is_dark else (245, 245, 247)

    @staticmethod
    def _ease_out(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return 1.0 - (1.0 - t) ** 3

    def _seg_state(self, progress: float, start: float, span: float) -> tuple[float, float]:
        raw = (progress - start) / max(0.01, span)
        eased = self._ease_out(raw)
        return eased, (1.0 - eased)

    def _colors(self, alpha: float) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int], tuple[int, int, int, int]]:
        a = max(0.0, min(1.0, alpha))
        base_l = (255, 255, 255) if self.is_dark else (29, 29, 31)
        line_c = (*base_l, int(72 * a))
        acc_c = (234, 106, 0, int(185 * a))
        glow_c = (234, 106, 0, int(55 * a))
        return line_c, acc_c, glow_c

    def draw(self, img: Image.Image, box: tuple[int, int, int, int], variant: int, progress: float = 1.0) -> None:
        if progress <= 0.01:
            return
        x0, y0, x1, y1 = box
        if (x1 - x0) < int(300 * self.scale) or (y1 - y0) < int(210 * self.scale):
            return
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        hw = min(int(230 * self.scale), (x1 - x0) // 2 - int(24 * self.scale))
        hh = min(int(115 * self.scale), (y1 - y0) // 2 - int(20 * self.scale))
        fly = int(120 * self.scale)

        mode = variant % 3
        if mode == 1:
            self._draw_potentiometer_lamp(d, cx, cy, hw, hh, fly, progress)
        elif mode == 2:
            self._draw_parallel_branch(d, cx, cy, hw, hh, fly, progress)
        else:
            self._draw_bridge_load(d, cx, cy, hw, hh, fly, progress)

        img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))

    def _draw_dc_source(self, d: ImageDraw.ImageDraw, x: int, y0: int, y1: int, alpha: float) -> None:
        if alpha <= 0.01:
            return
        line_c, acc_c, _ = self._colors(alpha)
        cy = (y0 + y1) // 2
        gap = int(10 * self.scale)
        long_r = int(22 * self.scale)
        short_r = int(12 * self.scale)
        d.line([(x, y0), (x, cy - gap)], fill=line_c, width=self.w)
        d.line([(x, cy + gap), (x, y1)], fill=line_c, width=self.w)
        d.line([(x - long_r, cy - gap), (x + long_r, cy - gap)], fill=acc_c, width=self.w)
        d.line([(x - short_r, cy + gap), (x + short_r, cy + gap)], fill=line_c, width=self.w + 1)

    def _draw_resistor_h(self, d: ImageDraw.ImageDraw, x0: int, x1: int, y: int, alpha: float) -> None:
        if alpha <= 0.01:
            return
        line_c, _, _ = self._colors(alpha)
        bg = (*self.bg_rgb, int(255 * alpha))
        cx = (x0 + x1) // 2
        rw, rh = int(34 * self.scale), int(12 * self.scale)
        d.line([(x0, y), (cx - rw, y)], fill=line_c, width=self.w)
        d.line([(cx + rw, y), (x1, y)], fill=line_c, width=self.w)
        d.rectangle([cx - rw, y - rh, cx + rw, y + rh], fill=bg, outline=line_c, width=self.w)

    def _draw_resistor_v(self, d: ImageDraw.ImageDraw, x: int, y0: int, y1: int, alpha: float) -> None:
        if alpha <= 0.01:
            return
        line_c, _, _ = self._colors(alpha)
        bg = (*self.bg_rgb, int(255 * alpha))
        cy = (y0 + y1) // 2
        rw, rh = int(12 * self.scale), int(30 * self.scale)
        d.line([(x, y0), (x, cy - rh)], fill=line_c, width=self.w)
        d.line([(x, cy + rh), (x, y1)], fill=line_c, width=self.w)
        d.rectangle([x - rw, cy - rh, x + rw, cy + rh], fill=bg, outline=line_c, width=self.w)

    def _draw_potentiometer_h(self, d: ImageDraw.ImageDraw, x0: int, x1: int, y: int, alpha: float) -> None:
        if alpha <= 0.01:
            return
        self._draw_resistor_h(d, x0, x1, y, alpha)
        _, acc_c, _ = self._colors(alpha)
        cx = (x0 + x1) // 2
        rh = int(12 * self.scale)
        top_y = y - int(32 * self.scale)
        arrow_y = y - rh - int(3 * self.scale)
        ah = int(6 * self.scale)
        d.line([(x0 + int(16 * self.scale), y), (x0 + int(16 * self.scale), top_y), (cx, top_y), (cx, arrow_y)], fill=acc_c, width=self.w)
        d.polygon([(cx, arrow_y), (cx - ah, arrow_y - ah), (cx + ah, arrow_y - ah)], fill=acc_c)

    def _draw_lamp_v(self, d: ImageDraw.ImageDraw, x: int, y0: int, y1: int, alpha: float) -> None:
        if alpha <= 0.01:
            return
        line_c, acc_c, glow_c = self._colors(alpha)
        bg = (*self.bg_rgb, int(255 * alpha))
        cy = (y0 + y1) // 2
        r, gr = int(22 * self.scale), int(32 * self.scale)
        d.line([(x, y0), (x, cy - r)], fill=line_c, width=self.w)
        d.line([(x, cy + r), (x, y1)], fill=line_c, width=self.w)
        d.ellipse([x - gr, cy - gr, x + gr, cy + gr], fill=glow_c)
        d.ellipse([x - r, cy - r, x + r, cy + r], fill=bg, outline=acc_c, width=self.w)
        off = int(r * 0.68)
        d.line([(x - off, cy - off), (x + off, cy + off)], fill=acc_c, width=self.w)
        d.line([(x - off, cy + off), (x + off, cy - off)], fill=acc_c, width=self.w)

    def _draw_node(self, d: ImageDraw.ImageDraw, x: int, y: int, alpha: float) -> None:
        if alpha <= 0.01:
            return
        _, acc_c, _ = self._colors(alpha)
        r = max(4, int(5 * self.scale))
        d.ellipse([x - r, y - r, x + r, y + r], fill=acc_c)

    def _draw_potentiometer_lamp(self, d: ImageDraw.ImageDraw, cx: int, cy: int, hw: int, hh: int, fly: int, p: float) -> None:
        x0, x1, y0, y1 = cx - hw, cx + hw, cy - hh, cy + hh
        a1, dx1 = self._seg_state(p, 0.00, 0.45)
        self._draw_dc_source(d, x0 - int(fly * dx1), y0, y1, a1)
        a2, dx2 = self._seg_state(p, 0.18, 0.45)
        self._draw_lamp_v(d, x1 + int(fly * dx2), y0, y1, a2)
        a3, dx3 = self._seg_state(p, 0.35, 0.45)
        off3 = int(fly * dx3)
        self._draw_potentiometer_h(d, x0 - off3, x1 - off3, y0, a3)
        a4, dx4 = self._seg_state(p, 0.50, 0.50)
        if a4 > 0.01:
            lc, _, _ = self._colors(a4)
            off4 = int(fly * dx4)
            d.line([(x0 + off4, y1), (x1 + off4, y1)], fill=lc, width=self.w)

    def _draw_parallel_branch(self, d: ImageDraw.ImageDraw, cx: int, cy: int, hw: int, hh: int, fly: int, p: float) -> None:
        x0, x1, y0, y1 = cx - hw, cx + hw, cy - hh, cy + hh
        xm = cx + int(hw * 0.15)
        a1, dx1 = self._seg_state(p, 0.00, 0.40)
        self._draw_dc_source(d, x0 - int(fly * dx1), y0, y1, a1)
        a2, dx2 = self._seg_state(p, 0.15, 0.40)
        self._draw_resistor_h(d, x0 - int(fly * dx2), xm - int(fly * dx2), y0, a2)
        a3, dx3 = self._seg_state(p, 0.30, 0.40)
        self._draw_resistor_v(d, xm + int(fly * dx3), y0, y1, a3)
        a4, dx4 = self._seg_state(p, 0.45, 0.45)
        off4 = int(fly * dx4)
        self._draw_lamp_v(d, x1 + off4, y0, y1, a4)
        if a4 > 0.01:
            lc, _, _ = self._colors(a4)
            d.line([(xm + off4, y0), (x1 + off4, y0)], fill=lc, width=self.w)
            d.line([(x0 + off4, y1), (x1 + off4, y1)], fill=lc, width=self.w)
            self._draw_node(d, xm + off4, y0, a4)
            self._draw_node(d, xm + off4, y1, a4)

    def _draw_bridge_load(self, d: ImageDraw.ImageDraw, cx: int, cy: int, hw: int, hh: int, fly: int, p: float) -> None:
        x0, x1, y0, y1, xm = cx - hw, cx + hw, cy - hh, cy + hh, cx
        a1, dx1 = self._seg_state(p, 0.00, 0.38)
        self._draw_dc_source(d, x0 - int(fly * dx1), y0, y1, a1)
        a2, dx2 = self._seg_state(p, 0.14, 0.38)
        self._draw_potentiometer_h(d, x0 - int(fly * dx2), xm - int(fly * dx2), y0, a2)
        a3, dx3 = self._seg_state(p, 0.28, 0.38)
        self._draw_resistor_v(d, xm + int(fly * dx3), y0, y1, a3)
        a4, dx4 = self._seg_state(p, 0.42, 0.38)
        self._draw_resistor_h(d, xm + int(fly * dx4), x1 + int(fly * dx4), y0, a4)
        a5, dx5 = self._seg_state(p, 0.55, 0.45)
        off5 = int(fly * dx5)
        self._draw_lamp_v(d, x1 + off5, y0, y1, a5)
        if a5 > 0.01:
            lc, _, _ = self._colors(a5)
            d.line([(x0 - off5, y1), (x1 - off5, y1)], fill=lc, width=self.w)
            self._draw_node(d, xm, y0, a5)
            self._draw_node(d, xm, y1, a5)
