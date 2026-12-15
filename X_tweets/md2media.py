import argparse
from pathlib import Path

from exporter import save_media
from parser_md import split_slides
from renderer import render_all_slides


def main():
    parser = argparse.ArgumentParser(description="Markdown Slides + Math + Code -> GIF / MP4")
    parser.add_argument("input", type=Path, help="Путь к .md файлу")
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=Path("output.mp4"),
        help="Выходной файл (.mp4 или .gif)",
    )
    parser.add_argument("--fps", type=int, default=20, help="Кадров в секунду (по умолчанию 20)")
    parser.add_argument(
        "--gif",
        action="store_true",
        help="Дополнительно сохранить .gif рядом с выходным .mp4 файлом",
    )
    args = parser.parse_args()

    raw_md = args.input.read_text(encoding="utf-8")
    slides = split_slides(raw_md)
    frames = render_all_slides(slides, fps=args.fps)
    save_media(frames, args.out, fps=args.fps, also_gif=args.gif)


if __name__ == "__main__":
    main()
