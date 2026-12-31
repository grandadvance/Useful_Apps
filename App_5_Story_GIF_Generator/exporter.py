from pathlib import Path
from PIL import Image


class GifExporter:
    def save_gif(self, timeline: list[tuple[Image.Image, int]], output_path: Path | str) -> None:
        if not timeline:
            raise ValueError("Список кадров пуст.")

        target = Path(output_path)
        frames = [item[0].convert("P", palette=Image.ADAPTIVE, colors=128) for item in timeline]
        durations = [item[1] for item in timeline]

        frames[0].save(
            target,
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            optimize=True,
        )
