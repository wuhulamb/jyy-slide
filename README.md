# slidesgen

把 Markdown 转成单文件 HTML 幻灯片。

## 功能

- 使用 Markdown 编写幻灯片，独占一行的 `---` 用于分页
- 支持标题、列表、表格、引用、代码块和公式
- 支持将本地图片内联到 HTML 文件中
- 单文件输出，CSS、JS、数据全部内置
- 自动缩放内容以适配窗口，不滚动、不裁剪
- 支持键盘与触屏翻页、全屏、页码记忆和打印

## 示例

- [示例 Markdown](example/slides.md)
- [示例 HTML 幻灯片](example/slides.html)

## 使用

```bash
uv sync
uv run slidesgen your.md -o out/slides.html
```

用浏览器打开生成的 HTML 文件即可放映。

### 演示页

```bash
uv run slidesgen --demo -o out/demo.html
```

### 常用参数

```bash
uv run slidesgen your.md -o out/slides.html --title "自定义标题"
uv run slidesgen your.md -o out/slides.html --no-inline-images
uv run slidesgen your.md -o out/slides.html --max-image-width 1600 --image-quality 82
```

## 快捷键

| 按键 | 操作 |
| --- | --- |
| `Space` / `→` / `j` / `l` | 下一页 |
| `←` / `h` / `k` | 上一页 |
| `Home` / `End` | 首页 / 末页 |
| `f` | 切换全屏 |
| `q` | 关闭窗口 |

## 测试

```bash
uv run pytest -q
```
