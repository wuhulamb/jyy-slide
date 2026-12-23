"""图片内联：本地图片 → ``data:image/webp;base64,...``。

这是「单文件」最关键的一步，也是体积从 20 KB 涨到 1 MB 的原因：
原文件里 13 张图全部是 base64，除了 CDN 上的 MathJax / highlight.js
没有任何外部 ``src``。代价是页面首屏要解析整张图，收益是拷走一个
html 就能离线放映、不怕相对路径和图片失效。
"""

from __future__ import annotations

import base64
import io
import re
from dataclasses import dataclass
from pathlib import Path

#: 匹配 <img ... src="...">，跳过已经是 data:/http(s):/协议相对地址的
_IMG_SRC = re.compile(r'(<img\b[^>]*?\bsrc=")([^"]+)(")', re.I)


@dataclass
class InlinedImage:
    source: Path
    raw_bytes: int
    webp_bytes: int
    width: int
    height: int
    data_uri: str


def to_webp_data_uri(path: Path, max_width: int = 1600, quality: int = 82) -> InlinedImage:
    """把图片读进来、必要时缩小、编码成 webp，返回 data URI。"""
    from PIL import Image  # 延迟导入：不装图片依赖时也能跑纯文本 deck

    raw = path.read_bytes()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        # webp 支持透明，但调色板/灰度图转成 RGB(A) 编码质量更稳定
        if im.mode in ("P", "PA", "LA"):
            im = im.convert("RGBA")
        elif im.mode not in ("RGBA", "RGB"):
            im = im.convert("RGB")

        if im.width > max_width:
            height = round(im.height * max_width / im.width)
            im = im.resize((max_width, height), Image.LANCZOS)

        buf = io.BytesIO()
        im.save(buf, format="WEBP", quality=quality, method=4)
        width, height = im.size

    payload = buf.getvalue()
    uri = "data:image/webp;base64," + base64.b64encode(payload).decode("ascii")
    return InlinedImage(
        source=path,
        raw_bytes=len(raw),
        webp_bytes=len(payload),
        width=width,
        height=height,
        data_uri=uri,
    )


def inline_images(
    slides: list[str],
    base_dir: Path,
    *,
    max_width: int = 1600,
    quality: int = 82,
    enabled: bool = True,
) -> tuple[list[str], list[InlinedImage]]:
    """把每页 HTML 里的本地图片换成 data URI，返回 (新页面, 处理记录)。"""
    if not enabled:
        return slides, []

    cache: dict[Path, InlinedImage] = {}
    done: list[InlinedImage] = []

    def repl(m: re.Match[str]) -> str:
        src = m.group(2)
        if src.startswith(("data:", "http://", "https://", "//")):
            return m.group(0)

        # src 可能带查询串或 URL 编码
        rel = src.split("?", 1)[0].split("#", 1)[0]
        path = (base_dir / rel).resolve()
        if not path.is_file():
            print(f"  ! 找不到图片 {src}，保持原样")
            return m.group(0)

        if path not in cache:
            try:
                cache[path] = to_webp_data_uri(path, max_width=max_width, quality=quality)
            except Exception as exc:  # 坏图不应该让整份讲义构建失败
                print(f"  ! 无法处理 {src}（{exc}），保持原样")
                return m.group(0)
            done.append(cache[path])

        return m.group(1) + cache[path].data_uri + m.group(3)

    return [(_IMG_SRC.sub(repl, page) if "<img" in page else page) for page in slides], done
