from importlib.metadata import version

import gradio as gr
from packaging.specifiers import SpecifierSet

from gradio_ashlar import ABYSSUS, VALLUM, Ashlar, ashlar_launch_options


def test_native_theme_and_packaged_css():
    assert version("gradio") in SpecifierSet(">=6.21.0,<7")
    options = ashlar_launch_options()
    theme = options["theme"]
    assert isinstance(theme, Ashlar)
    assert isinstance(theme, gr.themes.Base)
    assert theme.body_background_fill == VALLUM.bg
    assert theme.body_background_fill_dark == ABYSSUS.bg
    assert theme.button_primary_text_color == VALLUM.on_action
    assert theme.button_primary_text_color_dark == ABYSSUS.on_action
    assert theme.button_primary_background_fill == VALLUM.action
    assert theme.button_primary_background_fill_dark == ABYSSUS.action
    assert options["css"] == ""
    css = theme._get_theme_css()
    assert ".progress-bar-wrap" in css
    assert "[role=tablist]" in css
    assert ".ashlar-catalog" not in css
    assert ashlar_launch_options()["theme"] is not theme
