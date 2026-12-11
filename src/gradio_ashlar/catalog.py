"""Index of the components and layouts shipped with Gradio 6.33."""

from html import escape

import gradio as gr


# Names on the same line point to the same labelled specimen.
SECTIONS = {
    "forms": ("表单", (
        "Textbox", "Dropdown", "Number", "Slider", "Radio", "CheckboxGroup",
        "Checkbox", "DateTime", "ColorPicker", "ColoredCheckboxGroup", "ClearButton", "JSON",
    )),
    "conversation": ("对话与转写", ("Chatbot MultimodalTextbox", "Dialogue")),
    "data": ("数据与内容", (
        "Dataframe", "Label", "HighlightedText", "Dataset", "Code", "ParamViewer",
        "FileExplorer", "Markdown", "HTML",
    )),
    "charts": ("图表", ("BarPlot", "LinePlot", "ScatterPlot", "NativePlot", "Plot")),
    "media": ("媒体", (
        "Audio", "File", "DownloadButton UploadButton", "Image", "ImageSlider", "Gallery",
        "AnnotatedImage", "ImageEditor", "Model3D", "Video", "AudioGallery",
    )),
    "layout": ("布局与导航", (
        "Sidebar Navbar", "Row Column Group Form", "Tabs Tab", "Accordion",
        "Walkthrough Step", "Draggable",
    )),
    "feedback": ("按钮与反馈", (
        "Button Info Success Warning Error", "Progress",
        "DeepLinkButton LoginButton DuplicateButton", "State BrowserState Timer",
    )),
    "apps": ("应用构造器", ("Blocks Interface ChatInterface TabbedInterface",)),
    "workflow": ("原生工作流画布", ("Workflow WorkflowCanvas",)),
    "presets": ("预设", (
        "TextArea", "Examples", "Files", "PlayableVideo", "Microphone", "ImageMask",
        "Sketchpad", "Paint", "Matrix", "Numpy", "List",
    )),
}
CATEGORY_CARDS = {
    "conversation": ("▤", "发送消息、上传录音、编辑多人转写"),
    "forms": ("☷", "填写文本、选择选项、调整数值"),
    "data": ("▦", "浏览表格、文件、代码和富文本"),
    "charts": ("▥", "查看折线、柱状图、散点和波形"),
    "media": ("▷", "播放音视频、编辑图片、查看 3D 模型"),
    "layout": ("◫", "打开侧栏、切换标签页、拖动排序"),
    "feedback": ("◉", "试用按钮、通知、进度和计时"),
    "apps": ("▣", "查看输入输出界面和聊天应用"),
    "workflow": ("◇", "运行文本流程，查看节点与连线"),
    "presets": ("▧", "试用画板、录音和矩阵等预设"),
}
ALIASES = {
    "Textbox": ("Text",),
    "CheckboxGroup": ("Checkboxgroup",),
    "Dataframe": ("DataFrame",),
    "HighlightedText": ("Highlightedtext", "Highlight"),
    "AnnotatedImage": ("Annotatedimage",),
    "JSON": ("Json",),
    "Tab": ("TabItem",),
    "Microphone": ("Mic",),
}
REFERENCES = {
    "Fallback": "用于回退组件。本地安装包没有可单独加载的前端。",
    "Component": "组件基类。",
    "FormComponent": "表单组件基类。",
    "StreamingInput": "流式输入接口。",
    "StreamingOutput": "流式输出接口。",
    "ChatMessage": "对话消息数据结构。",
    "MessageDict": "对话消息字典类型。",
    "InputHTMLAttributes": "输入属性类型。",
    "component": "按名称解析组件。",
    "get_component_instance": "取得组件实例。",
    "_Keywords": "内部参数标记。",
}


def specimen_links():
    for path, (_, groups) in SECTIONS.items():
        for group in groups:
            names = group.split()
            url = f"{path}#gr-{names[0].lower()}"
            for name in names:
                yield path, name, ALIASES.get(name, ()), url


INDEX_JS = """
const search = element.querySelector('input[type=search]');
const categories = element.querySelector('[data-categories]');
const results = element.querySelector('[data-results]');
const groups = [...element.querySelectorAll('[data-catalog-group]')];
const links = [...element.querySelectorAll('a[data-sample]')];
for (const link of links) {
    const url = new URL(link.getAttribute('href'), window.location.href);
    const theme = new URLSearchParams(window.location.search).get('__theme');
    if (theme === 'light' || theme === 'dark') url.searchParams.set('__theme', theme);
    link.href = url;
}
search.addEventListener('input', () => {
    const query = search.value.trim().toLowerCase();
    categories.hidden = Boolean(query);
    results.hidden = !query;
    let found = false;
    for (const group of groups) {
        let visible = false;
        for (const item of group.querySelectorAll('li')) {
            item.hidden = !item.textContent.toLowerCase().includes(query);
            visible ||= !item.hidden;
        }
        group.hidden = !visible;
        found ||= visible;
    }
    element.querySelector('[role=status]').hidden = !query || found;
});
"""


def catalog_panel():
    by_section = {path: [] for path in SECTIONS}
    for path, name, aliases, url in specimen_links():
        alias_text = f" <small>({', '.join(aliases)})</small>" if aliases else ""
        by_section[path].append(f'<li><a data-sample aria-label="{name}" href="./{url}"><code>{name}</code>{alias_text}</a></li>')

    sections = [
        f'<section data-catalog-group><h2><a data-sample href="./{path}">{title}</a></h2>'
        f'<ul>{"".join(by_section[path])}</ul></section>'
        for path, (title, _) in SECTIONS.items()
    ]
    references = "".join(
        f"<li><code>{escape(name)}</code> · {escape(description)}</li>"
        for name, description in REFERENCES.items()
    )
    sections.append('<section data-catalog-group><h2>组件接口与回退</h2>'
                    f'<ul>{references}</ul></section>')
    cards = "".join(
        f'<a class="ashlar-category" data-sample href="./{path}">'
        f'<span aria-hidden="true" class="ashlar-category-icon">{icon}</span>'
        f'<span><strong>{SECTIONS[path][0]}</strong><small>{description}</small></span>'
        f'<span aria-hidden="true" class="ashlar-category-arrow">→</span></a>'
        for path, (icon, description) in CATEGORY_CARDS.items()
    )
    gr.Markdown("# Gradio 组件展厅", elem_classes="ashlar-title")
    gr.HTML(
        '<label for="catalog-search">搜索组件</label>'
        '<input id="catalog-search" type="search" placeholder="例如 Dataframe、Slider、Mic">'
        '<p role="status" hidden>没有匹配的组件。</p>'
        f'<div data-categories><div class="ashlar-catalog-grid">{cards}</div></div>'
        f'<div data-results hidden><div class="ashlar-catalog-grid">{"".join(sections)}</div></div>',
        elem_classes="ashlar-catalog",
        apply_default_css=False,
        js_on_load=INDEX_JS,
    )
