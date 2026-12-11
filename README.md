# Ashlar for Gradio

`gradio-ashlar` 为同一套原生 Gradio 组件提供白垣 Vallum（浅色）和苍渊 Abyssus（深色）。主题包可独立使用，随包提供中文组件展厅。

![白垣主题下的 Gradio 组件索引](assets/light-1280.png)

## 安装与运行

在本项目目录中执行。安装展厅时带上 `gallery`，它会安装 Matplotlib。

```bash
python -m pip install '.[gallery]'
gradio-ashlar --host 127.0.0.1 --port 7860
```

打开 [组件索引](http://127.0.0.1:7860)，按类别浏览或搜索 Gradio 类名和别名。每个链接直达样例，分类导航保留所选主题。

在[对话与转写](http://127.0.0.1:7860/conversation)选择「载入录音样本」，按 Enter 发送，或上传 TXT / PCM WAV。Python 生成器逐段返回文字统计或录音信息。「下一次生成演示失败与重试」影响当前会话的一次请求，「重新生成」可复用原文字与附件。两个浏览器会话同时提交即可观察排队。

在远程工作区启动时可用 `gradio-ashlar --host 0.0.0.0 --port 7860`，从工作区的端口转发入口打开 7860。

[原生工作流画布](http://127.0.0.1:7860/workflow)展示空白合并和长度统计。较早的 Gradio 6.x 直接打开节点画布，6.33.0 可在 App 和 Workflow 视图间切换。也可用以下命令单独启动工作流。

```bash
gradio-ashlar --workflow --port 7861
```

使用 Poetry 开发时执行 `poetry install -E gallery`，然后运行 `poetry run gradio-ashlar`。只安装主题可使用 `python -m pip install .`，也可用 `poetry build` 生成 wheel 和源码包，从 `dist/` 安装。

## 最小接入

```python
import gradio as gr
from gradio_ashlar import Ashlar

with gr.Blocks(title="Ashlar for Gradio") as demo:
    text = gr.Textbox(label="消息")
    result = gr.Textbox(label="回复")
    send = gr.Button("发送", variant="primary")
    send.click(lambda message: message, text, result)

demo.launch(theme=Ashlar())
```

`Ashlar()` 随主题加载配色和通用控件样式，可直接传给 Blocks、Interface 和 ChatInterface 的 `launch(theme=...)`。已有使用 `ashlar_launch_options()` 的调用也可以继续使用，仍可追加自己的 CSS。Python 调色板通过 `VALLUM` 和 `ABYSSUS` 导出。

展厅主题按钮按「跟随系统 → 白垣 → 苍渊」循环。手动切换沿用 Gradio 的 `?__theme=light` 和 `?__theme=dark`，会重载页面并重建当前会话。

主题变量及通用控件样式来自 `@eacsu/mina-ui@0.1.2-alpha.1`，展厅顶栏使用 Mina 的 React 组件。Python 安装包已包含构建资源。修改前端后，在 `frontend` 内运行 `npm ci` 和 `npm run build` 重新生成资源。

## 兼容性与验证

| 项目 | 范围 |
| --- | --- |
| Gradio | 安装要求为 `gradio>=6.21.0,<7`。锁文件选择 **6.33.0**，兼容性验证覆盖 **6.21.0** 和 **6.33.0**。主题使用 `gr.themes.Base.set()` 和 `launch(theme=Ashlar())`，补充 CSS 基于 6.33.0 的组件结构。 |
| Python | 包元数据为 `>=3.10,<3.13`。实际安装与运行环境为 Linux x86_64、CPython 3.10.15 和 3.11.2。 |
| 浏览器 | Playwright 1.57.0 / Chromium 143。桌面 1280 × 720 和 1920 × 720、移动视口 390 × 857，各测浅色及深色。移动组使用触摸视口模拟。 |

验收覆盖消息换行、键盘焦点、下拉选项、转写编辑和主题切换。390 px 另验证了数据表可在表内横向滚动。双会话实测了排队、取消生成和失败重试，重试复用原附件且只保留一条用户消息。独立工作流把输入 `one    two` 合并为空格分隔的两个单词，返回长度 `7`。

设计基线为 Gradio 发布提交 `e68854a`。对照公共组件、两种宽度的对话画板和源码覆盖索引。覆盖表中的「页面」表示在实际 Gradio 页面查看到该组件；「操作」列出有操作证据的部分；「源码」表示只核对了接口或继承关系。[Gradio 6.33.0 源码](https://github.com/gradio-app/gradio/tree/e68854a38114e6cc3b02ac8729258fddc0506681) · [Figma 组件库](https://www.figma.com/design/1hdqpoJKxgZ6D0Pam7idHS?node-id=6-610) · [Figma 覆盖索引](https://www.figma.com/design/1hdqpoJKxgZ6D0Pam7idHS?node-id=12-2659)

运行回归检查前先启动展厅。浏览器脚本会创建隔离会话，将对话截图写入 `build/browser/`，并检查两会话排队、流式停止、上传下载、故障与重试。

```bash
poetry run pytest -q
poetry run playwright install chromium
poetry run python tests/browser_gallery.py
```

## 组件覆盖表

「主题」表示原生变量；「CSS」表示包内有额外的局部规则；「应用」表示需要组件参数、事件、内容或运行环境。组合组件同时继承其子组件的覆盖方式。

| 对话、输入与内容 | 覆盖方式 | 核对与边界 |
| --- | --- | --- |
| Chatbot | 主题、CSS、应用 | 操作。用户与助手消息、长文本、音频和文件、复制入口、逐段生成及同一请求重试。展厅用 panel 布局；消息行与回答操作对应设计稿内的子组件。 |
| MultimodalTextbox | 主题、CSS、应用 | 操作。真实文件选择器、已有附件、Enter 提交、停止生成与再次输入。上传和发送位于原生输入框内。 |
| Dialogue | 主题、CSS、应用 | 操作。发言行、说话人选择控件、修改文本、提交到只读视图、切换纯文本。只读角色底色由应用传入 color_map。 |
| Textbox（Text）、Number、Slider | 主题、CSS | 页面。输入框、数值上下限、滑轨和键盘焦点。 |
| Checkbox、CheckboxGroup（Checkboxgroup）、Radio | 主题、CSS | 页面。复选、单选、选中标记；失败演示开关已操作。 |
| Dropdown | 主题、CSS | 操作。展开弹层、选择、Tab 移动和窄屏边界。 |
| DateTime、ColorPicker | 主题、应用 | 页面。外部字段随主题，系统日期或颜色选择器随浏览器。 |
| Dataframe（DataFrame） | 主题、CSS | 操作。列宽由应用设定，窄屏在表内横向滚动。 |
| Dataset、FileExplorer | 主题、应用 | 页面。样本由应用提供，文件树限定在展厅临时目录。 |
| JSON（Json）、Label、Code | 主题、应用 | 页面。折叠树、置信度和代码区；内部着色还取决于值和语法渲染器。 |
| HighlightedText（Highlightedtext、Highlight）、ParamViewer | 主题、应用 | 页面。标记类别色和参数说明由调用方提供。 |
| Markdown、HTML | 主题、CSS、应用 | 页面。Markdown 排版、显式使用语义变量的 HTML 区块和 canvas 绘制示例。 |
| components.Fallback | 目录说明 | 本地安装包没有可独立加载的前端资源。 |

| 媒体与图形 | 覆盖方式 | 核对与边界 |
| --- | --- | --- |
| File、Audio、Video | 主题、应用 | 页面。实际 WAV 附件、播放器、MP4 片段。媒体内容、编解码器及系统操作面板取决于文件与浏览器。 |
| Image、Gallery、ImageSlider | 主题、应用 | 页面。静态图、图集及双图比较，图像像素保持原样。 |
| ImageEditor、AnnotatedImage（Annotatedimage） | 主题、应用 | 页面。图像工具栏、画布与注释。画笔和注释颜色由应用指定。 |
| Model3D | 主题、应用 | 页面。本地 OBJ 和透明 clear_color。主题控制视口外框，模型材质、光照、轨道控制器由 3D 渲染器负责。 |
| BarPlot、LinePlot、ScatterPlot | 主题、应用 | 页面。外框使用主题；演示按当前模式设置数据系列的 color_map。 |
| components.NativePlot | 主题、应用 | 三种原生图的共同渲染基础，展厅用有效的折线数据单独展示。 |
| Plot | 主题、应用 | 页面。展厅实际生成 Matplotlib 图并为背景、网格、轴和曲线传入配色。 |

| 布局、操作与反馈 | 覆盖方式 | 核对与边界 |
| --- | --- | --- |
| Row、Column、Group、layouts.Form | 主题、CSS | 页面。原生分组与字段包装器；展厅按屏宽调整列顺序，移动端先显示对话。 |
| Tabs、Tab（TabItem）、Accordion | 主题、CSS | 操作。切换展区、窄屏更多菜单和预设折叠区。 |
| Sidebar、Navbar | 主题、CSS、应用 | 页面。Sidebar 的打开状态与宽度、Navbar 的页面列表由应用决定。实测原生深色导航的背景为 `#080A0D`、底边宽为 0。 |
| Step、Walkthrough、Draggable | 主题、应用 | 页面。执行文本分析进入结果步骤并可返回；步骤排序使用原生拖动容器。 |
| WorkflowCanvas、Workflow | 主题、应用 | 展厅中的工作流页和独立 CLI。原生画布展示输入、两个 Python 函数和输出。节点、端口、连线与内部工具栏使用 Gradio 的工作流渲染器。 |
| Button、ClearButton、UploadButton、DownloadButton | 主题、CSS、应用 | 页面。按钮变体、表单清空入口、上传替换和 WAV 下载；下载已由浏览器接收。 |
| DeepLinkButton | 主题、应用 | 页面。内建复制链接逻辑，剪贴板权限由浏览器管理。 |
| DuplicateButton、LoginButton | 主题、应用 | 展厅展示原生按钮外观。复制需要部署在 Hugging Face Spaces，登录还需要 OAuth 配置。 |
| Info、Success、Warning、Error | 主题、CSS、应用 | 原生通知来自真实事件。生成失败同时提供页面状态与重试入口。 |
| Progress | 主题、应用 | 工作流的 Python 事件调用 gr.Progress 上报进度。短任务的中间进度可能合并；逐帧视觉效果未验收。 |

| 预设、组合与无独立界面对象 | 覆盖方式 | 核对与边界 |
| --- | --- | --- |
| TextArea、Files、PlayableVideo、Microphone（Mic） | 主题、应用 | 预设页。分别继承 Textbox、File、Video、Audio。录音入口已显示，测试环境无麦克风。 |
| ImageMask、Sketchpad、Paint | 主题、应用 | 预设页。继承 ImageEditor；画布笔刷、蒙版等可用参数各异。 |
| Matrix、Numpy、List | 主题、应用 | 预设页。共享 Dataframe 前端，传给 Python 的数据类型随预设而变。 |
| Examples | 主题、应用 | 预设页。样本用原生 Dataset 与目标输入联动。 |
| Blocks、Interface、ChatInterface、TabbedInterface | 主题、CSS、应用 | 页面。四种构造器均在 launch 层接入。展厅由 Blocks 挂接流式事件，另在 TabbedInterface 中切换查看了 Interface 表单及 ChatInterface 对话框。 |
| State、BrowserState、Timer | 无独立视觉界面 | 会话数据、浏览器持久状态、定时事件；展厅通过会话计数、浏览器计数和手动启停的定时计数展示行为。 |
| ChatMessage、MessageDict、InputHTMLAttributes | 无独立视觉界面 | 消息结构和原生输入属性。 |
| Component、FormComponent、StreamingInput、StreamingOutput | 无独立视觉界面 | 组件基类与流式接口。 |
| component、get_component_instance、_Keywords | 无独立视觉界面 | 工厂、实例解析和内部标记。 |

源码索引页首的 78 项指组件及布局导出（57 个可视类型、8 个别名、13 个无独立视图对象）；同页还列出了预设、应用构造器、通知和模板别名 Mic。索引还收录随 Gradio 发布的 AudioGallery 和 ColoredCheckboxGroup。别名跳到对应组件的同一个样例。

## 应用绘制的内容

`Palette` 用于 Python 渲染，`--ashlar-*` 用于 Gradio 容器内的 CSS。语义变量包含 bg、surface、subtle、ink、muted、line、strong、focus、selected、hover、action、on-action、accent、signal、ok、warn 和 error。焦点和状态保留文字、描边或图标。

```python
from gradio_ashlar import ABYSSUS
from matplotlib.figure import Figure
import gradio as gr

p = ABYSSUS
fig = Figure(facecolor=p.surface)
ax = fig.subplots()
ax.set_facecolor(p.surface)
ax.plot([0, 1, 2], [0, 1, 0], color=p.signal)
ax.tick_params(colors=p.ink)
ax.grid(color=p.line)
plot = gr.Plot(fig)
model = gr.Model3D(clear_color=(0, 0, 0, 0))
note = gr.HTML('<p style="color:var(--ashlar-ink);background:var(--ashlar-selected)">采样完成</p>')
```

Canvas 2D 在绘制时读取计算后的颜色。完整的 `gr.HTML(js_on_load=...)`、每会话图表配色及可旋转的 OBJ 见 [gallery.py](src/gradio_ashlar/gallery.py)。

```js
const canvas = element.querySelector("canvas");
const ctx = canvas.getContext("2d");
ctx.fillStyle = getComputedStyle(canvas).getPropertyValue("--ashlar-signal").trim();
ctx.fillRect(0, 0, canvas.width, 2);
```

## 与设计稿的差异

- Chatbot 附件使用原生可播放波形和文件下载入口。MultimodalTextbox 将上传、发送与停止放在输入框内。实际文字长度会改变高度。
- Dialogue 保留原生说话人下拉框、增删行按钮和英文 Plain Text 切换。图像编辑器、代码高亮、数据表和工作流画布保留各自的内部工具。
- 展厅额外提供分类导航、故障演示开关和 Gradio 页脚。浏览器原生弹窗、实体设备权限、不同浏览器及其他 Gradio 版本均未列入已验证范围。
