"""Markdown 预处理：保护公式，交给浏览器端 MathJax 排版。

``$...$`` / ``$$...$$`` 在构建期不解析，只替换成占位符，渲染后再换回。
否则 ``$a_i$`` 里的下划线会被 Markdown 当成斜体。代码块里的内容跳过。
"""

from __future__ import annotations

import html as html_lib
import re

#: 围栏代码块：``` 或 ~~~，行首最多 3 个空格
_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")

#: 公式：$$...$$ 优先，其次 $...$
MATH_RE = re.compile(r"\$\$.+?\$\$|\$(?:\\.|[^$\\])+?\$", re.S)

_MATH_TOKEN = "MATHPROTECT{}END"


def transform_outside_fences(text: str, func) -> str:
    """对围栏代码块之外的文本执行 ``func``，代码块原样保留。"""
    out: list[str] = []
    buf: list[str] = []
    fence_char: str | None = None  # None 表示当前不在代码块里

    def flush() -> None:
        if buf:
            out.append(func("\n".join(buf)))
            buf.clear()

    for line in text.split("\n"):
        m = _FENCE.match(line)
        if fence_char is not None:
            out.append(line)
            if m and m.group(1)[0] == fence_char:
                fence_char = None
            continue
        if m:
            flush()
            fence_char = m.group(1)[0]
            out.append(line)
            continue
        buf.append(line)

    flush()
    return "\n".join(out)


def restore(rendered_html: str, store: list[str]) -> str:
    """把占位符换回公式原文（转义 HTML 特殊字符，防止公式里的 ``<`` 变成标签）。"""
    for i, math in enumerate(store):
        rendered_html = rendered_html.replace(
            _MATH_TOKEN.format(i), html_lib.escape(math, quote=False)
        )
    return rendered_html


def preprocess(text: str) -> tuple[str, list[str]]:
    """交给 Markdown 解析之前保护公式，返回 (处理后的文本, 公式列表)。"""
    store: list[str] = []

    def func(chunk: str) -> str:
        def stash(m: re.Match[str]) -> str:
            store.append(m.group(0))
            return _MATH_TOKEN.format(len(store) - 1)

        return MATH_RE.sub(stash, chunk)

    return transform_outside_fences(text, func), store
