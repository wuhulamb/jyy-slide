"""构建流水线：Markdown → 每页 HTML → Jinja2 → 单文件 HTML。"""

from __future__ import annotations

import re
import time
import tomllib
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
_HEX_COLOR = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_CONFIG_NAME = "slidesgen.toml"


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


def normalize_color(value: str) -> str:
    """把 ``#rgb`` / ``#rrggbb`` 规范成小写 6 位十六进制颜色。"""
    match = _HEX_COLOR.match(value.strip())
    if not match:
        raise ValueError(f"无效的颜色值：{value!r}（示例：#9b2033 或 #abc）")
    digits = match.group(1).lower()
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return "#" + digits


def find_config(source: Path) -> Path | None:
    """从 Markdown 所在目录向上查找 slidesgen.toml，再尝试当前目录。"""
    seen: set[Path] = set()
    for base in (source.resolve().parent, Path.cwd().resolve()):
        for directory in (base, *base.parents):
            if directory in seen:
                continue
            seen.add(directory)
            candidate = directory / _CONFIG_NAME
            if candidate.is_file():
                return candidate
    return None


def load_config(source: Path) -> dict:
    path = find_config(source)
    if path is None:
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def header_color_from_config(config: dict) -> str | None:
    theme = config.get("theme")
    value = theme.get("header_color") if isinstance(theme, dict) else None
    if value is None:
        value = config.get("header_color")
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("配置项 theme.header_color 必须是字符串")
    return normalize_color(value)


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
) -> BuildResult:
    """构建一份单文件幻灯片。"""
    started = time.perf_counter()
    source = Path(source)
    normalized_header = header_color_from_config(load_config(source))

    markdown_text = source.read_text(encoding="utf-8")
    pages = render_slides(markdown_text)
    if not pages:
        raise SystemExit(f"{source}: 一页都没有解析出来")

    pages, images = images_mod.inline_images(pages, base_dir=source.parent)
    deck_title = guess_title(pages, fallback=source.stem)

    html = _template("slides.html.j2").render(
        title=deck_title,
        slides=pages,
        style_css=_static("slides.css"),
        slides_js=_static("slides.js"),
        source_name=source.name,
        generated_at=time.strftime("%Y-%m-%d %H:%M"),
        header_color=normalized_header,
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
