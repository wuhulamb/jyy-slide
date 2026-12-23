"""构建流水线的几个关键不变量。跑法：uv run pytest -q"""

from __future__ import annotations

import json
import re
from pathlib import Path

from slidesgen.build import build, render_slides, split_slides
from slidesgen.markdown_ext import preprocess, restore


def test_split_ignores_fenced_separator():
    text = "# A\n\n---\n\n# B\n\n```yaml\n---\nfoo: 1\n---\n```\n"
    pages = split_slides(text)
    assert len(pages) == 2, pages
    assert pages[1].startswith("# B")


def test_math_is_protected_then_restored():
    protected, store = preprocess("斜率 $a_i + b^2$ 与 $x < y$")
    assert "MATHPROTECT" in protected
    assert "_i" not in protected  # 下划线不会被 Markdown 当成斜体
    html = restore("<p>" + protected + "</p>", store)
    assert "$a_i + b^2$" in html
    assert "&lt;" in html


def test_each_page_keeps_its_own_h1():
    pages = render_slides("# 一\n\n## 小节\n\n---\n\n# 二\n")
    assert all(re.match(r"\s*<h1", p) for p in pages)
    assert len(pages) == 2


def test_build_emits_single_file(tmp_path: Path):
    deck = tmp_path / "deck.md"
    deck.write_text("# 测试讲义\n\n## 公式\n\n$a_i$\n\n---\n\n# 二\n\n- a\n- b\n", encoding="utf-8")
    out = tmp_path / "out" / "deck.html"

    result = build(deck, out)
    html = out.read_text(encoding="utf-8")

    assert result.slides == 2
    assert "<title>测试讲义</title>" in html
    assert "MATHPROTECT" not in html and "$a_i$" in html
    # 数据块是合法 JSON，且 < 已被 tojson 转义
    data = html.split('id="slides-data" type="application/json">', 1)[1]
    data = data.split("</script>", 1)[0]
    assert "\\u003c" in data and "</h1>" not in data
    assert len(json.loads(data)) == 2
    # 没有外部资源（除 CDN 两个脚本）
    assert not re.search(r'src="(?!https://cdn\.jsdelivr\.net|data:)', html)


def test_header_color_can_be_customized_by_config(tmp_path: Path):
    deck = tmp_path / "deck.md"
    deck.write_text("# 标题\n", encoding="utf-8")
    out = tmp_path / "deck.html"
    (tmp_path / "slidesgen.toml").write_text(
        "[theme]\nheader_color = \"#1e3a8a\"\n", encoding="utf-8"
    )

    build(deck, out)
    html = out.read_text(encoding="utf-8")
    assert ":root { --header: #1e3a8a; }" in html

    (tmp_path / "slidesgen.toml").write_text(
        "[theme]\nheader_color = \"abc\"\n", encoding="utf-8"
    )
    build(deck, out)
    assert ":root { --header: #aabbcc; }" in out.read_text(encoding="utf-8")
