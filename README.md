# slidesgen —— Markdown → 单文件 HTML 幻灯片

```
your.md ──① Markdown → 每页一段 HTML──┐
                                      ├──② Jinja2 装进一个文件──► out/slides.html
src/slidesgen/templates/ ─┐           │        （CSS + JSON + JS 全内联）
src/slidesgen/static/ ────┼── 外壳 ──┘
```

## 快速开始

```bash
uv sync
uv run slidesgen your.md -o out/slides.html
open out/slides.html
```

其他入口：

```bash
uv run slidesgen --demo -o out/demo.html       # 渲染内置演示页（调样式用）
uv run slidesgen your.md --no-inline-images    # 保留图片外链
uv run pytest -q                               # 不变量测试
```

## 目录

| 路径 | 作用 |
| --- | --- |
| `src/slidesgen/build.py` | 分页、Markdown 渲染、图片内联、Jinja2 渲染、写盘 |
| `src/slidesgen/markdown_ext.py` | 公式保护（构建期不解析，交给浏览器 MathJax） |
| `src/slidesgen/images.py` | 本地图 → `data:image/webp;base64` |
| `src/slidesgen/templates/slides.html.j2` | 单文件模板骨架 |
| `src/slidesgen/static/slides.css` | 标题条、翻页动画、排版、hljs 主题 |
| `src/slidesgen/static/slides.js` | 标题提取、引号间距、整页自适应缩放、翻页与键盘 |
| `tests/test_build.py` | 构建流水线不变量测试 |

> Markdown 用独占一行的 `---` 分页，每页以 `# 标题` 开头。

## 实现要点

### ① Markdown → 每页 HTML

- **分页**：独占一行的 `---`，跳过围栏代码块。
- **每页独立渲染**：每页都带自己的 `<h1>`。
- **公式只保护不解析**：`$...$` / `$$...$$` 换成占位符，渲染后换回并转义 `<`、`>`。代码块内不处理。

### ② Jinja2 → 单文件

模板里只有三处动态内容：

```jinja
<style>{{ style_css }}</style>
<script id="slides-data" type="application/json">{{ slides | tojson }}</script>
<script>{{ slides_js }}</script>
```

`tojson` 会把 `<` 转成 `\u003c`，数据里出现 `</script>` 也不会提前闭合数据块。

### ③ 运行期 JS

1. `JSON.parse` → `makeSlide()`：开头的 `<h1>` 提进 `.titlebar`（不参与缩放），其余进 `.inner`。
2. `spaceChineseQuotes()`：中英文与 `“”「」` 交界处补空格，跳过 `pre/code/svg/math/img`。
3. `fitSlides()`：二分标题字号（≤ 30% 屏高）→ 二分 `--image-height` → `transform: scale()`（只缩不放）。
4. `ResizeObserver` + 图片 `load` + `fonts.ready` + `MathJax.typesetPromise` 之后重算。
5. 翻页动画、键盘、`sessionStorage` 记页码（不动 URL）。

## 外部依赖

仅两个 CDN 脚本：MathJax 与 highlight.js。页面本身（CSS/JS/数据/图片）全部内联在一个 HTML 文件中。
