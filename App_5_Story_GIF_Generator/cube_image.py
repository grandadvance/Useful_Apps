from pathlib import Path
from PIL import Image, ImageDraw
from models import ThemePalette

class CubeGridAnimator:
    def __init__(self, palette: ThemePalette, scale: float) -> None:
        self.palette = palette
        self.scale = scale
        self.grid_n = 3
        self.order = [0, 4, 8, 2, 6, 1, 7, 3, 5]

    @staticmethod
    def load_image(image_path: Path | None, max_side: int) -> Image.Image | None:
        if not image_path or not image_path.exists():
            return None
        try:
            src = Image.open(image_path).convert("RGBA")
        except Exception:
            return None

        w, h = src.size
        if w <= 0 or h <= 0:
            return None
        ratio = min(max_side / w, max_side / h, 1.0)
        new_w = max(12, int(w * ratio))
        new_h = max(12, int(h * ratio))
        return src.resize((new_w, new_h), Image.Resampling.LANCZOS)

    @staticmethod
    def _ease_out(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return 1.0 - (1.0 - t) ** 3

    def draw_assembled(
        self,
        canvas: Image.Image,
        src_img: Image.Image | None,
        box: tuple[int, int, int, int],
        progress: float,
    ) -> None:
        if src_img is None or progress <= 0.01:
            return

        x0, y0, x1, y1 = box
        avail_w = x1 - x0
        avail_h = y1 - y0
        if avail_w < int(180 * self.scale) or avail_h < int(160 * self.scale):
            return

        iw, ih = src_img.size
        fit_ratio = min(avail_w / iw, avail_h / ih)
        target_w = max(18, int(iw * fit_ratio))
        target_h = max(18, int(ih * fit_ratio))
        fitted = src_img.resize((target_w, target_h), Image.Resampling.LANCZOS)

        cx = x0 + (avail_w - target_w) // 2
        cy = y0 + (avail_h - target_h) // 2

        overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)

        pad_frame = int(10 * self.scale)
        border_c = (255, 255, 255, 45) if self.palette.is_dark else (29, 29, 31, 40)
        odraw.rounded_rectangle(
            [cx - pad_frame, cy - pad_frame, cx + target_w + pad_frame, cy + target_h + pad_frame],
            radius=int(16 * self.scale),
            outline=border_c,
            width=max(2, int(2 * self.scale)),
        )

        n = self.grid_n
        gap = max(2, int(4 * self.scale))
        cell_w = (target_w - gap * (n - 1)) // n
        cell_h = (target_h - gap * (n - 1)) // n
        src_cw = target_w // n
        src_ch = target_h // n
        total_tiles = n * n

        for rank, tile_idx in enumerate(self.order):
            start_t = (rank / total_tiles) * 0.65
            raw_p = (progress - start_t) / 0.35
            eased = self._ease_out(raw_p)
            if eased <= 0.01:
                continue

            row = tile_idx // n
            col = tile_idx % n
            tx = cx + col * (cell_w + gap)
            ty = cy + row * (cell_h + gap)

            sx0 = col * src_cw
            sy0 = row * src_ch
            sx1 = target_w if col == n - 1 else (col + 1) * src_cw
            sy1 = target_h if row == n - 1 else (row + 1) * src_ch
            tile = fitted.crop((sx0, sy0, sx1, sy1)).resize((cell_w, cell_h), Image.Resampling.LANCZOS)

            cur_w = max(4, int(cell_w * (0.45 + 0.55 * eased)))
            cur_h = max(4, int(cell_h * (0.45 + 0.55 * eased)))
            tile_scaled = tile.resize((cur_w, cur_h), Image.Resampling.BILINEAR)

            alpha_mask = tile_scaled.split()[3].point(lambda a: int(a * eased))
            tile_scaled.putalpha(alpha_mask)

            px = tx + (cell_w - cur_w) // 2
            py = ty + (cell_h - cur_h) // 2
            overlay.paste(tile_scaled, (px, py), tile_scaled)

        combined = Image.alpha_composite(canvas.convert("RGBA"), overlay)
        canvas.paste(combined.convert("RGB"))
