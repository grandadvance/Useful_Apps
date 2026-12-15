from pathlib import Path

import imageio.v3 as iio
import numpy as np
from PIL import Image


def _write_mp4(frames: list[Image.Image], out_path: Path, fps: int) -> None:
    np_frames = np.stack([np.asarray(frame) for frame in frames], axis=0)
    iio.imwrite(
        out_path,
        np_frames,
        fps=fps,
        codec="libx264",
        pixelformat="yuv420p",
        macro_block_size=1,
    )
    print(f"Готово! MP4 сохранен в: {out_path} ({len(frames)} кадров)")


def _write_gif(frames: list[Image.Image], out_path: Path, fps: int) -> None:
    frame_duration = int(1000 / fps)
    gif_frames = [f.convert("P", palette=Image.ADAPTIVE) for f in frames]
    gif_frames[0].save(
        out_path,
        save_all=True,
        append_images=gif_frames[1:],
        duration=frame_duration,
        loop=0,
        optimize=True,
    )
    print(f"Готово! GIF сохранен в: {out_path} ({len(frames)} кадров)")


def save_media(
    frames: list[Image.Image],
    out_path: Path,
    fps: int = 20,
    also_gif: bool = False,
) -> None:
    if not frames:
        raise ValueError("Не удалось сгенерировать ни одного кадра.")

    suffix = out_path.suffix.lower()

    if suffix == ".gif":
        _write_gif(frames, out_path, fps)
    else:
        _write_mp4(frames, out_path, fps)
        if also_gif:
            gif_path = out_path.with_suffix(".gif")
            _write_gif(frames, gif_path, fps)
