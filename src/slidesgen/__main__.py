"""命令行入口：``slidesgen deck.md -o out/slides.html``。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .build import build


def _human(n: int) -> str:
    return f"{n / 1024 / 1024:.2f} MB" if n >= 1024 * 1024 else f"{n / 1024:.1f} KB"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="slidesgen",
        description="Markdown → Jinja2 模板 + 自写 CSS/JS → 单文件 HTML 幻灯片",
    )
    parser.add_argument("source", nargs="?", type=Path, help="Markdown 源文件")
    parser.add_argument("-o", "--output", type=Path, help="输出 html（默认与源文件同名）")
    parser.add_argument("-t", "--title", help="<title>，默认取第一页的 h1")
    parser.add_argument("--demo", action="store_true", help="不读 Markdown，渲染内置演示页")
    parser.add_argument(
        "--no-inline-images", action="store_true", help="保留图片外链，不做 base64 内联"
    )
    parser.add_argument("--max-image-width", type=int, default=1600)
    parser.add_argument("--image-quality", type=int, default=82)
    args = parser.parse_args(argv)

    if not args.demo and args.source is None:
        parser.error("需要 Markdown 源文件（或用 --demo）")
    if args.source is not None and not args.source.is_file() and not args.demo:
        parser.error(f"找不到 {args.source}")

    result = build(
        args.source or Path("slides.md"),
        args.output,
        title=args.title,
        inline_images_enabled=not args.no_inline_images,
        max_image_width=args.max_image_width,
        image_quality=args.image_quality,
        demo=args.demo,
    )

    print(f"✓ {result.output}  ({_human(result.bytes)})")
    print(f"  {result.slides} 页, 内联 {len(result.images)} 张图, "
          f"{result.seconds * 1000:.0f} ms")
    for img in result.images:
        print(
            f"    - {img.source.name}: {_human(img.raw_bytes)} → "
            f"{_human(img.webp_bytes)}  ({img.width}×{img.height} webp)"
        )
    print("  打开方式：浏览器直接打开该文件；Space/→ 翻页，f 全屏")
    return 0


if __name__ == "__main__":
    sys.exit(main())
