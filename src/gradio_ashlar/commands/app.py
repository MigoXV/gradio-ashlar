"""Launch Ashlar's native Gradio gallery."""

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

import typer

from gradio_ashlar import ashlar_launch_options

app = typer.Typer(add_completion=False)


@app.command()
def main(
    host: str = typer.Option("127.0.0.1", envvar="GRADIO_SERVER_NAME"),
    port: int = typer.Option(7860, envvar="GRADIO_SERVER_PORT", min=1, max=65535),
    workflow: bool = typer.Option(False, help="Open the standalone native workflow canvas."),
):
    from gradio_ashlar.gallery import build_gallery, build_workflow, gallery_head

    logging.basicConfig(level=logging.INFO)
    if not workflow:
        try:
            import matplotlib.figure  # noqa: F401
        except ImportError as exc:
            raise typer.BadParameter("展厅需要可选依赖，请安装 gradio-ashlar[gallery]。") from exc
    with TemporaryDirectory(prefix="ashlar-gallery-") as directory:
        demo = (build_workflow if workflow else build_gallery)(Path(directory))
        demo.launch(**ashlar_launch_options(), server_name=host, server_port=port,
                    head=None if workflow else gallery_head(),
                    share=False, allowed_paths=[directory], max_file_size="16mb")


if __name__ == "__main__":
    app()
