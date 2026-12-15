import io

from PIL import Image
from playwright.sync_api import Page, sync_playwright

from parser_md import parse_slide_to_html
from template_html import build_slide_html


def _render_single_slide(page: Page, slide_md: str, slide_num: int, total_slides: int, fps: int) -> list[Image.Image]:
    html_body = parse_slide_to_html(slide_md)
    rendered_html = build_slide_html(html_body, slide_num, total_slides)
    page.set_content(rendered_html, wait_until="domcontentloaded")
    page.wait_for_timeout(50)

    steps_info = page.evaluate("window.getStepsInfo()")
    slide_frames: list[Image.Image] = []

    for step, info in enumerate(steps_info):
        step_type = info["type"]
        length = info["length"]

        if step_type == "code" and length > 0:
            duration_sec = min(2.6, max(0.8, length / 25.0))
            anim_frames = max(10, int(duration_sec * fps))
        elif step_type == "math":
            duration_sec = 1.7 if info.get("isBlockMath") else 1.15
            anim_frames = max(16, int(duration_sec * fps))
        else:
            anim_frames = max(10, int(0.75 * fps))

        for f in range(1, anim_frames + 1):
            progress = f / anim_frames
            page.evaluate(f"window.renderFrameState({step}, {progress})")
            png_bytes = page.screenshot()
            img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
            slide_frames.append(img)

        pause_frames = max(2, int(0.2 * fps))
        slide_frames.extend([slide_frames[-1]] * pause_frames)

    if slide_frames:
        end_pause = int(1 * fps)  # <-- 1.8 секунды задержки на готовом слайде
        slide_frames.extend([slide_frames[-1]] * end_pause)

    return slide_frames



def render_all_slides(slides: list[str], fps: int = 20) -> list[Image.Image]:
    all_frames: list[Image.Image] = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for idx, slide_md in enumerate(slides, start=1):
                print(f"Рендеринг слайда {idx}/{len(slides)}...")
                page = browser.new_page(viewport={"width": 1200, "height": 676})
                try:
                    frames = _render_single_slide(page, slide_md, idx, len(slides), fps)
                    all_frames.extend(frames)
                finally:
                    page.close()
        finally:
            browser.close()

    return all_frames

