"""slidesgen —— 把 Markdown 变成单文件 HTML 幻灯片。

复现三条流水线：
    Markdown  →  每页一段 HTML
    Jinja2    →  CSS + 数据 + JS 装进一个文件
    浏览器 JS →  翻页 + 整页自适应缩放（替代 reveal.js 的那部分工作）
"""

from .build import build, split_slides

__all__ = ["build", "split_slides"]
__version__ = "0.1.0"
