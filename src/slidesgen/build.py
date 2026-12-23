"""构建流水线：Markdown → 每页 HTML → Jinja2 → 单文件 HTML。"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

import jinja2
import markdown

from . import images as images_mod
from .markdown_ext import preprocess, restore

#: 分页：独占一行的 ---
_SEPARATOR = re.compile(r"^\s*---\s*$")
_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_H1 = re.compile(r"<h1[^>]*>([\s\S]*?)</h1\s*>", re.I)


@dataclass
class BuildResult:
    output: Path
    html: str
    slides: int
    images: list[images_mod.InlinedImage] = field(default_factory=list)
    seconds: float = 0.0

    @property
    def bytes(self) -> int:
        return len(self.html.encode("utf-8"))


def split_slides(text: str) -> list[str]:
    """按 ``---`` 切页，代码块里的 ``---`` 不算分隔符。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    pages: list[str] = []
    buf: list[str] = []
    in_fence = False

    for line in text.split("\n"):
        if _FENCE.match(line):
            in_fence = not in_fence
            buf.append(line)
            continue
        if not in_fence and _SEPARATOR.match(line):
            pages.append("\n".join(buf))
            buf = []
            continue
        buf.append(line)

    pages.append("\n".join(buf))
    return [p.strip() for p in pages if p.strip()]


def _markdown() -> markdown.Markdown:
    return markdown.Markdown(
        extensions=["extra", "sane_lists"],
        output_format="html",
    )


def render_slides(markdown_text: str) -> list[str]:
    """每页独立跑一次 Markdown —— 和原文件「每页都有自己 h1」的结构一致。"""
    md = _markdown()
    rendered: list[str] = []
    for page in split_slides(markdown_text):
        protected, store = preprocess(page)
        html = md.convert(protected)
        md.reset()
        rendered.append(restore(html, store).strip())
    return rendered


def guess_title(pages: list[str], fallback: str = "Slides") -> str:
    """取第一页的 h1 作为 <title>；标题里可能还有 <code> 之类的行内标签。"""
    for page in pages:
        m = _H1.search(page)
        if m:
            text = re.sub(r"<[^>]+>", "", m.group(1))
            text = re.sub(r"\s+", " ", text).strip()
            if text:
                return text
    return fallback


def _static(name: str) -> str:
    return (
        resources.files("slidesgen").joinpath("static", name).read_text(encoding="utf-8")
    )


def _template(name: str) -> jinja2.Template:
    env = jinja2.Environment(
        loader=jinja2.PackageLoader("slidesgen", "templates"),
        autoescape=False,  # 页面 HTML 由 Markdown 生成，已经是可信内容
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    return env.get_template(name)


def build(
    source: Path | str,
    output: Path | str | None = None,
    *,
    title: str | None = None,
    inline_images_enabled: bool = True,
    max_image_width: int = 1600,
    image_quality: int = 82,
    demo: bool = False,
) -> BuildResult:
    """构建一份单文件幻灯片。

    ``demo=True`` 时忽略 Markdown，渲染空数据 —— 页面里的 DEMO_SLIDES 会接管，
    用来单独调 CSS/JS（原模板也是这样自测样式的）。
    """
    started = time.perf_counter()
    source = Path(source)

    if demo:
        pages: list[str] = []
        images: list[images_mod.InlinedImage] = []
        deck_title = title or "演示幻灯片"
    else:
        markdown_text = source.read_text(encoding="utf-8")
        pages = render_slides(markdown_text)
        if not pages:
            raise SystemExit(f"{source}: 一页都没有解析出来")

        images = []
        if inline_images_enabled:
            pages, images = images_mod.inline_images(
                pages,
                base_dir=source.parent,
                max_width=max_image_width,
                quality=image_quality,
            )
        deck_title = title or guess_title(pages, fallback=source.stem)

    html = _template("slides.html.j2").render(
        title=deck_title,
        slides=pages,
        style_css=_static("slides.css"),
        slides_js=_static("slides.js"),
        source_name=source.name,
        generated_at=time.strftime("%Y-%m-%d %H:%M"),
    )

    if output is None:
        output = source.with_suffix(".html")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")

    return BuildResult(
        output=output,
        html=html,
        slides=len(pages),
        images=images,
        seconds=time.perf_counter() - started,
    )
