"""Gradio samples that need their own layout, application, or event wiring."""

import time

import gradio as gr
from gradio.layouts import Form


def label_components(*names):
    gr.Markdown("## " + " · ".join(names),
                elem_id=f"gr-{names[0].lower()}")


def layout_panel():
    label_components("Sidebar", "Navbar")
    gr.Markdown("用导航栏切换页面，用侧栏开关显示或收起内容。")
    label_components("Row", "Column", "Group", "Form")
    with gr.Group():
        with gr.Row():
            for title in ("左列", "右列"):
                with gr.Column(min_width=140):
                    with Form():
                        gr.Textbox(title, label=title)
    label_components("Tabs", "Tab")
    with gr.Tabs():
        for title in ("原始记录", "处理记录"):
            with gr.Tab(title):
                gr.Markdown(title)
    label_components("Accordion")
    with gr.Accordion("展开采样详情", open=False):
        gr.Markdown("采样率 16000 Hz · 单声道")


def feedback_panel():
    label_components("Button", "Info", "Success", "Warning", "Error")
    with gr.Row():
        for title, action, variant in (
            ("信息", gr.Info, "secondary"), ("成功", gr.Success, "secondary"),
            ("警告", gr.Warning, "secondary"), ("错误", gr.Error, "stop"),
        ):
            def notify(action=action, title=title):
                if action is gr.Error:
                    raise gr.Error(title)
                action(title)

            gr.Button(title, variant=variant).click(notify)
        gr.Button("禁用", interactive=False)
    label_components("Progress")
    result = gr.Textbox(label="运行结果", interactive=False)

    def run(progress=gr.Progress()):
        for _ in progress.tqdm(range(4), desc="处理样本"):
            time.sleep(0.4)
        return "已完成"

    gr.Button("运行进度示例").click(run, outputs=result)

    label_components("DeepLinkButton", "LoginButton", "DuplicateButton")
    with gr.Row():
        gr.DeepLinkButton("复制页面链接")
        # LoginButton shares Button's renderer but starts OAuth merely by being
        # present. Show its native appearance without starting the OAuth server.
        gr.Button("Sign in with Hugging Face", variant="huggingface", size="lg",
                  icon=gr.utils.get_icon_path("huggingface-logo.svg"), interactive=False,
                  elem_id="login-preview")
        gr.DuplicateButton(interactive=False, elem_id="duplicate-preview")
    gr.Markdown("登录需要配置 Hugging Face Spaces OAuth。复制需要部署到 Hugging Face Spaces。")

    label_components("State", "BrowserState", "Timer")
    session = gr.State(0)
    browser = gr.BrowserState(0, storage_key="ashlar-gallery-count")
    timer = gr.Timer(1, active=False)
    with gr.Row():
        session_count = gr.Number(0, label="会话计数", interactive=False)
        browser_count = gr.Number(0, label="浏览器计数", interactive=False)
        elapsed = gr.Number(0, label="定时计数", interactive=False)

    def increment(value):
        return value + 1

    browser.change(lambda value: value, browser, browser_count, queue=False)
    gr.Button("增加计数").click(lambda a, b: (a + 1, a + 1, b + 1),
                                [session, browser], [session, session_count, browser], queue=False)
    timer.tick(increment, elapsed, elapsed, queue=False)
    with gr.Row():
        gr.Button("启动计时").click(lambda: gr.Timer(active=True), outputs=timer, queue=False)
        gr.Button("停止计时").click(lambda: gr.Timer(active=False), outputs=timer, queue=False)


def interface_examples():
    interface = gr.Interface(
        lambda value: value.strip().upper(),
        gr.Textbox("Ashlar", label="输入"), gr.Textbox(label="输出"),
        flagging_mode="never", analytics_enabled=False,
    )
    chat = gr.ChatInterface(lambda message, history: f"收到：{message}", analytics_enabled=False)
    return gr.TabbedInterface([interface, chat], ["Interface", "ChatInterface"], analytics_enabled=False)
