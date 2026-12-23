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
uv run slidesgen your.md
```

默认在 Markdown 所在目录生成同名 HTML（`your.html`）。也可以指定输出路径：

```bash
uv run slidesgen your.md slides.html
```

用浏览器打开生成的 HTML 文件即可放映。图片会自动以 base64 内联到 HTML 中。

### 配置文件

在 Markdown 文件所在目录或其任意上级目录创建 `slidesgen.toml`：

```toml
[theme]
header_color = "#9b2033"
```

修改 `header_color` 即可更换主题色，其他配色会自动适配。程序会从 Markdown 所在目录向上查找配置文件；未找到时使用默认主题色。

[themes.md](themes.md) 中提供了各大学官网的主题配色及对应 SVG 色卡，可以从中挑选喜欢的颜色复制到 `slidesgen.toml`。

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
