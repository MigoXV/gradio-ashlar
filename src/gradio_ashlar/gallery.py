"""Native Gradio component gallery. All sample data is generated locally."""

from base64 import b64encode
from importlib.resources import files
from pathlib import Path
import shutil
import wave

import gradio as gr
from gradio.components.custom_html_components.audio_gallery import AudioGallery
from gradio.components.custom_html_components.colored_checkbox_group import ColoredCheckboxGroup
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from .catalog import SECTIONS, catalog_panel
from .chat import chat_panel
from .exhibits import feedback_panel, interface_examples, label_components, layout_panel
from .palette import ABYSSUS, VALLUM, Palette


def sample_files(directory: Path):
    rate = 16000
    t = np.arange(rate * 2) / rate
    values = np.sin(2 * np.pi * 220 * t) * (0.6 + 0.3 * np.cos(2 * np.pi * t))
    with wave.open(str(directory / "reference.wav"), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        f.writeframes((values * 16000).astype("<i2").tobytes())
    for name, palette in [("waveform", VALLUM), ("detail", ABYSSUS)]:
        img = Image.new("RGB", (480, 180), palette.subtle)
        draw = ImageDraw.Draw(img)
        for x in range(img.width):
            amplitude = int(72 * abs(values[x * 51]))
            draw.line((x, 90 - amplitude, x, 90 + amplitude), fill=palette.signal)
        img.save(directory / f"{name}.png")
    (directory / "sample.obj").write_text(
        "o Tetrahedron\nv 0 1 0\nv -1 -1 1\nv 1 -1 1\nv 0 -1 -1\nf 1 2 3\nf 1 3 4\nf 1 4 2\nf 2 4 3\n",
        encoding="ascii",
    )


def signal_plot(palette: Palette):
    from matplotlib.figure import Figure

    x = np.linspace(0, 2, 180)
    fig = Figure(figsize=(6, 2.5), layout="constrained", facecolor=palette.surface)
    ax = fig.subplots()
    ax.set_facecolor(palette.surface)
    ax.plot(x, np.sin(12 * x), color=palette.signal)
    ax.set(xlabel="Time (s)", ylabel="Amplitude")
    ax.tick_params(colors=palette.ink)
    ax.xaxis.label.set_color(palette.ink)
    ax.yaxis.label.set_color(palette.ink)
    for spine in ax.spines.values():
        spine.set_color(palette.line)
    ax.grid(color=palette.line, linestyle=":")
    return fig


def dialogue_panel():
    gr.Markdown("# 多说话人转写", elem_classes="ashlar-title")
    label_components("Dialogue")
    speakers = ["记录员", "工程师"]
    dialogue = gr.Dialogue(
        [{"speaker": speakers[0], "text": "先确认采样率。"}, {"speaker": speakers[1], "text": "参考录音为 16 kHz 单声道。"}],
        speakers=speakers, type="list", ui_mode="both", tags=["停顿", "背景声"],
        interactive=True, label="转写编辑", info="可增删发言、切换说话人，或在文本模式中编辑。",
        submit_btn="应用转写", elem_id="transcript",
    )
    preview = gr.Dialogue(type="list", speakers=speakers, ui_mode="dialogue", label="已提交转写",
                          interactive=False, info=None, color_map={speakers[0]: "var(--ashlar-selected)", speakers[1]: "var(--ashlar-surface)"})
    dialogue.submit(lambda lines: lines, dialogue, preview)


def form_panel():
    gr.Markdown("# 采集表单", elem_classes="ashlar-title")
    with gr.Row():
        with gr.Column(min_width=230):
            label_components("Textbox")
            name = gr.Textbox(label="样本名称", placeholder="例如：走廊环境音", elem_id="sample-name")
            label_components("Dropdown")
            kind = gr.Dropdown(["室内", "室外", "设备"], value="室内", label="采样环境", elem_id="environment")
            label_components("Number")
            count = gr.Number(label="片段数", value=2, precision=0, minimum=1)
            label_components("Slider")
            gain = gr.Slider(-12, 12, value=0, label="增益（dB）", step=1)
        with gr.Column(min_width=230):
            label_components("Radio")
            mode = gr.Radio(["单声道", "立体声"], value="单声道", label="通道")
            label_components("CheckboxGroup")
            tags = gr.CheckboxGroup(["人声", "环境音", "瞬态"], value=["环境音"], label="标记")
            label_components("Checkbox")
            keep = gr.Checkbox(label="保留原始记录", value=True)
            with gr.Row():
                with gr.Column(min_width=230):
                    label_components("DateTime")
                    date = gr.DateTime(label="采集日期", include_time=False, type="string", elem_id="sample-date")
                with gr.Column(min_width=230):
                    label_components("ColorPicker")
                    color = gr.ColorPicker(VALLUM.signal, label="标注颜色")
    label_components("JSON")
    output = gr.JSON({"样本名称": "走廊环境音", "片段数": 2}, label="已提交记录")
    fields = [name, kind, count, gain, mode, tags, keep, date, color]
    label_components("ClearButton")
    with gr.Row():
        submit = gr.Button("保存记录", variant="primary")
        gr.ClearButton([*fields, output], value="清空")

    label_components("ColoredCheckboxGroup")
    ColoredCheckboxGroup(["人声", "环境音"], colors=[VALLUM.accent, VALLUM.signal],
                         value=["环境音"], label="彩色标记")

    def save(title, *values):
        if not title or not title.strip():
            raise gr.Error("请填写样本名称。")
        gr.Success("已保存本次记录。")
        return dict(zip([field.label for field in fields], (title, *values)))

    submit.click(save, fields, output)


CANVAS_JS = """
const canvas = element.querySelector("canvas");
const ctx = canvas.getContext("2d");
const style = getComputedStyle(canvas);
ctx.fillStyle = style.getPropertyValue("--ashlar-surface").trim();
ctx.fillRect(0, 0, canvas.width, canvas.height);
ctx.strokeStyle = style.getPropertyValue("--ashlar-signal").trim();
ctx.lineWidth = 2;
ctx.beginPath();
for (let x = 0; x < canvas.width; x++) {
  const y = 50 + 32 * Math.sin(x / 18);
  if (x === 0) ctx.moveTo(x, y);
  else ctx.lineTo(x, y);
}
ctx.stroke();
"""


def data_panel(directory: Path):
    gr.Markdown("# 采样记录", elem_classes="ashlar-title")
    label_components("Dataframe")
    gr.Dataframe(
        headers=["样本编号", "环境", "通道", "采样率（Hz）", "时长（秒）", "格式", "备注"],
        value=[[f"AV-{i:03d}", "录音室", "单声道", 16000, 2, "PCM WAV", "本地参考音频"] for i in range(1, 7)],
        interactive=True, label="片段索引", elem_id="records", elem_classes="ashlar-table",
        column_widths=[130, 130, 130, 150, 130, 160, 230],
    )
    with gr.Row():
        with gr.Column(min_width=230):
            label_components("Label")
            gr.Label({"环境音": 0.76, "人声": 0.24}, label="示例分布")
        with gr.Column(min_width=230):
            label_components("HighlightedText")
            gr.HighlightedText([("声音", "环境"), ("逐渐消退", None)], color_map={"环境": VALLUM.focus}, label="标注")
    label_components("Dataset")
    gr.Dataset(components=["textbox", "number"], samples=[["参考音", 2], ["短片段", 1]], label="片段样例")
    label_components("Code")
    gr.Code("rate = 16000\nduration = frames / rate", language="python", label="计算")
    label_components("ParamViewer")
    gr.ParamViewer({"rate": {"type": "int", "description": "采样率，单位 Hz。", "default": "16000"}})
    label_components("FileExplorer")
    gr.FileExplorer(root_dir=directory, height=164, label="演示素材")
    label_components("Markdown")
    gr.Markdown("**采样记录** · `PCM/WAV` · 16 kHz 单声道")
    label_components("HTML")
    gr.HTML('<div class="ashlar-swatch">采样格式 · PCM / 16-bit</div>')
    gr.HTML('<canvas class="ashlar-canvas" width="400" height="100" aria-label="正弦波示意"></canvas>',
            js_on_load=CANVAS_JS)


def chart_panel(demo: gr.Blocks):
    gr.Markdown("# 信号图表", elem_classes="ashlar-title")
    frame = pd.DataFrame({"时间": range(8), "幅度": [1, 3, 2, 4, 1, 2, 3, 1], "序列": "参考"})
    charts = []
    with gr.Row():
        for cls in (gr.BarPlot, gr.LinePlot, gr.ScatterPlot):
            with gr.Column(min_width=230):
                label_components(cls.__name__)
                charts.append(cls(frame, x="时间", y="幅度", color="序列", height=190,
                                  label=cls.__name__, min_width=230))
    label_components("NativePlot")
    payload = charts[1].postprocess(frame).model_dump()
    charts.append(gr.components.NativePlot(payload, x="时间", y="幅度", color="序列",
                                          label="原生绘图基类", height=190))
    label_components("Plot")
    figure = gr.Plot(label="Matplotlib 波形", elem_id="figure")

    def apply_palette(value):
        palette = ABYSSUS if value == "dark" else VALLUM
        return signal_plot(palette), *(gr.update(color_map={"参考": palette.signal}) for _ in charts)

    mode = gr.Textbox(visible=False)
    demo.load(None, outputs=mode, js="() => document.body.classList.contains('dark') ? 'dark' : 'light'").then(
        apply_palette, mode, [figure, *charts],
    )


def media_panel(directory: Path):
    gr.Markdown("# 媒体编辑与预览", elem_classes="ashlar-title")
    audio = str(directory / "reference.wav")
    original, detail = (str(directory / f"{name}.png") for name in ("waveform", "detail"))
    with gr.Row():
        with gr.Column(min_width=230):
            label_components("Audio")
            gr.Audio(audio, label="参考音频", type="filepath", interactive=True)
        with gr.Column(min_width=230):
            label_components("File")
            gr.File(audio, label="当前文件")
    label_components("DownloadButton", "UploadButton")
    with gr.Row():
        download = gr.DownloadButton("下载 WAV", value=audio, size="md", elem_id="download-wav")
        upload = gr.UploadButton("选择其他 WAV", file_types=[".wav"], size="md")
        upload.upload(lambda path: path, upload, download)
    with gr.Row():
        with gr.Column(min_width=230):
            label_components("Image")
            gr.Image(original, label="波形图", height=180)
        with gr.Column(min_width=230):
            label_components("ImageSlider")
            gr.ImageSlider((original, detail), label="两种波形", height=180)
    label_components("Gallery")
    gr.Gallery([(original, "全幅"), (detail, "细节")], label="图集", columns=2, height=210)
    with gr.Row():
        with gr.Column(min_width=230):
            label_components("AnnotatedImage")
            gr.AnnotatedImage((original, [((120, 40, 240, 140), "片段")]),
                              color_map={"片段": VALLUM.signal}, label="选段", height=240)
        with gr.Column(min_width=230):
            label_components("ImageEditor")
            gr.ImageEditor(original, label="图像编辑", height=280, sources=["upload"])
    with gr.Row():
        with gr.Column(min_width=230):
            label_components("Model3D")
            gr.Model3D(str(directory / "sample.obj"), label="模型预览", height=250, clear_color=(0, 0, 0, 0))
        with gr.Column(min_width=230):
            label_components("Video")
            gr.Video(value=str(Path(__file__).with_name("sample.mp4")), label="视频片段", height=250)

    label_components("AudioGallery")
    waveform = b64encode(Path(audio).read_bytes()).decode("ascii")
    AudioGallery([f"data:audio/wav;base64,{waveform}"], labels=["参考音频"], columns=1)


def workflow_panel():
    gr.Markdown("# 文本处理流程", elem_classes="ashlar-title")
    label_components("Walkthrough", "Step")
    with gr.Walkthrough(selected=0) as steps:
        with gr.Step("输入", id=0):
            text = gr.Textbox(label="待分析文本", value="参考信号来自本地录音。")
            run = gr.Button("分析文本", variant="primary")
        with gr.Step("结果", id=1):
            result = gr.JSON(label="处理结果")
            back = gr.Button("返回输入")
    def analyze(value, progress=gr.Progress()):
        if not value.strip():
            raise gr.Error("需要至少一个非空字符。")
        progress(0.5, desc="统计文本")
        return {"字符": len(value), "行": len(value.splitlines())}, gr.Walkthrough(selected=1)
    run.click(analyze, text, [result, steps])
    back.click(lambda: gr.Walkthrough(selected=0), outputs=steps)
    label_components("Draggable")
    with gr.Draggable():
        gr.Markdown("采集")
        gr.Markdown("分析")
        gr.Markdown("归档")


def preset_panel(directory: Path):
    gr.Markdown("# 组件预设", elem_classes="ashlar-title")
    label_components("TextArea")
    text = gr.TextArea(label="文本摘录", lines=2)
    label_components("Examples")
    gr.Examples([["请记录采样环境。"], ["提取片段信息。"]], inputs=text, cache_examples=False)
    label_components("Files")
    gr.Files([str(directory / "reference.wav")], label="文件列表")
    label_components("PlayableVideo")
    gr.PlayableVideo(str(Path(__file__).with_name("sample.mp4")), label="视频")
    label_components("Microphone")
    gr.Microphone(label="录音")
    for editor in (gr.ImageMask, gr.Sketchpad, gr.Paint):
        label_components(editor.__name__)
        editor(str(directory / "waveform.png"), label=editor.__name__, height=190)
    for table in (gr.Matrix, gr.Numpy, gr.List):
        label_components(table.__name__)
        table([[1, 2], [3, 4]], label=table.__name__)


def gallery_head():
    assets = files("gradio_ashlar").joinpath("_mina")
    styles = assets.joinpath("gallery.css").read_text(encoding="utf-8")
    styles += "\n" + files("gradio_ashlar").joinpath("gallery.css").read_text(encoding="utf-8")
    script = assets.joinpath("gallery.js").read_text(encoding="utf-8")
    return f"<style>{styles}</style><script>{script}</script>"


def gallery_header(section: str = ""):
    gr.HTML(
        f'<ashlar-mina-header data-section="{section}"></ashlar-mina-header>',
        apply_default_css=False,
        elem_classes=["ashlar-header", "ashlar-show-navbar"] if section == "layout" else "ashlar-header",
        js_on_load=None,
    )


def conversation_panel(directory: Path):
    label_components("Chatbot", "MultimodalTextbox")
    chat_panel(directory / "reference.wav")
    dialogue_panel()


def apps_panel(apps):
    label_components("Blocks", "Interface", "ChatInterface", "TabbedInterface")
    apps.render()


def build_gallery(directory: Path) -> gr.Blocks:
    sample_files(directory)
    apps = interface_examples()
    workflow = build_workflow(directory)
    with gr.Blocks(title="Ashlar for Gradio", analytics_enabled=False) as demo:
        gallery_header()
        with gr.Column(elem_id="exhibits", min_width=0):
            catalog_panel()

    def layout():
        layout_panel()
        workflow_panel()

    def canvas():
        label_components("Workflow", "WorkflowCanvas")
        workflow.render()

    panels = {
        "forms": form_panel,
        "conversation": lambda: conversation_panel(directory),
        "data": lambda: data_panel(directory),
        "charts": lambda: chart_panel(demo),
        "media": lambda: media_panel(directory),
        "layout": layout,
        "feedback": feedback_panel,
        "apps": lambda: apps_panel(apps),
        "workflow": canvas,
        "presets": lambda: preset_panel(directory),
    }
    for section, (title, _) in SECTIONS.items():
        with demo.route(title, section):
            if section == "layout":
                gr.Navbar(main_page_name="组件索引")
                with gr.Sidebar(label="采样侧栏", open=False, elem_id="sample-sidebar"):
                    gr.Markdown("采样侧栏 · 参考音频")
            gallery_header(section)
            with gr.Column(elem_id="exhibits", min_width=0):
                if section in {"layout", "feedback", "apps", "workflow"}:
                    gr.Markdown(f"# {title}", elem_classes="ashlar-title")
                panels[section]()
    return demo.queue(default_concurrency_limit=1)


def strip_spaces(text: str) -> str:
    return " ".join(text.split())


def count_chars(text: str) -> int:
    return len(text)


def build_workflow(directory: Path):
    graph = directory / "workflow.json"
    shutil.copyfile(Path(__file__).with_name("workflow.json"), graph)
    return gr.Workflow(graph=str(graph), bind=[strip_spaces, count_chars])
