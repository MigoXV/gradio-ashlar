"""The gallery's local streaming conversation, using native Gradio events."""

import asyncio
from dataclasses import dataclass
from pathlib import Path
import re
import wave

import gradio as gr


@dataclass
class Turn:
    history: list
    text: str
    files: list[str]
    fail_once: bool


def composer(*, busy: bool, clear: bool = False):
    options = {"value": None} if clear else {}
    return gr.MultimodalTextbox(
        interactive=not busy, submit_btn=False if busy else "发送",
        stop_btn="停止生成" if busy else False, **options,
    )


def response_parts(turn: Turn):
    if turn.text:
        lines = turn.text.splitlines()
        yield f"文字共 {len(turn.text)} 个字符，分为 {len(lines)} 行。"
        sentences = [s.strip() for s in re.split(r"[。！？.!?\n]+", turn.text) if s.strip()]
        if sentences:
            yield "首句摘录：" + sentences[0][:160]
    for filename in turn.files:
        path = Path(filename)
        if path.suffix.lower() == ".wav":
            try:
                with wave.open(str(path), "rb") as audio:
                    seconds = audio.getnframes() / audio.getframerate()
                    yield f"{path.name} · {seconds:.2f} 秒，{audio.getframerate()} Hz，{audio.getnchannels()} 声道。"
            except (wave.Error, EOFError) as exc:
                raise ValueError("无法读取 WAV，请选择未压缩的 PCM WAV 文件。") from exc
        else:
            yield f"{path.name} · {path.stat().st_size} 字节。"


def prepare(message, history, inject_failure):
    message = message or {}
    text = (message.get("text") or "").strip()
    files = message.get("files") or []
    if not text and not files:
        raise gr.Error("请输入文字或上传 WAV、TXT 文件。")
    content = ([text] if text else []) + [{"path": path} for path in files]
    turn = Turn([*(history or []), {"role": "user", "content": content}], text, files, inject_failure)
    return turn, turn.history, composer(busy=True, clear=True), "排队中", gr.Button(visible=False), False


def retry_turn(turn):
    if turn is None:
        raise gr.Error("请先提交一条消息。")
    turn.fail_once = False
    return turn, turn.history, composer(busy=True), "排队中", gr.Button(visible=False)


async def generate(turn: Turn):
    yield turn.history, "正在生成", gr.skip(), gr.skip()
    answer = ""
    try:
        for paragraph in response_parts(turn):
            answer += "\n\n" if answer else ""
            for offset in range(0, len(paragraph), 5):
                await asyncio.sleep(0.17)
                answer += paragraph[offset:offset + 5]
                history = [*turn.history, {"role": "assistant", "content": answer}]
                yield history, gr.skip(), gr.skip(), gr.skip()
                if turn.fail_once:
                    raise ValueError("本次演示中断，可重试同一请求。")
    except (OSError, ValueError) as exc:
        yield gr.skip(), "生成失败", composer(busy=False), gr.Button(visible=True)
        raise gr.Error(str(exc)) from exc
    yield gr.skip(), "已完成", composer(busy=False), gr.Button(visible=True)


def chat_panel(sample_audio: Path):
    turn = gr.State(None)
    gr.Markdown("# 流式对话\n读取文字和录音，用本地 Python 生成器逐段返回分析结果。", elem_classes="ashlar-title")
    with gr.Row(elem_classes="ashlar-conversation"):
        with gr.Column(scale=2, min_width=0, elem_classes="ashlar-history"):
            gr.Markdown("## 当前对话", elem_classes="ashlar-section")
            history = gr.Chatbot(value=[], label="会话历史", show_label=False, layout="panel",
                                 height="auto", min_height=112, max_height=420,
                                 placeholder="发送文字或录音开始对话", buttons=["copy"],
                                 elem_id="messages", elem_classes="ashlar-chat")
            status = gr.HTML(
                "待输入", elem_id="run-status", elem_classes="ashlar-status",
                html_template='<p role="status" data-state="${value}">${value}</p>',
            )
            box = gr.MultimodalTextbox(label="消息", placeholder="输入问题或添加录音…",
                                       sources=["upload"], file_count="multiple",
                                       file_types=[".wav", ".txt"], submit_btn="发送", stop_btn=False,
                                       elem_id="composer", elem_classes="ashlar-composer")
            again = gr.Button("重新生成", visible=False, elem_id="retry")
        with gr.Column(scale=1, min_width=0, elem_classes="ashlar-session"):
            gr.Markdown("## 会话", elem_classes="ashlar-section")
            audio = gr.Button("载入录音样本", variant="secondary", size="md", elem_id="load-recording")
            audio.click(lambda: {"text": "读取这段录音的时长与采样率。", "files": [str(sample_audio)]},
                        outputs=box, queue=False)
            failure = gr.Checkbox(label="下一次生成演示失败与重试", elem_id="fault")
            clear = gr.Button("新建对话", size="md", elem_id="new-chat")
    # The preparation event retains the user turn, including its files, for retry.
    start = box.submit(prepare, [box, history, failure], [turn, history, box, status, again, failure], queue=False)
    retry = again.click(retry_turn, turn, [turn, history, box, status, again], queue=False)
    running = [
        event.success(generate, turn, [history, status, box, again], concurrency_id="ashlar-stream",
                      concurrency_limit=1, show_progress="hidden")
        for event in (start, retry)
    ]
    box.stop(lambda: ("已停止", composer(busy=False), gr.Button(visible=True)),
             outputs=[status, box, again], cancels=running, queue=False)
    gr.on([clear.click, history.clear],
          lambda: (None, [], composer(busy=False, clear=True), "待输入", gr.Button(visible=False)),
          outputs=[turn, history, box, status, again], cancels=running, queue=False)
