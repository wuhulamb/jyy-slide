"""命令行入口：``slidesgen source.md [output.html]``。"""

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
        description="把 Markdown 转换为单文件 HTML 幻灯片",
    )
    parser.add_argument("source", type=Path, help="Markdown 源文件")
    parser.add_argument("output", nargs="?", type=Path, help="输出 HTML（默认与源文件同名）")
    args = parser.parse_args(argv)

    if not args.source.is_file():
        parser.error(f"找不到 {args.source}")

    try:
        result = build(args.source, args.output)
    except ValueError as exc:
        parser.error(str(exc))

    print(f"✓ {result.output}（{result.slides} 页，{_human(result.bytes)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
